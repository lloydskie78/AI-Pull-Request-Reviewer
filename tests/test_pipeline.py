import io
import sys
from types import SimpleNamespace

import requests

from ai_pr_reviewer import __main__ as cli
from ai_pr_reviewer.config import Config
from ai_pr_reviewer.github_client import ChangedFile, GitHub, PullRequest
from ai_pr_reviewer.pipeline import filter_findings, run, select_files
from ai_pr_reviewer.reviewer import ReviewSkipped
from ai_pr_reviewer.schema import Finding, LocatedFinding

PATCH = "@@ -1,2 +1,3 @@\n a\n+b\n c\n"


def cfg(**kw) -> Config:
    return Config(repo="o/r", pr_number=1, github_token="t", **kw)


def finding(line=2, confidence="high", severity="high") -> Finding:
    return Finding(
        line=line,
        severity=severity,
        category="bug",
        title="Bad thing",
        explanation="It breaks.",
        suggested_fix="Fix it.",
        confidence=confidence,
    )


def cf(name, patch=PATCH, status="modified") -> ChangedFile:
    return ChangedFile(filename=name, status=status, patch=patch, additions=1, deletions=0)


def test_select_files_skips_ignored_removed_and_unreadable():
    files = [
        cf("src/a.py"),
        cf("poetry.lock"),
        cf("old.py", status="removed"),
        cf("img.bin", patch=None),
        cf("huge.py", patch="x" * 100),
    ]
    keep, skipped = select_files(files, cfg(max_patch_chars=50))
    assert [f.filename for f in keep] == ["src/a.py"]
    assert dict(skipped) == {
        "img.bin": "no text diff available (binary or too large)",
        "huge.py": "diff too large",
    }


def test_select_files_caps_count():
    keep, skipped = select_files([cf(f"f{i}.py") for i in range(5)], cfg(max_files=2))
    assert len(keep) == 2
    assert len(skipped) == 3


def test_filter_drops_low_confidence_and_lines_outside_diff():
    items = [
        LocatedFinding(path="a.py", finding=finding(line=2, confidence="high")),
        LocatedFinding(path="a.py", finding=finding(line=2, confidence="low")),
        LocatedFinding(path="a.py", finding=finding(line=99, confidence="high")),
        LocatedFinding(path="other.py", finding=finding(line=2, confidence="high")),
    ]
    kept = filter_findings(items, {"a.py": {1, 2, 3}}, cfg(min_confidence="medium"))
    assert len(kept) == 1
    assert kept[0].path == "a.py"


def test_filter_sorts_by_severity_and_caps():
    items = [
        LocatedFinding(path="a.py", finding=finding(severity="low")),
        LocatedFinding(path="a.py", finding=finding(severity="critical")),
        LocatedFinding(path="a.py", finding=finding(severity="medium")),
    ]
    kept = filter_findings(items, {"a.py": {2}}, cfg(max_findings=2))
    assert [i.finding.severity for i in kept] == ["critical", "medium"]


class FakeGitHub:
    def __init__(self):
        self.posted = None

    def get_pull(self, number):
        return PullRequest(number=number, title="T", body="B", head_sha="abcdef1234")

    def list_files(self, number):
        return [cf("a.py"), cf("b.py")]

    def get_file_content(self, path, ref):
        return "a\nb\nc"

    def upsert_comment(self, number, body):
        self.posted = body

    def post_inline_comments(self, number, head_sha, comments):
        self.inline = comments


class FakeReviewer:
    def review(self, prompt):
        if 'path="b.py"' in prompt:
            raise ReviewSkipped("model refused")
        return [finding(line=2)]


def test_run_posts_one_comment_and_reports_skipped_files():
    gh = FakeGitHub()
    body = run(cfg(), github=gh, reviewer=FakeReviewer())
    assert gh.posted == body
    assert "<!-- ai-pr-reviewer -->" in body
    assert "`a.py:2`" in body
    assert "`b.py`: model refused" in body
    assert [(path, line) for path, line, _ in gh.inline] == [("a.py", 2)]


def test_inline_comments_skip_lines_commented_on_in_an_earlier_push():
    ours, sent = "<!-- ai-pr-reviewer -->\nold", []
    existing = [
        {"path": "a.py", "line": 2, "body": ours},
        {"path": "a.py", "line": None, "body": ours},  # outdated: the code under it changed
        {"path": "a.py", "line": 3, "body": "a human's comment"},
    ]

    class Session:
        headers = {}

        def request(self, method, url, timeout, **kwargs):
            sent.append((method, kwargs.get("json")))
            return SimpleNamespace(raise_for_status=lambda: None, json=lambda: existing)

    gh = GitHub("t", "o/r", session=Session())
    gh.post_inline_comments(1, "abc", [("a.py", 2, "dup"), ("a.py", 3, "new")])
    review = sent[-1][1]
    assert review["commit_id"] == "abc" and review["event"] == "COMMENT"
    assert [(c["line"], c["side"]) for c in review["comments"]] == [(3, "RIGHT")]

    sent.clear()
    gh.post_inline_comments(1, "abc", [("a.py", 2, "dup")])
    assert [method for method, _ in sent] == ["GET"]  # nothing new, so no empty review


def test_rejected_inline_comments_do_not_fail_the_run(capsys):
    class Rejecting(FakeGitHub):
        def post_inline_comments(self, *args):
            raise requests.HTTPError("422 line must be part of the diff")

    gh = Rejecting()
    run(cfg(), github=gh, reviewer=FakeReviewer())
    assert gh.posted is not None and "inline comments not posted" in capsys.readouterr().err


def test_a_push_is_reviewed_and_commented_on_its_last_commit():
    sent = []
    compare = {
        "commits": [{"sha": "f" * 40, "commit": {"message": "Fix thing\n\ndetails"}}],
        "files": [{"filename": "a.py", "status": "modified", "patch": PATCH}],
    }

    class Session:
        headers = {}

        def request(self, method, url, timeout, **kwargs):
            sent.append((method, url.split("/repos/o/r")[1], kwargs.get("json")))
            return SimpleNamespace(raise_for_status=lambda: None, json=lambda: compare, content=b"a\nb\nc")

    run(cfg(commit_range=("b" * 40, "f" * 40)), github=GitHub("t", "o/r", session=Session()), reviewer=FakeReviewer())
    method, path, payload = sent[-1]
    assert (method, path) == ("POST", f"/commits/{'f' * 40}/comments") and "`a.py:2`" in payload["body"]
    assert not any("/pulls" in path or "/issues" in path for _, path, _ in sent)


def test_cli_output_survives_a_cp1252_pipe(monkeypatch):
    pipe = io.TextIOWrapper(io.BytesIO(), encoding="cp1252")  # what Windows gives a redirected stdout
    monkeypatch.setattr(sys, "stdout", pipe)
    monkeypatch.setattr(cli, "load_config", lambda: None)
    monkeypatch.setattr(cli, "run", lambda cfg: print("🤖"))
    assert cli.main() == 0
    pipe.flush()
    assert pipe.buffer.getvalue().decode("utf-8").strip() == "🤖"


def test_run_dry_run_does_not_post(capsys):
    gh = FakeGitHub()
    run(cfg(dry_run=True), github=gh, reviewer=FakeReviewer())
    assert gh.posted is None
    assert "AI review" in capsys.readouterr().out
