"""Scores one review against the known location of the bug. Deterministic, no model involved.

What is graded is what a person would see on the pull request: the findings left after the reviewer's own
confidence floor and diff-line filter (`ai_pr_reviewer.pipeline.filter_findings`), not the raw model output.

A buggy case is "found" when a visible finding lands within TOLERANCE lines of a region the fix touched.
A clean case is "correct" only when nothing is visible.
"""

from __future__ import annotations

from ai_pr_reviewer.config import Config
from ai_pr_reviewer.diff import new_side_lines
from ai_pr_reviewer.pipeline import filter_findings
from ai_pr_reviewer.schema import Finding, LocatedFinding

TOLERANCE = 3
GRADER_VERSION = "1"


def visible_findings(case: dict, findings: list[Finding], cfg: Config | None = None) -> list[Finding]:
    cfg = cfg or Config(repo="eval/eval", pr_number=0, github_token="unused")
    located = [LocatedFinding(path=case["path"], finding=f) for f in findings]
    kept = filter_findings(located, {case["path"]: new_side_lines(case["patch"])}, cfg)
    return [item.finding for item in kept]


def in_region(line: int, regions: list[list[int]], tolerance: int = TOLERANCE) -> bool:
    return any(lo - tolerance <= line <= hi + tolerance for lo, hi in regions)


def grade_case(
    case: dict, findings: list[Finding], *, refused: bool = False, cfg: Config | None = None
) -> tuple[dict[str, float], dict]:
    """Returns (grade, meta). `grade` goes in the report; `meta` carries the counts the summary needs."""
    if refused:
        return {"correct": 0, "refused": 1}, {"n_findings": 0, "n_matching": 0, "visible": []}

    visible = visible_findings(case, findings, cfg)
    meta = {"raw_findings": len(findings), "visible": [f.model_dump() for f in visible]}

    if case["label"] == "buggy":
        regions = case["expected"]["regions"]
        matching = [f for f in visible if in_region(f.line, regions)]
        grade = {
            "correct": int(bool(matching)),
            "hit": int(bool(matching)),
            "extra": len(visible) - len(matching),
            "refused": 0,
        }
        meta |= {"n_findings": len(visible), "n_matching": len(matching)}
    else:
        grade = {
            "correct": int(not visible),
            "false_alarm": int(bool(visible)),
            "extra": len(visible),
            "refused": 0,
        }
        meta |= {"n_findings": len(visible), "n_matching": 0}
    return grade, meta
