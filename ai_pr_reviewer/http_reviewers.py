"""Reviewers for OpenAI and any OpenAI-compatible API, over plain HTTPS (`requests`), so no extra SDK is needed.

Two wire formats:
  * OpenAIResponsesReviewer: POST /responses. OpenAI's current API, and the only one that serves its Codex models.
  * OpenAIChatReviewer: POST /chat/completions. Gemini, OpenRouter, Groq, Mistral, DeepSeek, xAI, Together, Ollama
    and most self-hosted servers speak this one.

Both ask for output that matches the FileReview JSON schema. Optional request fields (reasoning effort, strict
schema output) are dropped one by one when a server rejects them with HTTP 400, so a model that lacks a feature
still works; what was dropped is recorded in ReviewResult.extra["dropped"].
"""

from __future__ import annotations

import json
import random
import re
import time
from dataclasses import replace

import requests

from .prompts import SYSTEM_PROMPT
from .providers import Provider
from .reviewer import ReviewRefused, ReviewResult, ReviewSkipped, ReviewTruncated
from .schema import FileReview

MAX_OUTPUT_TOKENS = 16000
RETRY_STATUS = (408, 409, 429, 500, 502, 503, 504)
EFFORT = {"low": "low", "medium": "medium", "high": "high", "xhigh": "high", "max": "high"}
SCHEMA = FileReview.model_json_schema()
SCHEMA_NOTE = (
    "\n\nReply with ONLY a JSON object (no prose, no code fences) that matches this JSON schema:\n" + json.dumps(SCHEMA)
)

_sleep = time.sleep  # replaced in tests


class ProviderHTTPError(Exception):
    """The API answered with an error status. The message never includes request headers or keys."""

    def __init__(self, status_code: int, message: str):
        super().__init__(f"HTTP {status_code}: {message}")
        self.status_code = status_code


def _error_message(resp) -> str:
    try:
        body = resp.json()
        err = body.get("error", body) if isinstance(body, dict) else body
        if isinstance(err, dict):
            return str(err.get("message") or err)[:400]
        return str(err)[:400]
    except Exception:  # noqa: BLE001 - the body was not JSON
        return (getattr(resp, "text", "") or "")[:400]


def parse_review(text: str) -> FileReview | None:
    """Pull a FileReview out of model text: tolerates <think> blocks, code fences and prose around the JSON."""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.S).strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.S)
    candidates = [text]
    if fenced:
        candidates.append(fenced.group(1).strip())
    if "{" in text and "}" in text:
        candidates.append(text[text.index("{") : text.rindex("}") + 1])
    for candidate in candidates:
        try:
            return FileReview.model_validate_json(candidate)
        except ValueError:
            continue
    return None


class _HTTPReviewer:
    path = ""

    def __init__(self, provider: Provider, model: str, effort: str, api_key: str | None, base_url: str, *,
                 max_retries: int = 2, timeout: float = 300.0, post=None):
        self.provider, self.model, self.effort = provider, model, effort
        self._api_key = api_key  # only ever placed in the Authorization header
        self.base_url = base_url.rstrip("/")
        self.max_retries, self.timeout = max_retries, timeout
        self._post = post or requests.post

    def __repr__(self) -> str:  # no key
        return f"{type(self).__name__}(provider={self.provider.name!r}, model={self.model!r})"

    # ---- per-API parts
    def optional_features(self) -> list[str]:
        raise NotImplementedError

    def build_payload(self, prompt: str, features: set[str]) -> dict:
        raise NotImplementedError

    def parse_response(self, data: dict) -> tuple[str, str, str, dict, str]:
        """-> (text, refusal, stop_reason, usage, served_model)"""
        raise NotImplementedError

    # ---- shared
    def _instructions(self, features: set[str]) -> str:
        return SYSTEM_PROMPT if "json_schema" in features else SYSTEM_PROMPT + SCHEMA_NOTE

    def _send(self, payload: dict):
        headers = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        attempt = 0
        while True:
            try:
                resp = self._post(self.base_url + self.path, headers=headers, json=payload, timeout=self.timeout)
            except (requests.ConnectionError, requests.Timeout):
                if attempt >= self.max_retries:
                    raise
            else:
                if resp.status_code not in RETRY_STATUS or attempt >= self.max_retries:
                    return resp
            attempt += 1
            _sleep(min(30.0, 2.0**attempt) * random.uniform(0.5, 1.0))

    def _call(self, prompt: str) -> tuple[dict, list[str]]:
        features, dropped, first_error = self.optional_features(), [], None
        while True:
            resp = self._send(self.build_payload(prompt, set(features)))
            if resp.status_code == 400 and features:
                first_error = first_error or _error_message(resp)
                dropped.append(features.pop(0))
                continue
            if resp.status_code >= 400:
                raise ProviderHTTPError(resp.status_code, first_error if (resp.status_code == 400 and first_error) else _error_message(resp))
            return resp.json(), dropped

    def review_full(self, user_prompt: str) -> ReviewResult:
        started = time.monotonic()
        data, dropped = self._call(user_prompt)
        text, refusal, stop, usage, served = self.parse_response(data)
        result = ReviewResult(
            findings=[], model=served or self.model, usage=usage, stop_reason=stop,
            latency_s=time.monotonic() - started, raw=text, extra={"provider": self.provider.name, "dropped": dropped},
        )
        if refusal or stop == "refusal":
            raise ReviewRefused(f"model refused ({refusal[:120] or 'content filter'})", result)
        if stop == "max_tokens":
            raise ReviewTruncated("response was cut off at the output limit", result)
        review = parse_review(text)
        if review is None:
            raise ReviewSkipped("no structured output returned", result)
        return replace(result, findings=list(review.findings), raw=review.model_dump_json(indent=2))

    def review(self, user_prompt: str):
        return self.review_full(user_prompt).findings


