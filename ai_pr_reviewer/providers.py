"""Which LLM providers the reviewer can use, and where each one's API key comes from.

Keys are only ever read from the environment (or a local, git-ignored `.env`). They are never stored in `Config`,
printed, logged or written into a comment.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


class ProviderError(ValueError):
    pass


@dataclass(frozen=True)
class Provider:
    name: str
    label: str
    kind: str  # "anthropic" | "openai-responses" | "openai-chat"
    key_env: str
    base_url: str = ""
    key_required: bool = True
    default_model: str = ""  # only set where we are sure of a current id; otherwise the user must choose
    token_param: str = "max_tokens"  # chat-completions field that caps output
    effort_param: str = ""  # chat-completions field that carries reasoning effort, if the provider has one


GENERIC_KEY_ENV = "REVIEW_API_KEY"  # works for whichever provider is selected
BASE_URL_ENV = "REVIEW_BASE_URL"

PROVIDERS: dict[str, Provider] = {
    p.name: p
    for p in (
        Provider("anthropic", "Anthropic (Claude)", "anthropic", "ANTHROPIC_API_KEY", key_required=False,
                 default_model="claude-opus-5-5"),
        # OpenAI incl. the Codex models, which are served by the Responses API.
        Provider("openai", "OpenAI (GPT, Codex)", "openai-responses", "OPENAI_API_KEY", "https://api.openai.com/v1"),
        Provider("gemini", "Google Gemini", "openai-chat", "GEMINI_API_KEY",
                 "https://generativelanguage.googleapis.com/v1beta/openai", effort_param="reasoning_effort"),
        Provider("openrouter", "OpenRouter (many models)", "openai-chat", "OPENROUTER_API_KEY", "https://openrouter.ai/api/v1"),
        Provider("groq", "Groq", "openai-chat", "GROQ_API_KEY", "https://api.groq.com/openai/v1"),
        Provider("mistral", "Mistral", "openai-chat", "MISTRAL_API_KEY", "https://api.mistral.ai/v1"),
        Provider("deepseek", "DeepSeek", "openai-chat", "DEEPSEEK_API_KEY", "https://api.deepseek.com"),
        Provider("xai", "xAI (Grok)", "openai-chat", "XAI_API_KEY", "https://api.x.ai/v1"),
        Provider("together", "Together AI", "openai-chat", "TOGETHER_API_KEY", "https://api.together.xyz/v1"),
        Provider("ollama", "Ollama (local)", "openai-chat", "OLLAMA_API_KEY", "http://localhost:11434/v1", key_required=False),
        # Anything else that speaks the OpenAI chat-completions format: set REVIEW_BASE_URL (+ REVIEW_API_KEY).
        Provider("custom", "Any OpenAI-compatible server", "openai-chat", GENERIC_KEY_ENV, key_required=False),
    )
}

ALIASES = {"codex": "openai", "gpt": "openai", "claude": "anthropic", "google": "gemini", "grok": "xai", "local": "ollama"}


def get_provider(name: str | None) -> Provider:
    key = (name or "anthropic").strip().lower()
    key = ALIASES.get(key, key)
    if key not in PROVIDERS:
        raise ProviderError(f"unknown provider {name!r}. Choose one of: {', '.join(PROVIDERS)} (aliases: {', '.join(ALIASES)})")
    return PROVIDERS[key]


def resolve_key(provider: Provider, env: dict[str, str]) -> str | None:
    """The provider's own variable first, then the generic REVIEW_API_KEY."""
    return env.get(provider.key_env) or env.get(GENERIC_KEY_ENV) or None


def resolve_base_url(provider: Provider, env: dict[str, str], override: str | None = None) -> str:
    url = override or env.get(BASE_URL_ENV) or provider.base_url
    if provider.kind != "anthropic" and not url:
        raise ProviderError(f"provider {provider.name!r} needs a server address: set {BASE_URL_ENV} (or --base-url).")
    return url


def check_ready(provider: Provider, env: dict[str, str]) -> None:
    """Fail early, with the fix, when a required key is missing. Never echoes a key."""
    if provider.key_required and not resolve_key(provider, env):
        raise ProviderError(
            f"no API key for {provider.label}. Set {provider.key_env} (or {GENERIC_KEY_ENV}) in the environment, "
            f"in a local .env file, or as a GitHub Actions secret."
        )


def describe(env: dict[str, str]) -> str:
    """A table of providers and whether a key is present. Shows names of variables, never values."""
    rows = []
    for p in PROVIDERS.values():
        if resolve_key(p, env):
            state = "key set"
        elif not p.key_required:
            state = "no key needed" if p.name != "anthropic" else "no key set (an `ant auth login` sign-in also works)"
        else:
            state = "no key"
        rows.append(f"  {p.name:<11} {p.label:<30} {p.key_env:<20} {state}")
    return "\n".join(["  name        provider                       key variable         status", *rows])


def load_dotenv(path: str | os.PathLike | None = None, env: dict[str, str] | None = None) -> list[str]:
    """Read KEY=VALUE lines from a local .env into `env` (default: os.environ) without overriding what is already set.

    Returns the names loaded, never the values.
    """
    target = os.environ if env is None else env
    file = Path(path) if path else Path.cwd() / ".env"
    if not file.is_file():
        return []
    loaded = []
    for raw in file.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        name, _, value = line.partition("=")
        name = name.removeprefix("export ").strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        if name and value and not target.get(name):
            target[name] = value
            loaded.append(name)
    return loaded


def make_reviewer(
    provider_name: str | None,
    model: str | None,
    effort: str = "high",
    *,
    env: dict[str, str] | None = None,
    base_url: str | None = None,
    max_retries: int = 2,
    timeout: float = 300.0,
    post=None,
):
    """Build the reviewer for a provider. `post` replaces requests.post (for tests)."""
    env = dict(os.environ) if env is None else env
    provider = get_provider(provider_name)
    model = model or provider.default_model
    if not model:
        raise ProviderError(f"provider {provider.name!r} has no default model: choose one with --model or REVIEW_MODEL.")
    check_ready(provider, env)
    key = resolve_key(provider, env)

    if provider.kind == "anthropic":
        import anthropic

        from .reviewer import ClaudeReviewer

        client = anthropic.Anthropic(api_key=key, max_retries=max_retries) if key else anthropic.Anthropic(max_retries=max_retries)
        return ClaudeReviewer(model, effort, client=client)

    from .http_reviewers import OpenAIChatReviewer, OpenAIResponsesReviewer

    cls = OpenAIResponsesReviewer if provider.kind == "openai-responses" else OpenAIChatReviewer
    return cls(provider, model, effort, key, resolve_base_url(provider, env, base_url), max_retries=max_retries, timeout=timeout, post=post)
