"""Turn findings into the markdown comment posted on the pull request."""

from __future__ import annotations

from .github_client import COMMENT_MARKER
from .schema import SEVERITY_ORDER, Finding, LocatedFinding

SEVERITY_ICON = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵"}
CATEGORY_LABEL = {"bug": "Bug", "security": "Security", "quality": "Quality"}


def render_inline(f: Finding) -> str:
    """One finding as a comment on its diff line. No ```suggestion block: model output stays something a person retypes."""
    return (
        f"**{SEVERITY_ICON[f.severity]} {f.title}** ({CATEGORY_LABEL[f.category]} · {f.severity} · confidence {f.confidence})\n\n"
        f"{f.explanation.strip()}\n\n**Suggested fix:** {f.suggested_fix.strip()}"
    )


def render_comment(
    findings: list[LocatedFinding],
    *,
    reviewed: list[str],
    skipped: list[tuple[str, str]],
    head_sha: str,
    model: str,
) -> str:
    lines = [COMMENT_MARKER, "## 🤖 AI review", ""]

    if findings:
        counts = {}
        for item in findings:
            counts[item.finding.severity] = counts.get(item.finding.severity, 0) + 1
        summary = ", ".join(
            f"{counts[s]} {s}" for s in sorted(counts, key=lambda s: SEVERITY_ORDER[s])
        )
        lines += [f"Found **{len(findings)}** issue(s): {summary}.", ""]
    else:
        lines += ["No issues found in the files I reviewed. ✅", ""]

    ordered = sorted(
        findings,
        key=lambda f: (SEVERITY_ORDER[f.finding.severity], f.path, f.finding.line),
    )
    for item in ordered:
        f = item.finding
        lines += [
            f"### {SEVERITY_ICON[f.severity]} {f.title}",
            f"`{item.path}:{f.line}` · {CATEGORY_LABEL[f.category]} · {f.severity} · confidence {f.confidence}",
            "",
            f.explanation.strip(),
            "",
            f"**Suggested fix:** {f.suggested_fix.strip()}",
            "",
        ]

    if skipped:
        lines += ["<details><summary>Files not reviewed</summary>", ""]
        lines += [f"- `{path}`: {reason}" for path, reason in skipped]
        lines += ["", "</details>", ""]

    lines += [
        "---",
        f"<sub>Reviewed {len(reviewed)} file(s) at `{head_sha[:7]}` with `{model}`. "
        "AI reviews can be wrong; treat them as a second pair of eyes, not a verdict.</sub>",
    ]
    return "\n".join(lines)
