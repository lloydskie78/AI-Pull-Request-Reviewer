from ai_pr_reviewer.config import Config
from ai_pr_reviewer.github_client import ChangedFile, PullRequest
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


def test_run_dry_run_does_not_post(capsys):
    gh = FakeGitHub()
    run(cfg(dry_run=True), github=gh, reviewer=FakeReviewer())
    assert gh.posted is None
    assert "AI review" in capsys.readouterr().out
