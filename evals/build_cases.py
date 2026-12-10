"""Step 2 of building the eval set: turn the human-screened candidates into eval cases.

    python -m evals.build_cases            # reads evals/candidates.json + evals/selected.txt
    -> evals/cases.jsonl                   # what the runner reads
    -> evals/cases.md                      # what a human reads to sign the inputs off

selected.txt: one candidate id per line; "#" starts a comment; an optional second word overrides the category
(`bug` or `security`).

Each selected bug-fix commit becomes a PAIR:
  buggy  PR = the fix run backwards (fixed file -> buggy file). The bug sits in the lines the fix changed.
  clean  PR = the fix itself (buggy file -> fixed file). Nothing in it should be flagged.
The model is never told which is which: both get the neutral title "Update <file>" and an empty description.
"""

from __future__ import annotations

import difflib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
MAX_FILE_CHARS = 100_000  # the same ceiling production uses before it falls back to the diff alone


def fetch_file(repo: str, path: str, ref: str) -> str | None:
    proc = subprocess.run(
        ["gh", "api", "-H", "Accept: application/vnd.github.raw+json", f"repos/{repo}/contents/{path}?ref={ref}"],
        capture_output=True,
    )
    if proc.returncode != 0:
        return None
    try:
        return proc.stdout.decode("utf-8")
    except UnicodeDecodeError:
        return None


def unified_patch(before: list[str], after: list[str]) -> str:
    """A GitHub-style patch: hunks only, no ---/+++ file headers."""
    lines = list(difflib.unified_diff(before, after, n=3, lineterm=""))
    return "\n".join(lines[2:])


def bug_regions(fixed: list[str], buggy: list[str]) -> list[list[int]]:
    """1-based line ranges in the BUGGY file that the fix changed. Where the fix only added code (so the buggy
    file has a gap), the region is the two lines around the gap."""
    regions = []
    for tag, _i1, _i2, j1, j2 in difflib.SequenceMatcher(None, fixed, buggy, autojunk=False).get_opcodes():
        if tag in ("replace", "insert"):
            regions.append([j1 + 1, j2])
        elif tag == "delete":
            regions.append([max(1, j1), min(len(buggy), j1 + 1)])
    return regions


def make_pair(cand: dict, category: str) -> list[dict] | None:
    fixed_text = fetch_file(cand["repo"], cand["path"], cand["sha"])
    buggy_text = fetch_file(cand["repo"], cand["path"], cand["parent"])
    if fixed_text is None or buggy_text is None:
        print(f"  {cand['id']}: file could not be fetched or decoded", file=sys.stderr)
        return None
    if max(len(fixed_text), len(buggy_text)) > MAX_FILE_CHARS:
        print(f"  {cand['id']}: file is {max(len(fixed_text), len(buggy_text)):,} chars, over {MAX_FILE_CHARS:,}", file=sys.stderr)
        return None
    fixed, buggy = fixed_text.splitlines(), buggy_text.splitlines()
    regions = bug_regions(fixed, buggy)
    if not regions:
        print(f"  {cand['id']}: no changed region found between the two versions", file=sys.stderr)
        return None

    common = {
        "pair_id": cand["id"], "repo": cand["repo"], "license": cand["license"], "url": cand["url"],
        "sha": cand["sha"], "path": cand["path"], "category": category, "fix_title": cand["title"],
        "title": f"Update {cand['path'].rsplit('/', 1)[-1]}", "status": "modified",
    }
    return [
        {**common, "id": f"{cand['id']}:buggy", "label": "buggy", "patch": unified_patch(fixed, buggy),
         "content": buggy_text, "expected": {"regions": regions}, "tags": [f"{category}/buggy", "buggy", cand["repo"]]},
        {**common, "id": f"{cand['id']}:clean", "label": "clean", "patch": unified_patch(buggy, fixed),
         "content": fixed_text, "expected": None, "tags": [f"{category}/clean", "clean", cand["repo"]]},
    ]


def fence(text: str) -> str:
    """A code fence longer than any run of backticks inside the text, so the text cannot close it."""
    longest = run = 0
    for ch in text:
        run = run + 1 if ch == "`" else 0
        longest = max(longest, run)
    return "`" * max(3, longest + 1)


def render_markdown(cases: list[dict]) -> str:
    pairs: dict[str, list[dict]] = {}
    for c in cases:
        pairs.setdefault(c["pair_id"], []).append(c)

    out = [
        "# Eval inputs for sign-off", "",
        f"{len(cases)} cases = {len(pairs)} pairs. Each pair is one real bug-fix commit from a public repo.", "",
        "- **buggy**: the fix run backwards, so the reviewer is shown a change that (re)introduces the bug.",
        "- **clean**: the fix itself, so the reviewer is shown a correct change.",
        "- Both get the neutral title `Update <file>` and no description. The commit message is never shown to the model.",
        "- The model also receives the whole file after the change (in `cases.jsonl`); only the diffs are shown below.",
        "- A buggy case counts as *found* when a finding lands within 3 lines of the *expected lines*; a clean case is correct only if there are no findings.", "",
        "| pair | category | repo | license | expected lines (buggy file) | commit |", "|---|---|---|---|---|---|",
    ]
    for pid, group in pairs.items():
        b = next(c for c in group if c["label"] == "buggy")
        regions = ", ".join(f"{lo}-{hi}" if lo != hi else str(lo) for lo, hi in b["expected"]["regions"])
        out.append(f"| `{pid}` | {b['category']} | {b['repo']} | {b['license']} | {regions} | [{b['sha'][:7]}]({b['url']}) |")

    for pid, group in pairs.items():
        b = next(c for c in group if c["label"] == "buggy")
        cl = next(c for c in group if c["label"] == "clean")
        out += ["", f"## {pid}", "", f"`{b['path']}` · {b['category']} · {b['repo']} ({b['license']}) · [{b['sha'][:7]}]({b['url']})",
                f"Original commit title (not shown to the model): {b['fix_title']!r}", "", "**buggy case diff**", ""]
        for case in (b, cl):
            f = fence(case["patch"])
            out += [f"{f}diff", case["patch"], f, ""]
            if case is b:
                out += ["**clean case diff** (the original fix)", ""]
    return "\n".join(out) + "\n"


def main() -> int:
    candidates = {c["id"]: c for c in json.loads((HERE / "candidates.json").read_text(encoding="utf-8"))}
    cases: list[dict] = []
    for raw in (HERE / "selected.txt").read_text(encoding="utf-8").splitlines():
        parts = raw.split("#")[0].split()
        if not parts:
            continue
        cand = candidates.get(parts[0])
        if cand is None:
            print(f"unknown candidate {parts[0]}", file=sys.stderr)
            return 1
        category = parts[1] if len(parts) > 1 else ("security" if cand["security"] else "bug")
        pair = make_pair(cand, category)
        if pair is None:
            print(f"skipped {parts[0]}: file unreadable, too large, or no changed region", file=sys.stderr)
            continue
        cases += pair

    (HERE / "cases.jsonl").write_text("\n".join(json.dumps(c, ensure_ascii=False) for c in cases) + "\n", encoding="utf-8")
    (HERE / "cases.md").write_text(render_markdown(cases), encoding="utf-8")
    print(f"wrote {len(cases)} cases ({len(cases) // 2} pairs) to evals/cases.jsonl and evals/cases.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
