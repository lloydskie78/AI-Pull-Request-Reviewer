import json

import pytest

from ai_pr_reviewer.config import ConfigError, load_config


def test_reads_pr_number_from_actions_event(tmp_path):
    event = tmp_path / "event.json"
    event.write_text(json.dumps({"pull_request": {"number": 42}}))
    cfg = load_config(
        [],
        env={"GITHUB_REPOSITORY": "o/r", "GITHUB_TOKEN": "t", "GITHUB_EVENT_PATH": str(event)},
    )
    assert (cfg.repo, cfg.pr_number, cfg.model) == ("o/r", 42, "claude-opus-5-5")


def test_flags_override_env():
    cfg = load_config(
        ["--repo", "x/y", "--pr", "7", "--min-confidence", "high", "--dry-run"],
        env={"GITHUB_REPOSITORY": "o/r", "GITHUB_TOKEN": "t"},
    )
    assert (cfg.repo, cfg.pr_number, cfg.min_confidence, cfg.dry_run) == ("x/y", 7, "high", True)


def test_extra_ignore_patterns():
    cfg = load_config(
        ["--pr", "1"],
        env={"GITHUB_REPOSITORY": "o/r", "GITHUB_TOKEN": "t", "REVIEW_IGNORE": "docs/*, *.csv"},
    )
    assert "docs/*" in cfg.ignore and "*.csv" in cfg.ignore


def test_missing_values_raise():
    with pytest.raises(ConfigError, match="GITHUB_TOKEN"):
        load_config(["--repo", "o/r", "--pr", "1"], env={})
