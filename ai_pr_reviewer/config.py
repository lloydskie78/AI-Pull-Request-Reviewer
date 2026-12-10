"""Settings, read from command-line flags first and environment variables second."""

from __future__ import annotations

import argparse
import json
import os
from dataclasses import dataclass

# Files that are generated, vendored or binary: reviewing them wastes tokens.
DEFAULT_IGNORE: tuple[str, ...] = (
    "*.lock",
    "package-lock.json",
    "pnpm-lock.yaml",
    "yarn.lock",
    "poetry.lock",
    "Cargo.lock",
    "go.sum",
    "*.min.js",
    "*.min.css",
    "*.map",
    "*.snap",
    "*.svg",
    "*.png",
    "*.jpg",
    "*.jpeg",
    "*.gif",
    "*.ico",
    "*.pdf",
    "dist/*",
    "build/*",
    "vendor/*",
    "node_modules/*",
)

CONFIDENCE_LEVELS = ("low", "medium", "high")


@dataclass(frozen=True)
class Config:
    repo: str
    pr_number: int
    github_token: str
    model: str = "claude-opus-5-5"
    effort: str = "high"
    max_files: int = 25
    max_patch_chars: int = 60_000
    max_file_chars: int = 100_000
    max_findings: int = 30
    min_confidence: str = "medium"
    concurrency: int = 4
    ignore: tuple[str, ...] = DEFAULT_IGNORE
    dry_run: bool = False


class ConfigError(ValueError):
    pass


def _pr_number_from_event(event_path: str | None) -> int | None:
    """GitHub Actions writes the triggering event to GITHUB_EVENT_PATH."""
    if not event_path or not os.path.exists(event_path):
        return None
    with open(event_path, encoding="utf-8") as fh:
        event = json.load(fh)
    pr = event.get("pull_request") or {}
    number = pr.get("number") or event.get("number")
    return int(number) if number else None


def load_config(argv: list[str] | None = None, env: dict[str, str] | None = None) -> Config:
    env = dict(os.environ) if env is None else env

    parser = argparse.ArgumentParser(
        prog="ai_pr_reviewer",
        description="Review a GitHub pull request with Claude.",
    )
    parser.add_argument("--repo", help="owner/name (default: $GITHUB_REPOSITORY)")
    parser.add_argument("--pr", type=int, help="pull request number (default: from the Actions event)")
    parser.add_argument("--model", help="Claude model (default: claude-opus-5-5)")
    parser.add_argument("--effort", choices=["low", "medium", "high", "xhigh", "max"])
    parser.add_argument("--min-confidence", choices=CONFIDENCE_LEVELS)
    parser.add_argument("--max-files", type=int)
    parser.add_argument("--dry-run", action="store_true", help="print the review instead of posting it")
    args = parser.parse_args(argv)

    repo = args.repo or env.get("GITHUB_REPOSITORY")
    pr_number = args.pr or env.get("PR_NUMBER") or _pr_number_from_event(env.get("GITHUB_EVENT_PATH"))
    token = env.get("GITHUB_TOKEN")

    missing = [
        name
        for name, value in (("repo", repo), ("pull request number", pr_number), ("GITHUB_TOKEN", token))
        if not value
    ]
    if missing:
        raise ConfigError(f"Missing: {', '.join(missing)}")

    extra_ignore = tuple(p.strip() for p in env.get("REVIEW_IGNORE", "").split(",") if p.strip())
    min_confidence = args.min_confidence or env.get("REVIEW_MIN_CONFIDENCE", "medium")
    if min_confidence not in CONFIDENCE_LEVELS:
        raise ConfigError(f"REVIEW_MIN_CONFIDENCE must be one of {CONFIDENCE_LEVELS}")

    return Config(
        repo=repo,
        pr_number=int(pr_number),
        github_token=token,
        model=args.model or env.get("REVIEW_MODEL", "claude-opus-5-5"),
        effort=args.effort or env.get("REVIEW_EFFORT", "high"),
        max_files=args.max_files or int(env.get("REVIEW_MAX_FILES", 25)),
        max_findings=int(env.get("REVIEW_MAX_FINDINGS", 30)),
        min_confidence=min_confidence,
        ignore=DEFAULT_IGNORE + extra_ignore,
        dry_run=args.dry_run,
    )