class OpenAIResponsesReviewer(_HTTPReviewer):
    path = "/responses"

    def optional_features(self) -> list[str]:
        return ["effort", "json_schema"]

    def build_payload(self, prompt: str, features: set[str]) -> dict:
        fmt = (
            {"type": "json_schema", "name": "file_review", "schema": SCHEMA, "strict": False}
            if "json_schema" in features
            else {"type": "json_object"}
        )
        payload = {
            "model": self.model,
            "instructions": self._instructions(features),
            "input": prompt,
            "max_output_tokens": MAX_OUTPUT_TOKENS,
            "text": {"format": fmt},
        }
        if "effort" in features:
            payload["reasoning"] = {"effort": EFFORT.get(self.effort, "high")}
        return payload

    def parse_response(self, data: dict):
        if data.get("status") == "failed":
            raise ReviewSkipped(f"provider reported a failure: {(data.get('error') or {}).get('message', 'unknown')}")
        parts, refusal = [], ""
        for item in data.get("output") or []:
            if item.get("type") != "message":
                continue
            for part in item.get("content") or []:
                if part.get("type") == "output_text":
                    parts.append(part.get("text") or "")
                elif part.get("type") == "refusal":
                    refusal = part.get("refusal") or "refused"
        reason = (data.get("incomplete_details") or {}).get("reason")
        if refusal or reason == "content_filter":
            stop = "refusal"
        elif data.get("status") == "incomplete":
            stop = "max_tokens" if reason in (None, "max_output_tokens") else reason
        else:
            stop = "end_turn"
        u = data.get("usage") or {}
        usage = {"input_tokens": u.get("input_tokens", 0) or 0, "output_tokens": u.get("output_tokens", 0) or 0,
                 "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
        return "".join(parts), refusal, stop, usage, data.get("model", "")


class OpenAIChatReviewer(_HTTPReviewer):
    path = "/chat/completions"

    def optional_features(self) -> list[str]:
        return (["effort"] if self.provider.effort_param else []) + ["json_schema"]

    def build_payload(self, prompt: str, features: set[str]) -> dict:
        fmt = (
            {"type": "json_schema", "json_schema": {"name": "file_review", "schema": SCHEMA}}
            if "json_schema" in features
            else {"type": "json_object"}
        )
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": self._instructions(features)}, {"role": "user", "content": prompt}],
            self.provider.token_param: MAX_OUTPUT_TOKENS,
            "response_format": fmt,
        }
        if "effort" in features and self.provider.effort_param:
            payload[self.provider.effort_param] = EFFORT.get(self.effort, "high")
        return payload

    def parse_response(self, data: dict):
        choices = data.get("choices") or []
        if not choices:
            raise ReviewSkipped("the provider returned no choices")
        choice = choices[0]
        message = choice.get("message") or {}
        content = message.get("content") or ""
        if isinstance(content, list):  # some servers return content parts
            content = "".join(p.get("text", "") for p in content if isinstance(p, dict))
        refusal = message.get("refusal") or ""
        finish = choice.get("finish_reason")
        if refusal or finish == "content_filter":
            stop = "refusal"
        elif finish == "length":
            stop = "max_tokens"
        else:
            stop = "end_turn"
        u = data.get("usage") or {}
        usage = {"input_tokens": u.get("prompt_tokens", 0) or 0, "output_tokens": u.get("completion_tokens", 0) or 0,
                 "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
        return content, refusal, stop, usage, data.get("model", "")
