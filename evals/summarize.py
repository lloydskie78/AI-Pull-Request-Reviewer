"""Headline numbers for one variant, computed from its results.jsonl (never from a stored aggregate).

    python -m evals.summarize [--flow .claude/hillclimb/reviewer] [--variant baseline]

Recall, specificity and the clean-case false-alarm rate are averaged per case over its scored reps, then over cases,
so reps of one case never count as independent evidence. Intervals are normal-approximation, 95%, across cases.
"""

from __future__ import annotations

import argparse
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# $ per million tokens (input, output) from the Current Models table; cache writes 1.25x input, cache reads 0.1x input.
PRICES = {
    "claude-opus-5-5": (4.0, 20.0),
    "claude-opus-5": (5.0, 25.0),
    "claude-sonnet-5-5": (2.0, 10.0),
    "claude-sonnet-5": (2.0, 10.0),
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-fable-5-2": (8.0, 40.0),
}


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()] if path.exists() else []


def interval(per_case: list[float]) -> tuple[float, float]:
    """Mean and 95% half-width across cases."""
    if not per_case:
        return float("nan"), float("nan")
    mean = statistics.fmean(per_case)
    if len(per_case) < 2:
        return mean, float("nan")
    return mean, 1.96 * statistics.stdev(per_case) / math.sqrt(len(per_case))


def per_case_means(rows: list[dict], metric: str) -> list[float]:
    by_case: dict[str, list[float]] = defaultdict(list)
    for r in rows:
        if r["status"] == "ok" and metric in r["grade"]:
            by_case[r["prompt_id"]].append(r["grade"][metric])
    return [statistics.fmean(v) for v in by_case.values()]


def fmt(mean: float, half: float) -> str:
    if math.isnan(mean):
        return "n/a"
    return f"{mean:.0%}" + ("" if math.isnan(half) else f" ±{half:.0%}")


def price_for(model: str) -> tuple[float, float] | None:
    """Exact match first, then the longest known id the model name starts with (dated snapshots like gpt-x-2026-01-01).

    Models not in PRICES can be added in evals/prices.json as {"model-id": [input_$_per_million, output_$_per_million]}.
    """
    table = dict(PRICES)
    extra = ROOT / "evals" / "prices.json"
    if extra.exists():
        table |= {k: tuple(v) for k, v in json.loads(extra.read_text(encoding="utf-8")).items() if not k.startswith("_")}
    if model in table:
        return table[model]
    best = max((k for k in table if model.startswith(k)), key=len, default=None)
    return table[best] if best else None


def cost_usd(row: dict) -> float | None:
    price = price_for(row.get("model", ""))
    u = row.get("usage") or {}
    if not price or not u:
        return None
    p_in, p_out = price
    return (u.get("input_tokens", 0) * p_in + u.get("output_tokens", 0) * p_out
            + u.get("cache_creation_input_tokens", 0) * 1.25 * p_in + u.get("cache_read_input_tokens", 0) * 0.1 * p_in) / 1e6


def summarize(flow: Path, variant: str) -> str:
    rows = load(flow / variant / "results.jsonl")
    errors = load(flow / variant / "errors.jsonl")
    if not rows:
        return f"No results in {flow / variant}."

    scored = [r for r in rows if r["status"] == "ok"]
    truncated = [r for r in rows if r["status"] == "truncated"]
    refused = [r for r in scored if r["grade"].get("refused")]
    answered = [r for r in scored if not r["grade"].get("refused")]
    cases = {r["prompt_id"] for r in rows}
    reps = max(r["rep"] for r in rows) + 1

    recall = interval(per_case_means(answered, "hit"))
    false_alarm = interval(per_case_means(answered, "false_alarm"))
    accuracy = interval(per_case_means(scored, "correct"))
    n_find = sum(r["meta"]["n_findings"] for r in answered)
    n_match = sum(r["meta"]["n_matching"] for r in answered)
    extra = [r["grade"]["extra"] for r in answered]

    lines = [
        f"## {variant}: {len(cases)} cases x {reps} reps ({len(rows)} rows)",
        "",
        f"| Metric | Value |",
        f"|---|---|",
        f"| Recall: bug found on buggy cases | {fmt(*recall)} |",
        f"| Specificity: no finding on clean cases | {fmt(1 - false_alarm[0], false_alarm[1])} |",
        f"| Precision: findings that hit the bug | {n_match}/{n_find} = {n_match / n_find:.0%} |" if n_find else "| Precision | n/a (no findings) |",
        f"| Correct overall (balanced: equal buggy and clean) | {fmt(*accuracy)} |",
        f"| Extra findings per case | {statistics.fmean(extra):.2f} |" if extra else "| Extra findings per case | n/a |",
        f"| Refused | {len(refused)} rows |",
        f"| Truncated (not scored) | {len(truncated)} rows |",
        f"| Failed attempts (errors.jsonl, not scored) | {len(errors)} |",
    ]

    by_cat: dict[str, list[dict]] = defaultdict(list)
    for r in answered:
        if r["meta"]["label"] == "buggy":
            by_cat[r["tags"][0].split("/")[0]].append(r)
    for cat, cat_rows in sorted(by_cat.items()):
        lines.append(f"| Recall, {cat}-category cases | {fmt(*interval(per_case_means(cat_rows, 'hit')))} (n={len({r['prompt_id'] for r in cat_rows})} cases) |")

    n_cases = len(cases)
    noise = 1 / math.sqrt(max(1, n_cases * reps))
    lines += ["", f"Noise floor for a pass-rate at {n_cases} cases x {reps} reps is about ±{noise:.0%}; recall rests on the buggy half only, so it is wider (shown above).", ""]

    costs = [cost_usd(r) for r in rows]
    latencies = [r["latency_s"] for r in rows]
    if all(c is not None for c in costs):
        total = sum(costs) + sum(c for c in (cost_usd(e) for e in errors) if c)
        lines.append(f"Cost: ${total:.2f} total, ${statistics.fmean(costs):.3f}/case-rep (median ${statistics.median(costs):.3f}, max ${max(costs):.3f}); "
                     f"latency median {statistics.median(latencies):.1f}s, max {max(latencies):.1f}s. Models: {sorted({r['model'] for r in rows})}.")
    else:
        lines.append(f"Cost: not measured (no price for models {sorted({r['model'] for r in rows})}; add them to evals/prices.json). "
                     f"Latency median {statistics.median(latencies):.1f}s.")
    return "\n".join(lines)


def main() -> None:
    ap = argparse.ArgumentParser(prog="evals.summarize")
    ap.add_argument("--flow", default=".claude/hillclimb/reviewer")
    ap.add_argument("--variant", default="baseline")
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # the ± signs survive a Windows console
    print(summarize(ROOT / args.flow, args.variant))


if __name__ == "__main__":
    main()
