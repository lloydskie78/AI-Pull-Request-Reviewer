"""Settings, read from command-line flags first and environment variables second."""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass, field

from .providers import PROVIDERS, ProviderError, check_ready, get_provider, load_dotenv, resolve_base_url

# Files that are generated, vendored or binary: reviewing them wastes tokens.
DEFAULT_IGNORE: tuple[str, ...] = (
    "*.lock",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "Cargo.lock",
    "go.sum",
    "*.min.js",
    "*.min.css",
    "*.map",
    "*.snap",
    "*.svg",
    "*.png",
    "*.jpg",
    "*.jpeg",
    "*.gif",
    "*.ico",
    "*.pdf",
    "dist/*",
    "build/*",
    "vendor/*",
    "node_modules/*",
)

CONFIDENCE_LEVELS = ("low", "medium", "high")


@dataclass(frozen=True)
class Config:
    repo: str
    pr_number: int
    github_token: str = field(repr=False)
    provider: str = "anthropic"
    model: str = "claude-opus-5-5"
    base_url: str | None = None
    effort: str = "high"
    max_files: int = 25
    max_patch_chars: int = 60_000
    max_file_chars: int = 100_000
    max_findings: int = 30
    min_confidence: str = "medium"
    concurrency: int = 4
    ignore: tuple[str, ...] = DEFAULT_IGNORE
    dry_run: bool = False


class ConfigError(ValueError):
    pass


def _pr_number_from_event(event_path: str | None) -> int | None:
    """GitHub Actions writes the triggering event to GITHUB_EVENT_PATH."""
    if not event_path or not os.path.exists(event_path):
        return None
    with open(event_path, encoding="utf-8") as fh:
        event = json.load(fh)
    pr = event.get("pull_request") or {}
    number = pr.get("number") or event.get("number")
    return int(number) if number else None


def load_config(argv: list[str] | None = None, env: dict[str, str] | None = None) -> Config:
    if env is None:
        load_dotenv()  # a local, git-ignored .env fills in variables that are not already set
        env = dict(os.environ)

    parser = argparse.ArgumentParser(
        prog="ai_pr_reviewer",
        description="Review a GitHub pull request with an LLM.",
    )
    parser.add_argument("--repo", help="owner/name (default: $GITHUB_REPOSITORY)")
    parser.add_argument("--pr", type=int, help="pull request number (default: from the Actions event)")
    parser.add_argument("--provider", help=f"LLM provider: {', '.join(PROVIDERS)} (default: anthropic; 'codex' = openai)")
    parser.add_argument("--model", help="model id (default for anthropic: claude-opus-5-5; other providers need one)")
    parser.add_argument("--base-url", help="API address, for custom/self-hosted servers")
    parser.add_argument("--list-providers", action="store_true", help="show the providers and which have a key set")
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"])
    parser.add_argument("--min-confidence", choices=CONFIDENCE_LEVELS)
    parser.add_argument("--max-files", type=int)
    parser.add_argument("--dry-run", action="store_true", help="print the review instead of posting it")
    args = parser.parse_args(argv)
    if args.list_providers:
        from .providers import describe

        print(describe(env))
        raise SystemExit(0)

    repo = args.repo or env.get("GITHUB_REPOSITORY")
    pr_number = args.pr or env.get("PR_NUMBER") or _pr_number_from_event(env.get("GITHUB_EVENT_PATH"))
    token = env.get("GITHUB_TOKEN")

    missing = [
        name
        for name, value in (("repo", repo), ("pull request number", pr_number), ("GITHUB_TOKEN", token))
        if not value
    ]
    if missing:
        raise ConfigError(f"Missing: {', '.join(missing)}")

    extra_ignore = tuple(p.strip() for p in env.get("REVIEW_IGNORE", "").split(",") if p.strip())
    min_confidence = args.min_confidence or env.get("REVIEW_MIN_CONFIDENCE") or "medium"
    if min_confidence not in CONFIDENCE_LEVELS:
        raise ConfigError(f"REVIEW_MIN_CONFIDENCE must be one of {CONFIDENCE_LEVELS}")

    # Empty values count as unset: GitHub Actions passes an empty string for a variable that was never defined.
    try:
        provider = get_provider(args.provider or env.get("REVIEW_PROVIDER"))
        model = args.model or env.get("REVIEW_MODEL") or provider.default_model
        if not model:
            raise ProviderError(f"provider {provider.name!r} has no default model: set REVIEW_MODEL or pass --model.")
        base_url = args.base_url or env.get("REVIEW_BASE_URL") or None
        check_ready(provider, env)
        resolve_base_url(provider, env, base_url)
    except ProviderError as exc:
        raise ConfigError(str(exc)) from exc

    return Config(
        repo=repo,
        pr_number=int(pr_number),
        github_token=token,
        provider=provider.name,
        model=model,
        base_url=base_url,
        effort=args.effort or env.get("REVIEW_EFFORT") or "high",
        max_files=args.max_files or int(env.get("REVIEW_MAX_FILES") or 25),
        max_findings=int(env.get("REVIEW_MAX_FINDINGS") or 30),
        min_confidence=min_confidence,
        ignore=DEFAULT_IGNORE + extra_ignore,
        dry_run=args.dry_run,
    )
