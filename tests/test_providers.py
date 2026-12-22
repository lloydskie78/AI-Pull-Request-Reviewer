"""Provider selection, key handling, and the OpenAI-style reviewers, with the network replaced by a fake `post`."""

import json

import pytest

from ai_pr_reviewer import http_reviewers
from ai_pr_reviewer.config import Config, ConfigError, load_config
from ai_pr_reviewer.http_reviewers import OpenAIChatReviewer, OpenAIResponsesReviewer, ProviderHTTPError
from ai_pr_reviewer.providers import ProviderError, describe, get_provider, load_dotenv, make_reviewer
from ai_pr_reviewer.reviewer import ClaudeReviewer, ReviewRefused, ReviewSkipped, ReviewTruncated

SECRET = "sk-test-secret-value"
BASE_ENV = {"GITHUB_REPOSITORY": "o/r", "PR_NUMBER": "1", "GITHUB_TOKEN": "gh-token"}
FINDINGS = json.dumps({"findings": [{
    "line": 3, "severity": "high", "category": "bug", "title": "t", "explanation": "e", "suggested_fix": "f", "confidence": "high",
}]})


class Resp:
    def __init__(self, status=200, body=None, text=""):
        self.status_code, self._body, self.text = status, body, text

    def json(self):
        if self._body is None:
            raise ValueError("not json")
        return self._body


class FakePost:
    """Plays back queued responses and records every request."""

    def __init__(self, *responses):
        self.queue, self.calls = list(responses), []

    def __call__(self, url, headers=None, json=None, timeout=None):
        self.calls.append({"url": url, "headers": headers, "json": json})
        return self.queue.pop(0)


def responses_body(text, status="completed", reason=None, usage=(100, 50)):
    body = {"status": status, "model": "gpt-x-2026-01-01",
            "output": [{"type": "message", "content": [{"type": "output_text", "text": text}]}],
            "usage": {"input_tokens": usage[0], "output_tokens": usage[1]}}
    if reason:
        body["incomplete_details"] = {"reason": reason}
    return body


