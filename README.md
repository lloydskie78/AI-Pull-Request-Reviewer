# AI Pull Request Reviewer

A GitHub Action that reviews each pull request with Claude and posts one comment listing likely bugs,
security problems and quality issues. Re-pushing to the PR edits that comment instead of adding new ones.

## How it works

1. Fetch the PR and its changed files from the GitHub API.
2. Skip lockfiles, minified/binary files, and anything too large (see `config.py`).
3. Send each remaining file to Claude (diff + full file with line numbers) and get back structured findings.
4. Drop findings below the confidence floor or pointing at lines outside the diff, sort by severity, cap the count.
5. Post (or update) a single summary comment.

## Set up

1. Copy `ai_pr_reviewer/`, `requirements.txt` and `.github/workflows/ai-review.yml` into the repo you want reviewed.
2. Add a repository secret named `ANTHROPIC_API_KEY`.
3. Open a PR. The workflow needs no other setup: `GITHUB_TOKEN` is provided by Actions.

## Settings (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `REVIEW_MODEL` | `claude-opus-5-5` | Claude model |
| `REVIEW_EFFORT` | `high` | `low` / `medium` / `high` / `xhigh` / `max` |
| `REVIEW_MIN_CONFIDENCE` | `medium` | `low` / `medium` / `high`; findings below this are dropped |
| `REVIEW_MAX_FILES` | `25` | Files reviewed per PR |
| `REVIEW_MAX_FINDINGS` | `30` | Findings shown per PR |
| `REVIEW_IGNORE` | | Extra comma-separated glob patterns to skip |

## Try it locally (no comment posted)

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
$env:ANTHROPIC_API_KEY = "..."; $env:GITHUB_TOKEN = "..."
.venv\Scripts\python -m ai_pr_reviewer --repo owner/name --pr 123 --dry-run
.venv\Scripts\python -m pytest
```

## Security notes

- PR text and code are untrusted input. The prompt tells the model to treat them as data, and the model's output
  is only ever rendered as a comment, never executed.
- The workflow runs only for same-repo PRs and never checks out or runs the PR's code. Don't switch it to
  `pull_request_target`.
- The token is limited to `contents: read` and `pull-requests: write`.

## Not yet built

Planned:

- Inline line comments
- Static scanners (Semgrep, gitleaks)
- A verification pass over findings
- An evaluation set
- A GitHub App
