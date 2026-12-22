"""The Claude call: one structured-output request per changed file."""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Protocol

import anthropic

from .prompts import SYSTEM_PROMPT
from .schema import FileReview, Finding

FALLBACK_BETA = "server-side-fallback-2026-07-01"


@dataclass(frozen=True)
class ReviewResult:
    """What came back from one model call, with the metadata the eval needs."""

    findings: list[Finding]
    model: str
    usage: dict[str, int]
    stop_reason: str
    latency_s: float
    raw: str = ""
    extra: dict = field(default_factory=dict)


class Reviewer(Protocol):
    """What the pipeline and the eval need from any provider: ClaudeReviewer, or the OpenAI-style ones."""

    def review(self, user_prompt: str) -> list[Finding]: ...

    def review_full(self, user_prompt: str) -> ReviewResult: ...


class ReviewSkipped(Exception):
    """The model declined, or returned nothing usable, for this file."""

    def __init__(self, message: str, result: ReviewResult | None = None):
        super().__init__(message)
        self.result = result  # usage/model of the call that was skipped, when it completed


class ReviewRefused(ReviewSkipped):
    """A safety classifier declined (stop_reason == "refusal")."""


class ReviewTruncated(ReviewSkipped):
    """The response was cut off at max_tokens."""


def _usage(response) -> dict[str, int]:
    u = response.usage
    return {
        "input_tokens": u.input_tokens or 0,
        "output_tokens": u.output_tokens or 0,
        "cache_read_input_tokens": getattr(u, "cache_read_input_tokens", 0) or 0,
        "cache_creation_input_tokens": getattr(u, "cache_creation_input_tokens", 0) or 0,
    }


class ClaudeReviewer:
    def __init__(self, model: str, effort: str, client: anthropic.Anthropic | None = None):
        self.model = model
        self.effort = effort
        # Credentials come from the environment (ANTHROPIC_API_KEY); the SDK retries transient errors itself.
        self.client = client or anthropic.Anthropic()

    def review_full(self, user_prompt: str) -> ReviewResult:
        started = time.monotonic()
        response = self.client.beta.messages.parse(
            model=self.model,
            max_tokens=16000,
            betas=[FALLBACK_BETA],
            # If a safety classifier declines, the API re-runs the request on Anthropic's recommended fallback.
            fallbacks="default",
            output_config={"effort": self.effort},
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": user_prompt}],
            output_format=FileReview,
        )
        latency = time.monotonic() - started
        parsed = response.parsed_output
        result = ReviewResult(
            findings=list(parsed.findings) if parsed is not None else [],
            model=response.model,
            usage=_usage(response),
            stop_reason=response.stop_reason or "",
            latency_s=latency,
            raw=parsed.model_dump_json(indent=2) if parsed is not None else "",
        )

        if response.stop_reason == "refusal":
            category = getattr(response.stop_details, "category", None)
            raise ReviewRefused(f"model refused (category: {category})", result)
        if response.stop_reason == "max_tokens":
            raise ReviewTruncated("response was cut off at max_tokens", result)
        if parsed is None:
            raise ReviewSkipped("no structured output returned", result)
        return result

    def review(self, user_prompt: str) -> list[Finding]:
        return self.review_full(user_prompt).findings
