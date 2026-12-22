"""Tests for the eval harness itself: the grader, the case builder, and how the runner treats failures."""

import json
from types import SimpleNamespace

import pytest

from ai_pr_reviewer.reviewer import ReviewRefused, ReviewResult, ReviewSkipped, ReviewTruncated
from ai_pr_reviewer.schema import Finding
from evals.build_cases import bug_regions, fence, unified_patch
from evals.grade import grade_case, in_region
from evals.run_eval import Run, call_with_ceiling, Ceiling

PATCH = "@@ -1,3 +1,4 @@\n a\n+b\n c\n+d\n"  # new-side lines 1..4 are all visible


def finding(line, confidence="high") -> Finding:
    return Finding(line=line, severity="high", category="bug", title="t", explanation="e", suggested_fix="f", confidence=confidence)


def case(label="buggy", regions=((2, 2),)) -> dict:
    return {
        "id": f"x-1:{label}", "pair_id": "x-1", "label": label, "path": "m.py", "title": "Update m.py", "patch": PATCH,
        "content": "a\nb\nc\nd", "tags": [f"bug/{label}", label, "o/r"], "url": "http://example",
        "expected": {"regions": [list(r) for r in regions]} if label == "buggy" else None,
    }


# ---- grader


def test_buggy_found_within_tolerance():
    grade, meta = grade_case(case(), [finding(4)])  # region is line 2; tolerance 3 -> 4 counts
    assert grade["hit"] == 1 and grade["correct"] == 1 and grade["extra"] == 0
    assert meta["n_matching"] == 1


def test_buggy_missed_when_finding_is_far_away_or_absent():
    far = case(regions=((1, 1),))
    assert grade_case(far, [finding(5)])[0]["hit"] == 0  # line 5 is outside the diff, so it is filtered first
    assert grade_case(case(), [])[0]["correct"] == 0


def test_low_confidence_findings_are_not_visible_so_do_not_count():
    grade, _ = grade_case(case(), [finding(2, confidence="low")])
    assert grade["hit"] == 0


def test_clean_case_correct_only_with_no_visible_findings():
    assert grade_case(case("clean"), [])[0] == {"correct": 1, "false_alarm": 0, "extra": 0, "refused": 0}
    grade, _ = grade_case(case("clean"), [finding(2)])
    assert grade["correct"] == 0 and grade["false_alarm"] == 1 and grade["extra"] == 1


def test_refusal_is_incorrect_and_tracked_separately_never_a_negative_answer():
    assert grade_case(case("clean"), [], refused=True)[0] == {"correct": 0, "refused": 1}


def test_in_region():
    assert in_region(10, [[5, 6], [12, 12]]) and not in_region(20, [[5, 6]])


# ---- case builder


def test_bug_regions_for_changed_lines_and_for_missing_code():
    fixed = ["a", "b", "c", "d"]
    assert bug_regions(fixed, ["a", "B", "c", "d"]) == [[2, 2]]  # replace
    assert bug_regions(fixed, ["a", "b", "x", "c", "d"]) == [[3, 3]]  # insert
    assert bug_regions(fixed, ["a", "b", "d"]) == [[2, 3]]  # the fix added "c"; the gap sits between lines 2 and 3


def test_patch_has_no_file_headers_and_inverts():
    patch = unified_patch(["a", "b"], ["a", "c"])
    assert patch.startswith("@@") and "---" not in patch.splitlines()[0]
    assert "-b" in patch and "+c" in patch


def test_fence_outgrows_backticks_in_the_text():
    assert fence("no ticks") == "```"
    assert fence("code ```` inside") == "`````"


# ---- runner: failures land in errors.jsonl, never in results.jsonl as a zero


class StubReviewer:
    def __init__(self, behaviour):
        self.behaviour = behaviour

    def review_full(self, prompt):
        return self.behaviour()


def result(model="claude-opus-5-5", findings=()) -> ReviewResult:
    usage = {"input_tokens": 10, "output_tokens": 5, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    return ReviewResult(findings=list(findings), model=model, usage=usage, stop_reason="end_turn", latency_s=1.0, raw="{}")


def run_one(tmp_path, behaviour, label="buggy"):
    args = SimpleNamespace(reviewer="llm", provider="anthropic", model="claude-opus-5-5", timeout_s=0)
    (tmp_path / "v").mkdir(exist_ok=True)
    run = Run(args, tmp_path, tmp_path / "v", StubReviewer(behaviour))
    run.one(case(label), 0)
    read = lambda name: [json.loads(l) for l in (tmp_path / "v" / name).read_text(encoding="utf-8").splitlines()] if (tmp_path / "v" / name).exists() else []
    return read("results.jsonl"), read("errors.jsonl")


def test_a_successful_review_writes_a_row_and_a_trace(tmp_path):
    rows, errors = run_one(tmp_path, lambda: result(findings=[finding(2)]))
    assert errors == [] and rows[0]["grade"]["hit"] == 1 and rows[0]["model"] == "claude-opus-5-5"
    assert rows[0]["usage"]["input_tokens"] == 10
    assert (tmp_path / "v" / "traces" / "x-1_buggy_rep0.json").exists()


def test_an_api_failure_is_an_error_not_a_zero(tmp_path):
    def boom():
        raise RuntimeError("connection reset")

    rows, errors = run_one(tmp_path, boom)
    assert rows == [] and errors[0]["class"] == "harness_error"


def test_unparseable_output_is_an_error_not_a_negative_answer(tmp_path):
    def empty():
        raise ReviewSkipped("no structured output returned", result())

    rows, errors = run_one(tmp_path, empty, label="clean")
    assert rows == [] and errors[0]["class"] == "unparseable_output"  # must not score as "clean, no findings"


def test_refusal_is_a_graded_outcome_and_truncation_is_not_scored(tmp_path):
    rows, _ = run_one(tmp_path, lambda: (_ for _ in ()).throw(ReviewRefused("declined", result())), label="clean")
    assert rows[0]["grade"] == {"correct": 0, "refused": 1}
    (tmp_path / "v" / "results.jsonl").unlink()
    rows, _ = run_one(tmp_path, lambda: (_ for _ in ()).throw(ReviewTruncated("cut off", result())))
    assert rows[0]["status"] == "truncated" and rows[0]["grade"] == {}


def test_a_substituted_model_fails_the_attempt(tmp_path):
    rows, errors = run_one(tmp_path, lambda: result(model="claude-opus-5"))
    assert rows == [] and errors[0]["class"] == "served_model_mismatch"


def test_wall_clock_ceiling_frees_the_slot():
    import time

    with pytest.raises(Ceiling):
        call_with_ceiling(lambda: time.sleep(5), 0.05)