def chat_body(content, finish="stop", refusal=None):
    return {"model": "some-model", "choices": [{"finish_reason": finish, "message": {"content": content, "refusal": refusal}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 4}}


def reviewer(cls, provider, post, key=SECRET, retries=2):
    p = get_provider(provider)
    return cls(p, "m", "high", key, p.base_url or "http://local/v1", max_retries=retries, post=post)


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(http_reviewers, "_sleep", lambda s: None)


# ---- registry and keys


def test_codex_is_an_alias_for_openai_and_unknown_names_list_the_options():
    assert get_provider("Codex").name == "openai"
    assert get_provider(None).name == "anthropic"
    with pytest.raises(ProviderError, match="openrouter"):
        get_provider("nope")


def test_describe_shows_variable_names_never_key_values():
    out = describe({"OPENAI_API_KEY": SECRET})
    assert "OPENAI_API_KEY" in out and "key set" in out and SECRET not in out


def test_dotenv_fills_only_unset_variables_and_reports_names_only(tmp_path):
    f = tmp_path / ".env"
    f.write_text(f"# comment\nOPENAI_API_KEY='{SECRET}'\nexport GROQ_API_KEY=abc\nKEPT=new\nEMPTY=\n", encoding="utf-8")
    env = {"KEPT": "old"}
    assert load_dotenv(f, env) == ["OPENAI_API_KEY", "GROQ_API_KEY"]
    assert env == {"KEPT": "old", "OPENAI_API_KEY": SECRET, "GROQ_API_KEY": "abc"}
    assert load_dotenv(tmp_path / "missing.env", {}) == []


def test_make_reviewer_picks_the_right_class_and_uses_the_generic_key():
    assert isinstance(make_reviewer("codex", "m", env={"OPENAI_API_KEY": SECRET}), OpenAIResponsesReviewer)
    assert isinstance(make_reviewer("groq", "m", env={"REVIEW_API_KEY": SECRET}), OpenAIChatReviewer)
    assert isinstance(make_reviewer("anthropic", None, env={"ANTHROPIC_API_KEY": SECRET}), ClaudeReviewer)
    assert isinstance(make_reviewer("ollama", "llama", env={}), OpenAIChatReviewer)  # local, no key needed


def test_make_reviewer_fails_before_any_call_without_a_key_model_or_address():
    with pytest.raises(ProviderError, match="OPENAI_API_KEY"):
        make_reviewer("openai", "m", env={})
    with pytest.raises(ProviderError, match="--model"):
        make_reviewer("openai", None, env={"OPENAI_API_KEY": SECRET})
    with pytest.raises(ProviderError, match="REVIEW_BASE_URL"):
        make_reviewer("custom", "m", env={})
    assert SECRET not in repr(make_reviewer("openai", "m", env={"OPENAI_API_KEY": SECRET}))


# ---- config


def test_config_defaults_to_claude_and_treats_empty_values_as_unset():
    cfg = load_config([], BASE_ENV)
    assert (cfg.provider, cfg.model) == ("anthropic", "claude-opus-5-5")
    cfg = load_config([], BASE_ENV | {"REVIEW_PROVIDER": "", "REVIEW_MODEL": "", "REVIEW_EFFORT": "", "REVIEW_BASE_URL": ""})
    assert (cfg.provider, cfg.model, cfg.effort, cfg.base_url) == ("anthropic", "claude-opus-5-5", "high", None)


def test_config_for_another_provider_needs_a_model_and_a_key():
    with pytest.raises(ConfigError, match="no default model"):
        load_config([], BASE_ENV | {"REVIEW_PROVIDER": "openai", "OPENAI_API_KEY": SECRET})
    with pytest.raises(ConfigError, match="OPENAI_API_KEY") as err:
        load_config(["--provider", "codex", "--model", "m"], BASE_ENV)
    assert SECRET not in str(err.value)
    cfg = load_config(["--provider", "codex", "--model", "m"], BASE_ENV | {"OPENAI_API_KEY": SECRET})
    assert (cfg.provider, cfg.model) == ("openai", "m")
    with pytest.raises(ConfigError, match="REVIEW_BASE_URL"):
        load_config(["--provider", "custom", "--model", "m"], BASE_ENV)


def test_config_never_prints_the_github_token():
    assert "gh-token" not in repr(load_config([], BASE_ENV))
    assert "gh-token" not in repr(Config(repo="o/r", pr_number=1, github_token="gh-token"))


def test_list_providers_prints_and_exits(capsys):
    with pytest.raises(SystemExit) as exit_info:
        load_config(["--list-providers"], {"GROQ_API_KEY": SECRET})
    out = capsys.readouterr().out
    assert exit_info.value.code == 0 and "groq" in out and SECRET not in out


# ---- OpenAI Responses API (Codex and GPT models)


def test_responses_success_maps_findings_usage_and_sends_the_key_only_as_a_header():
    post = FakePost(Resp(body=responses_body(FINDINGS)))
    result = reviewer(OpenAIResponsesReviewer, "openai", post).review_full("the prompt")
    assert [f.line for f in result.findings] == [3]
    assert result.model == "gpt-x-2026-01-01" and result.usage["input_tokens"] == 100 and result.usage["output_tokens"] == 50
    call = post.calls[0]
    assert call["url"] == "https://api.openai.com/v1/responses" and call["headers"]["Authorization"] == f"Bearer {SECRET}"
    assert call["json"]["input"] == "the prompt" and call["json"]["text"]["format"]["type"] == "json_schema"
    assert call["json"]["reasoning"] == {"effort": "high"}
    assert SECRET not in json.dumps(call["json"]) and SECRET not in result.raw


def test_unsupported_optional_features_are_dropped_one_by_one_on_http_400():
    post = FakePost(Resp(400, {"error": {"message": "reasoning not supported"}}),
                    Resp(400, {"error": {"message": "json_schema not supported"}}),
                    Resp(body=responses_body("```json\n" + FINDINGS + "\n```")))
    result = reviewer(OpenAIResponsesReviewer, "openai", post).review_full("p")
    assert result.extra["dropped"] == ["effort", "json_schema"] and len(result.findings) == 1
    assert "reasoning" not in post.calls[1]["json"] and post.calls[2]["json"]["text"]["format"] == {"type": "json_object"}
    assert "JSON schema" in post.calls[2]["json"]["instructions"]  # the schema moves into the prompt


def test_a_real_400_such_as_a_bad_model_name_surfaces_the_first_message():
    post = FakePost(*[Resp(400, {"error": {"message": "model not found"}})] * 3)
    with pytest.raises(ProviderHTTPError, match="model not found") as err:
        reviewer(OpenAIResponsesReviewer, "openai", post).review_full("p")
    assert err.value.status_code == 400 and len(post.calls) == 3


def test_transient_errors_retry_but_auth_errors_do_not():
    post = FakePost(Resp(429, {"error": {"message": "slow down"}}), Resp(body=responses_body(FINDINGS)))
    assert reviewer(OpenAIResponsesReviewer, "openai", post).review_full("p").findings
    assert len(post.calls) == 2

    post = FakePost(Resp(401, {"error": {"message": "bad key"}}))
    with pytest.raises(ProviderHTTPError) as err:
        reviewer(OpenAIResponsesReviewer, "openai", post).review_full("p")
    assert err.value.status_code == 401 and len(post.calls) == 1 and SECRET not in str(err.value)

    post = FakePost(Resp(503, {}))
    with pytest.raises(ProviderHTTPError):
        reviewer(OpenAIResponsesReviewer, "openai", post, retries=0).review_full("p")  # the eval counts retries itself
    assert len(post.calls) == 1


def test_responses_refusal_truncation_and_garbage_are_distinct_outcomes():
    refusal = {"status": "completed", "output": [{"type": "message", "content": [{"type": "refusal", "refusal": "no"}]}]}
    with pytest.raises(ReviewRefused):
        reviewer(OpenAIResponsesReviewer, "openai", FakePost(Resp(body=refusal))).review_full("p")
    cut = responses_body('{"findings": [', status="incomplete", reason="max_output_tokens")
    with pytest.raises(ReviewTruncated):
        reviewer(OpenAIResponsesReviewer, "openai", FakePost(Resp(body=cut))).review_full("p")
    with pytest.raises(ReviewSkipped, match="no structured output"):
        reviewer(OpenAIResponsesReviewer, "openai", FakePost(Resp(body=responses_body("sorry, I cannot")))).review_full("p")


# ---- chat-completions providers (Gemini, OpenRouter, Groq, Ollama, custom ...)


def test_chat_parses_fenced_json_and_reasoning_tags_and_reads_usage():
    text = "<think>hmm</think>Here you go:\n```json\n" + FINDINGS + "\n```"
    result = reviewer(OpenAIChatReviewer, "groq", FakePost(Resp(body=chat_body(text)))).review_full("p")
    assert len(result.findings) == 1 and result.usage == {
        "input_tokens": 10, "output_tokens": 4, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}


def test_chat_request_shape_differs_per_provider():
    post = FakePost(Resp(body=chat_body(FINDINGS)))
    reviewer(OpenAIChatReviewer, "gemini", post).review_full("p")
    sent = post.calls[0]["json"]
    assert post.calls[0]["url"].endswith("/openai/chat/completions") and sent["reasoning_effort"] == "high"
    assert sent["messages"][1] == {"role": "user", "content": "p"} and sent["max_tokens"] == 16000

    post = FakePost(Resp(body=chat_body(FINDINGS)))
    reviewer(OpenAIChatReviewer, "ollama", post, key=None).review_full("p")
    assert "Authorization" not in post.calls[0]["headers"] and "reasoning_effort" not in post.calls[0]["json"]


def test_chat_length_and_content_filter_map_to_truncated_and_refused():
    with pytest.raises(ReviewTruncated):
        reviewer(OpenAIChatReviewer, "groq", FakePost(Resp(body=chat_body("{", finish="length")))).review_full("p")
    with pytest.raises(ReviewRefused):
        reviewer(OpenAIChatReviewer, "groq", FakePost(Resp(body=chat_body("", finish="content_filter")))).review_full("p")
    with pytest.raises(ReviewSkipped):
        reviewer(OpenAIChatReviewer, "groq", FakePost(Resp(body={"choices": []}))).review_full("p")
