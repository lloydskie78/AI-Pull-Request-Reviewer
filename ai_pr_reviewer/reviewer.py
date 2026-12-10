"""The Claude call: one structured-output request per changed file."""

from __future__ import annotations

import anthropic

from .prompts import SYSTEM_PROMPT
from .schema import FileReview, Finding

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class ReviewSkipped(Exception):
    """The model declined, or returned nothing usable, for this file."""


class ClaudeReviewer:
    def __init__(self, model: str, effort: str, client: anthropic.Anthropic | None = None):
        self.model = model
        self.effort = effort
        # Credentials come from the environment (ANTHROPIC_API_KEY); the SDK retries transient errors itself.
        self.client = client or anthropic.Anthropic()

    def review(self, user_prompt: str) -> list[Finding]:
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

        if response.stop_reason == "refusal":
            category = getattr(response.stop_details, "category", None)
            raise ReviewSkipped(f"model refused (category: {category})")
        if response.stop_reason == "max_tokens":
            raise ReviewSkipped("response was cut off at max_tokens")
        if response.parsed_output is None:
            raise ReviewSkipped("no structured output returned")
        return response.parsed_output.findings
