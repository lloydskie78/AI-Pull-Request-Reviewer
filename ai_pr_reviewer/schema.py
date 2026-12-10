"""The shape of a review, enforced on the model's output."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel

Severity = Literal["critical", "high", "medium", "low"]
Category = Literal["bug", "security", "quality"]
Confidence = Literal["low", "medium", "high"]

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
CONFIDENCE_ORDER = {"low": 0, "medium": 1, "high": 2}


class Finding(BaseModel):
    line: int
    severity: Severity
    category: Category
    title: str
    explanation: str
    suggested_fix: str
    confidence: Confidence


class FileReview(BaseModel):
    findings: list[Finding]


class LocatedFinding(BaseModel):
    """A finding plus the file it belongs to."""

    path: str
    finding: Finding
