"""Glue: fetch the PR, review each file, filter the findings, post a summary and inline comments."""

from __future__ import annotations

import sys
from concurrent.futures import ThreadPoolExecutor

import requests

from .config import Config
from .diff import is_ignored, new_side_lines, number_lines
from .github_client import ChangedFile, GitHub, PullRequest
from .prompts import build_user_prompt
from .providers import make_reviewer
from .render import render_comment, render_inline
from .reviewer import Reviewer, ReviewSkipped
from .schema import CONFIDENCE_ORDER, SEVERITY_ORDER, LocatedFinding


def select_files(files: list[ChangedFile], cfg: Config) -> tuple[list[ChangedFile], list[tuple[str, str]]]:
    """Split changed files into those to review and those skipped (with a reason)."""
    keep: list[ChangedFile] = []
    skipped: list[tuple[str, str]] = []
    for f in files:
        if f.status == "removed":
            continue
        if is_ignored(f.filename, cfg.ignore):
            continue
        if not f.patch:
            skipped.append((f.filename, "no text diff available (binary or too large)"))
            continue
        if len(f.patch) > cfg.max_patch_chars:
            skipped.append((f.filename, "diff too large"))
            continue
        keep.append(f)
    if len(keep) > cfg.max_files:
        skipped += [(f.filename, f"over the {cfg.max_files}-file limit") for f in keep[cfg.max_files :]]
        keep = keep[: cfg.max_files]
    return keep, skipped


def filter_findings(
    findings: list[LocatedFinding], valid_lines: dict[str, set[int]], cfg: Config
) -> list[LocatedFinding]:
    """Drop low-confidence findings and ones that point outside the diff, then cap the total."""
    floor = CONFIDENCE_ORDER[cfg.min_confidence]
    kept = [
        item
        for item in findings
        if CONFIDENCE_ORDER[item.finding.confidence] >= floor
        and item.finding.line in valid_lines.get(item.path, set())
    ]
    kept.sort(key=lambda i: (SEVERITY_ORDER[i.finding.severity], -CONFIDENCE_ORDER[i.finding.confidence]))
    return kept[: cfg.max_findings]


def build_file_prompt(
    *,
    pr_title: str,
    pr_body: str,
    path: str,
    status: str,
    patch: str,
    content: str | None,
    max_file_chars: int = 100_000,
) -> str:
    """The exact user prompt for one changed file. The eval uses this too, so it can't drift from production."""
    if content is not None and len(content) > max_file_chars:
        content = None  # fall back to the diff alone
    return build_user_prompt(
        pr_title=pr_title,
        pr_body=pr_body,
        path=path,
        status=status,
        patch=patch,
        numbered_content=number_lines(content) if content is not None else None,
    )


def review_file(reviewer: Reviewer, **file_args):
    """Review one changed file. Needs no GitHub access.

    Raises ReviewSkipped if the model declines or returns nothing usable.
    """
    return reviewer.review(build_file_prompt(**file_args))


def run(cfg: Config, github: GitHub | None = None, reviewer: Reviewer | None = None) -> str:
    github = github or GitHub(cfg.github_token, cfg.repo)
    reviewer = reviewer or make_reviewer(cfg.provider, cfg.model, cfg.effort, base_url=cfg.base_url)

    if cfg.commit_range:
        pr, files = github.get_compare(*cfg.commit_range)
    else:
        pr, files = github.get_pull(cfg.pr_number), github.list_files(cfg.pr_number)
    to_review, skipped = select_files(files, cfg)

    valid_lines = {f.filename: new_side_lines(f.patch) for f in to_review}

    def review_one(f: ChangedFile) -> tuple[str, list[LocatedFinding] | None, str | None]:
        content = github.get_file_content(f.filename, pr.head_sha)
        try:
            found = review_file(
                reviewer,
                pr_title=pr.title,
                pr_body=pr.body,
                path=f.filename,
                status=f.status,
                patch=f.patch,
                content=content,
                max_file_chars=cfg.max_file_chars,
            )
        except ReviewSkipped as exc:
            return f.filename, None, str(exc)
        return f.filename, [LocatedFinding(path=f.filename, finding=x) for x in found], None

    all_findings: list[LocatedFinding] = []
    reviewed: list[str] = []
    with ThreadPoolExecutor(max_workers=cfg.concurrency) as pool:
        for path, found, reason in pool.map(review_one, to_review):
            if found is None:
                skipped.append((path, reason or "skipped"))
            else:
                reviewed.append(path)
                all_findings.extend(found)

    shown = filter_findings(all_findings, valid_lines, cfg)
    comment = render_comment(
        shown,
        reviewed=reviewed,
        skipped=skipped,
        head_sha=pr.head_sha,
        model=cfg.model,
    )

    if cfg.dry_run:
        print(comment)
    elif cfg.commit_range:
        github.add_commit_comment(pr.head_sha, comment)
        print(f"Posted review on {cfg.repo}@{pr.head_sha[:7]}", file=sys.stderr)
    else:
        github.upsert_comment(cfg.pr_number, comment)
        try:
            inline = [(f.path, f.finding.line, render_inline(f.finding)) for f in shown]
            github.post_inline_comments(cfg.pr_number, pr.head_sha, inline)
        except requests.HTTPError as exc:  # e.g. the branch moved mid-run; the summary above already has everything
            print(f"warning: inline comments not posted: {exc}", file=sys.stderr)
        print(f"Posted review on {cfg.repo}#{cfg.pr_number}", file=sys.stderr)
    return comment
