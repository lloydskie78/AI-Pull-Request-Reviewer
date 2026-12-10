"""Step 1 of building the eval set: find small, real bug-fix commits in permissively licensed Python repos.

Run once, by hand:  python evals/mine_cases.py
Output:             evals/candidates.json  (screened by a human before anything is used; see build_cases.py)

Why bug-fix commits: the fix tells us exactly where the bug was, written by the maintainers rather than by a model.
  - the REVERSE of a fix is a "buggy PR": it re-introduces the bug, and the bug's location is known;
  - the fix itself is a "clean PR": nothing in it should be flagged.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPOS = [
    "pallets/flask", "pallets/click", "pallets/jinja", "pallets/werkzeug", "pallets/itsdangerous",
    "psf/requests", "urllib3/urllib3", "encode/httpx", "encode/starlette", "encode/django-rest-framework",
    "Textualize/rich", "tiangolo/fastapi", "pydantic/pydantic", "python-attrs/attrs", "hynek/structlog",
    "Delgan/loguru", "joke2k/faker", "more-itertools/more-itertools", "pytest-dev/pluggy",
    "aio-libs/aiohttp", "aio-libs/yarl", "benoitc/gunicorn", "psf/black", "pypa/pip", "jazzband/pip-tools",
    "yaml/pyyaml", "celery/celery", "mahmoud/boltons", "tornadoweb/tornado", "bottlepy/bottle",
    "coleifer/peewee", "tkem/cachetools", "astanin/python-tabulate", "httpie/cli", "cookiecutter/cookiecutter",
    "arrow-py/arrow", "marshmallow-code/marshmallow", "sanic-org/sanic", "django/django",
]
PERMISSIVE = {"MIT", "BSD-2-Clause", "BSD-3-Clause", "Apache-2.0", "ISC", "PSF-2.0", "Unlicense", "0BSD"}

FIX = re.compile(
    r"\b(fix(es|ed)?|bug|crash(es)?|incorrect(ly)?|wrong(ly)?|regression|prevent|avoid|leak|overflow|"
    r"security|CVE-\d+|vulnerab\w*|traversal|injection|escape[sd]?|sanitiz\w*|handle[sd]?)\b",
    re.I,
)
NOISE = re.compile(
    r"\b(typos?|docs?|documentation|readme|changelog|lint\w*|flake8|mypy|type hints?|annotations?|ci|"
    r"github actions?|pre-commit|bump|release|versions?|deps?|dependenc\w+|format\w*|black|isort|tests?|"
    r"refactor\w*|clean\s?-?up|comments?|spelling|merge|revert|deprecat\w*|python 2|py2|windows ci)\b",
    re.I,
)
SECURITY = re.compile(
    r"(CVE-|security|vulnerab|injection|traversal|XSS|SSRF|escap|sanitiz|redirect|unsafe|exploit|denial|"
    r"\bDoS\b|authenticat|password|secret|token|csrf|cookie)",
    re.I,
)
NON_SOURCE = re.compile(
    r"(^|/)(tests?|testing|docs?|examples?|scripts?|benchmarks?|\.github|tools)(/|$)|(^|/)(setup|conftest|noxfile|"
    r"tasks|_version|version)\.py$|test_[^/]*\.py$|_test\.py$",
    re.I,
)
SIDE_FILE = re.compile(r"(\.(md|rst|txt|cfg|toml|ini|yml|yaml)$)|(^|/)(CHANGES?|HISTORY|NEWS|AUTHORS)", re.I)

PAGES = 4  # 400 most recent commits per repo
MAX_PER_REPO = 20
MAX_CHANGED_LINES = 14


def gh(path: str) -> dict | list | None:
    for _ in range(2):
        proc = subprocess.run(["gh", "api", path], capture_output=True, text=True, encoding="utf-8")
        if proc.returncode == 0:
            return json.loads(proc.stdout)
    return None


def candidate_from_commit(repo: str, license_id: str, sha: str) -> dict | None:
    detail = gh(f"repos/{repo}/commits/{sha}")
    if not detail or len(detail.get("parents", [])) != 1:  # skip merges
        return None
    files = detail.get("files") or []
    source = [f for f in files if f["filename"].endswith(".py") and not NON_SOURCE.search(f["filename"])]
    others = [f for f in files if f not in source]
    if len(source) != 1 or source[0]["status"] != "modified" or not source[0].get("patch"):
        return None
    if any(not (NON_SOURCE.search(o["filename"]) or SIDE_FILE.search(o["filename"])) for o in others):
        return None  # the fix touched other source files too: not a one-file bug
    f = source[0]
    changed = f["additions"] + f["deletions"]
    if not 1 <= changed <= MAX_CHANGED_LINES:
        return None
    message = detail["commit"]["message"].strip()
    title = message.splitlines()[0]
    return {
        "id": f"{repo.split('/')[1]}-{sha[:7]}",
        "repo": repo,
        "license": license_id,
        "sha": sha,
        "parent": detail["parents"][0]["sha"],
        "url": detail["html_url"],
        "title": title,
        "security": bool(SECURITY.search(message)),
        "path": f["filename"],
        "additions": f["additions"],
        "deletions": f["deletions"],
        "patch": f["patch"],
    }


def mine_repo(repo: str) -> list[dict]:
    info = gh(f"repos/{repo}")
    license_id = ((info or {}).get("license") or {}).get("spdx_id")
    if license_id not in PERMISSIVE:
        print(f"skip {repo}: license {license_id}", file=sys.stderr)
        return []
    shas: list[str] = []
    for page in range(1, PAGES + 1):
        commits = gh(f"repos/{repo}/commits?per_page=100&page={page}") or []
        for c in commits:
            title = c["commit"]["message"].strip().splitlines()[0]
            if FIX.search(title) and not NOISE.search(title):
                shas.append(c["sha"])
        if len(commits) < 100:
            break
    found: list[dict] = []
    for sha in shas:
        cand = candidate_from_commit(repo, license_id, sha)
        if cand:
            found.append(cand)
        if len(found) >= MAX_PER_REPO:
            break
    print(f"{repo}: {len(shas)} fix-like commits -> {len(found)} candidates", file=sys.stderr)
    return found


def main() -> None:
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(mine_repo, REPOS))
    candidates = [c for repo_found in results for c in repo_found]
    out = Path(__file__).parent / "candidates.json"
    out.write_text(json.dumps(candidates, indent=1), encoding="utf-8")
    print(f"wrote {len(candidates)} candidates ({sum(c['security'] for c in candidates)} security-flagged) to {out}")


if __name__ == "__main__":
    main()
