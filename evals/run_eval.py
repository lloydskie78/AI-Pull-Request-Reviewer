"""Run the reviewer over evals/cases.jsonl and write results in the layout the report builders read.

    python -m evals.run_eval --pairs 2                  # pilot: 2 buggy/clean pairs
    python -m evals.run_eval                            # full baseline: every case x --reps
    python -m evals.run_eval --variant v1 --model ...   # later variants write to their own directory

    python -m evals.run_eval --reviewer oracle|null|spam --flow .claude/hillclimb/reviewer_selftest
        # no API calls: checks that the harness and grader behave on known-good and known-bad "models"

The model call is ClaudeReviewer.review_full on the prompt from ai_pr_reviewer.pipeline.build_file_prompt, and what is
graded is filtered by the same filter_findings the posted comment uses, so the eval measures the app, not a copy of it.

Properties, per the eval guide: rows are appended as each case finishes; resume is idempotent at (case, rep); a hard
per-case wall-clock ceiling; jittered backoff on 429/5xx with the attempt count recorded; failed attempts go to
errors.jsonl with a failure class, never into results.jsonl; the served model must match the requested one; and runs
that spend money refuse to start until a human has approved the harness files (--approve-harness).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import anthropic
import requests

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ai_pr_reviewer.config import Config  # noqa: E402
from ai_pr_reviewer.diff import new_side_lines  # noqa: E402
from ai_pr_reviewer.http_reviewers import RETRY_STATUS, ProviderHTTPError  # noqa: E402
from ai_pr_reviewer.pipeline import build_file_prompt  # noqa: E402
from ai_pr_reviewer.prompts import SYSTEM_PROMPT  # noqa: E402
from ai_pr_reviewer.providers import ProviderError, get_provider, load_dotenv, make_reviewer  # noqa: E402
from ai_pr_reviewer.reviewer import (  # noqa: E402
    ReviewRefused,
    ReviewResult,
    ReviewSkipped,
    ReviewTruncated,
)
from ai_pr_reviewer.schema import Finding  # noqa: E402
from evals.grade import GRADER_VERSION, grade_case  # noqa: E402

MAX_ATTEMPTS = 5
AUTH_ERRORS = (anthropic.AuthenticationError, anthropic.PermissionDeniedError)
EVAL_CONFIG = Config(repo="eval/eval", pr_number=0, github_token="unused")  # the app's default settings


# ---------------------------------------------------------------- fake "models" for harness self-tests


class FakeReviewer:
    """Known-good and known-bad stand-ins. They never touch the network."""

    def __init__(self, kind: str, case: dict):
        self.kind, self.case = kind, case

    def _finding(self, line: int) -> Finding:
        return Finding(
            line=line, severity="high", category="bug", title=f"{self.kind} finding",
            explanation="self-test", suggested_fix="n/a", confidence="high",
        )

    def review_full(self, prompt: str) -> ReviewResult:
        regions = (self.case.get("expected") or {}).get("regions") or []
        if self.kind == "oracle":  # points at the bug on buggy cases, silent on clean ones
            findings = [self._finding(regions[0][0])] if self.case["label"] == "buggy" else []
        elif self.kind == "spam":  # flags every line of the diff, high confidence
            findings = [self._finding(n) for n in sorted(new_side_lines(self.case["patch"]))]
        else:  # null: says nothing
            findings = []
        return ReviewResult(
            findings=findings, model=f"selftest-{self.kind}",
            usage={"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0},
            stop_reason="end_turn", latency_s=0.0, raw=json.dumps({"findings": [f.model_dump() for f in findings]}),
        )


# ---------------------------------------------------------------- harness-integrity gate


def harness_sha(state: dict) -> str:
    files = [Path(__file__).resolve(), ROOT / "requirements.txt"] + [ROOT / p for p in state.get("harness_paths", [])]
    digest = hashlib.sha256()
    for path in sorted({p.resolve() for p in files if p.exists()}):
        digest.update(str(path.relative_to(ROOT)).encode())
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def check_harness(flow: Path, state: dict, approve: bool) -> None:
    sha = harness_sha(state)
    if state.get("harness_sha") == sha:
        return
    if approve:
        state["harness_sha"] = sha
        (flow / "_state.json").write_text(json.dumps(state, indent=2), encoding="utf-8")
        print(f"Recorded harness sha {sha[:12]}.", file=sys.stderr)
        return
    if state.get("harness_sha") is None:
        print("This harness has not been approved yet.", file=sys.stderr)
    else:
        print(f"The harness changed since it was approved (approved {state['harness_sha'][:12]}, now {sha[:12]}).", file=sys.stderr)
    print("Review the runner, grader and cases, then run once with --approve-harness. That flag is yours to pass.", file=sys.stderr)
    sys.exit(2)


# ---------------------------------------------------------------- one (case, rep)


class Ceiling(Exception):
    pass


def call_with_ceiling(fn, seconds: float):
    """Run fn in a daemon thread and give up after `seconds` of wall-clock, however alive the connection looks.

    The abandoned call may keep running in the background; the ceiling frees the slot, it cannot abort the request.
    """
    if not seconds:
        return fn()
    box: dict = {}

    def target():
        try:
            box["value"] = fn()
        except BaseException as exc:  # noqa: BLE001 - re-raised in the caller
            box["error"] = exc

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    thread.join(seconds)
    if thread.is_alive():
        raise Ceiling(f"no result after {seconds:.0f}s")
    if "error" in box:
        raise box["error"]
    return box["value"]


def is_auth_error(exc: Exception) -> bool:
    if isinstance(exc, ProviderHTTPError):
        return exc.status_code in (401, 403)
    return isinstance(exc, AUTH_ERRORS)


def retryable(exc: Exception) -> bool:
    if isinstance(exc, ProviderHTTPError):
        return exc.status_code in RETRY_STATUS
    if isinstance(exc, (requests.ConnectionError, requests.Timeout)):
        return True
    if isinstance(exc, (anthropic.RateLimitError, anthropic.InternalServerError, anthropic.APIConnectionError)):
        return True
    return isinstance(exc, anthropic.APIStatusError) and exc.status_code in (429, 500, 502, 503, 529)


class Run:
    def __init__(self, args, flow: Path, variant_dir: Path, reviewer):
        self.args, self.flow, self.dir, self.reviewer = args, flow, variant_dir, reviewer
        self.lock = threading.Lock()
        self.abort = threading.Event()
        self.done = self.failed = 0

    def append(self, name: str, row: dict) -> None:
        with self.lock, open(self.dir / name, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")

    def error(self, case, rep, cls, message, attempts, result: ReviewResult | None = None) -> None:
        self.append("errors.jsonl", {
            "prompt_id": case["id"], "rep": rep, "class": cls, "message": message, "attempts": attempts,
            "model": result.model if result else None, "usage": result.usage if result else None,
            "at": datetime.now(timezone.utc).isoformat(),
        })
        with self.lock:
            self.failed += 1
        print(f"  ! {case['id']} rep{rep}: {cls}: {message}", file=sys.stderr)

    def one(self, case: dict, rep: int) -> None:
        if self.abort.is_set():
            return
        prompt = build_file_prompt(
            pr_title=case["title"], pr_body="", path=case["path"], status="modified",
            patch=case["patch"], content=case["content"], max_file_chars=EVAL_CONFIG.max_file_chars,
        )
        reviewer = FakeReviewer(self.args.reviewer, case) if self.args.reviewer != "llm" else self.reviewer

        attempts, result, outcome = 0, None, "ok"
        while True:
            attempts += 1
            try:
                result = call_with_ceiling(lambda: reviewer.review_full(prompt), self.args.timeout_s)
                break
            except ReviewRefused as exc:
                result, outcome = exc.result, "refused"
                break
            except ReviewTruncated as exc:
                result, outcome = exc.result, "truncated"
                break
            except ReviewSkipped as exc:
                return self.error(case, rep, "unparseable_output", str(exc), attempts, exc.result)
            except Ceiling as exc:
                return self.error(case, rep, "timeout", str(exc), attempts)
            except Exception as exc:  # noqa: BLE001
                if is_auth_error(exc):
                    self.abort.set()
                    key_env = get_provider(getattr(self.args, "provider", None)).key_env
                    return self.error(case, rep, "auth_error", f"{exc}. Check {key_env} (or run `ant auth login` for Anthropic).", attempts)
                if retryable(exc) and attempts < MAX_ATTEMPTS:
                    time.sleep(random.uniform(0, min(60, 2 ** attempts)))  # full jitter
                    continue
                return self.error(case, rep, "harness_error", f"{type(exc).__name__}: {exc}", attempts)

        if result is None:
            return self.error(case, rep, "harness_error", "call finished with no result", attempts)
        # Anthropic can substitute a fallback model, so the served model is checked there. Other providers return
        # decorated ids (dated snapshots, "models/..." prefixes, routed models), so theirs is only recorded per row.
        strict = self.args.reviewer != "llm" or get_provider(getattr(self.args, "provider", None)).kind == "anthropic"
        if strict and not result.model.startswith(self.args.model if self.args.reviewer == "llm" else "selftest"):
            return self.error(case, rep, "served_model_mismatch", f"asked for {self.args.model}, served by {result.model}", attempts, result)

        if outcome == "truncated":
            grade, meta, status = {}, {"n_findings": 0, "n_matching": 0, "visible": []}, "truncated"
        else:
            grade, meta = grade_case(case, result.findings, refused=(outcome == "refused"), cfg=EVAL_CONFIG)
            status = "ok"
        meta |= {"label": case["label"], "pair_id": case["pair_id"], "expected": case.get("expected"),
                 "attempts": attempts, "outcome": outcome, "grader_version": GRADER_VERSION, "source": case["url"]}

        reason = {
            "ok": f"{meta['n_findings']} visible finding(s); expected {case.get('expected') or 'no findings'}",
            "refused": "the model refused; counted as incorrect, tracked separately",
            "truncated": "response cut off at max_tokens; not scored",
        }[outcome]
        row = {
            "prompt_id": case["id"], "rep": rep, "tags": case["tags"],
            "prompt": f"{case['path']}\n\n{case['patch']}",
            "grade": grade, "explanation": {"correct": reason} if grade else {},
            "model": result.model, "latency_s": round(result.latency_s, 2), "usage": result.usage,
            "stop_reason": result.stop_reason, "status": status, "meta": meta,
        }
        trace = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
            {"role": "assistant", "content": result.raw or f"({outcome})"},
        ]
        (self.dir / "traces").mkdir(exist_ok=True)
        (self.dir / "traces" / f"{case['id'].replace(':', '_')}_rep{rep}.json").write_text(
            json.dumps(trace, indent=2, ensure_ascii=False), encoding="utf-8")
        self.append("results.jsonl", row)  # last, so a row exists only when its trace does
        with self.lock:
            self.done += 1


# ---------------------------------------------------------------- main


def select_cases(cases: list[dict], args) -> list[dict]:
    if args.ids:
        wanted = set(args.ids.split(","))
        return [c for c in cases if c["id"] in wanted or c["pair_id"] in wanted]
    if args.pairs:
        pairs = sorted({c["pair_id"] for c in cases}, key=lambda p: hashlib.sha1(p.encode()).hexdigest())
        keep = set(pairs[: args.pairs])
        return [c for c in cases if c["pair_id"] in keep]
    return cases


def main() -> int:
    ap = argparse.ArgumentParser(prog="evals.run_eval")
    ap.add_argument("--flow", default=".claude/hillclimb/reviewer")
    ap.add_argument("--variant", default="baseline", help="baseline, v1, v2, ... (other names are ignored by the report)")
    ap.add_argument("--cases", default="evals/cases.jsonl")
    ap.add_argument("--provider", default=None, help="anthropic (default), openai/codex, gemini, openrouter, groq, ... see --list-providers")
    ap.add_argument("--model", default=None, help="model id (default for anthropic: claude-opus-5-5; other providers need one)")
    ap.add_argument("--base-url", default=None, help="API address, for custom or self-hosted servers")
    ap.add_argument("--list-providers", action="store_true")
    ap.add_argument("--effort", default="high", choices=["low", "medium", "high", "xhigh", "max"])
    ap.add_argument("--reps", type=int, default=2)
    ap.add_argument("--concurrency", type=int, default=4)
    ap.add_argument("--timeout-s", type=float, default=300, help="wall-clock ceiling per attempt; 0 = none")
    ap.add_argument("--pairs", type=int, help="only the first N buggy/clean pairs (a fixed, hash-ordered pilot subset)")
    ap.add_argument("--ids", help="comma-separated case or pair ids")
    ap.add_argument("--reviewer", default="llm", choices=["llm", "claude", "oracle", "null", "spam"],
                    help="llm = a real model (see --provider); oracle/null/spam are offline self-tests of the harness")
    ap.add_argument("--approve-harness", action="store_true", help="record the current harness files as reviewed (a human's call)")
    args = ap.parse_args()
    if args.reviewer == "claude":  # the old spelling
        args.reviewer = "llm"

    load_dotenv()  # a local .env fills in keys that are not already set
    if args.list_providers:
        from ai_pr_reviewer.providers import describe

        print(describe(dict(os.environ)))
        return 0
    if args.reviewer == "llm":
        try:  # fail before any spend: unknown provider, no model, or no key
            provider = get_provider(args.provider)
            args.provider = provider.name
            args.model = args.model or provider.default_model
            if not args.model:
                raise ProviderError(f"provider {provider.name!r} has no default model: pass --model.")
            reviewer = make_reviewer(provider.name, args.model, args.effort, base_url=args.base_url, max_retries=0, timeout=args.timeout_s or 300.0)
        except ProviderError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    else:
        reviewer = None

    flow = (ROOT / args.flow).resolve()
    variant_dir = flow / args.variant
    variant_dir.mkdir(parents=True, exist_ok=True)
    state_path = flow / "_state.json"
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else {}

    if args.reviewer == "llm":
        check_harness(flow, state, args.approve_harness)

    cases = select_cases([json.loads(line) for line in (ROOT / args.cases).read_text(encoding="utf-8").splitlines() if line.strip()], args)
    done_path = variant_dir / "results.jsonl"
    done = {(r["prompt_id"], r["rep"]) for r in map(json.loads, done_path.read_text(encoding="utf-8").splitlines())} if done_path.exists() else set()
    todo = [(c, r) for r in range(args.reps) for c in cases if (c["id"], r) not in done]

    (variant_dir / "summary.json").write_text(json.dumps({
        "description": "Unmodified reviewer" if args.variant == "baseline" else f"Variant {args.variant}",
        "target": "code",
    }), encoding="utf-8")
    print(f"{len(cases)} cases x {args.reps} reps; {len(todo)} to run ({len(done)} already done). Variant {args.variant}, "
          f"reviewer {args.reviewer}, {f'{args.provider}/{args.model}' if args.reviewer == 'llm' else 'no model (self-test)'}.", file=sys.stderr)

    run = Run(args, flow, variant_dir, reviewer)  # reviewer was built above with max_retries=0: retries are counted here

    started = time.monotonic()
    with ThreadPoolExecutor(max_workers=args.concurrency) as pool:
        futures = [pool.submit(run.one, c, r) for c, r in todo]
        for i, fut in enumerate(futures, 1):
            fut.result()
            if i % 5 == 0 or i == len(futures):
                print(f"  {i}/{len(futures)} finished ({run.done} scored, {run.failed} failed), {time.monotonic() - started:.0f}s", file=sys.stderr)

    print(f"Done: {run.done} scored, {run.failed} failed (see errors.jsonl). Results in {variant_dir}", file=sys.stderr)
    return 1 if run.abort.is_set() else 0


if __name__ == "__main__":
    sys.exit(main())
