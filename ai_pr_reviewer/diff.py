"""Helpers for unified-diff patches as returned by the GitHub files API."""

from __future__ import annotations

import fnmatch
import re

_HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def new_side_lines(patch: str) -> set[int]:
    """Line numbers in the new version of the file that appear in the diff (added or context lines)."""
    lines: set[int] = set()
    current = 0
    for raw in patch.splitlines():
        hunk = _HUNK.match(raw)
        if hunk:
            current = int(hunk.group(1))
            continue
        if raw.startswith("\\"):  # "\ No newline at end of file"
            continue
        if raw.startswith("-"):
            continue
        if current:
            lines.add(current)
            current += 1
    return lines


def added_lines(patch: str) -> set[int]:
    """Line numbers of lines the PR added."""
    lines: set[int] = set()
    current = 0
    for raw in patch.splitlines():
        hunk = _HUNK.match(raw)
        if hunk:
            current = int(hunk.group(1))
            continue
        if raw.startswith("\\") or raw.startswith("-"):
            continue
        if raw.startswith("+"):
            lines.add(current)
        if current:
            current += 1
    return lines


def is_ignored(filename: str, patterns: tuple[str, ...]) -> bool:
    base = filename.rsplit("/", 1)[-1]
    return any(fnmatch.fnmatch(filename, p) or fnmatch.fnmatch(base, p) for p in patterns)


def number_lines(text: str) -> str:
    """Prefix each line with its 1-based number so the model can cite lines exactly."""
    return "\n".join(f"{i}: {line}" for i, line in enumerate(text.splitlines(), start=1))
