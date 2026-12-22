# AI Pull Request Reviewer

A GitHub Action that reviews each pull request with an LLM and posts a summary comment listing likely bugs,
security problems and quality issues, plus an inline comment on each affected line. Re-pushing to the PR edits the
summary, and adds inline comments only on lines that don't have one yet.

It also reviews direct pushes to `master` or `main`, posting the summary as a comment on the last commit (no inline
comments there). That review arrives after the code is in: it warns, it can't block. Every push is a paid model call.
It uses Claude by default and also works with OpenAI (including Codex), Gemini, OpenRouter, Groq, Mistral,
DeepSeek, xAI, Together, local Ollama, or any OpenAI-compatible server. See "Choose a model".

## How it works

1. Fetch the PR and its changed files from the GitHub API.
2. Skip lockfiles, minified/binary files, and anything too large (see `config.py`).
3. Send each remaining file to the model (diff + full file with line numbers) and get back structured findings.
4. Drop findings below the confidence floor or pointing at lines outside the diff, sort by severity, cap the count.
5. Post (or update) one summary comment, and add inline comments on the changed lines. `--dry-run` prints the
   summary only.

## Set up

1. Copy `ai_pr_reviewer/`, `requirements.txt` and `.github/workflows/ai-review.yml` into the repo you want reviewed.
2. Add a repository secret with your key (Settings > Secrets and variables > Actions > Secrets). For Claude that is
   `ANTHROPIC_API_KEY`; for the other providers see the next section.
3. Push those files to `master` or `main`; every push after the secret is set gets reviewed. To review a PR, open one:
   the reviewer runs from the base branch, so the PR that first adds it isn't reviewed (its job fails).
   `GITHUB_TOKEN` is provided by Actions.

## Choose a model

Pick the provider and model with variables, and give the matching key. Nothing else changes.

| Provider (`REVIEW_PROVIDER`) | Key variable | Needs `REVIEW_MODEL`? |
|---|---|---|
| `anthropic` (default) | `ANTHROPIC_API_KEY` (or an `ant auth login` sign-in locally) | no: `claude-opus-5-5` |
| `openai` (alias `codex`) | `OPENAI_API_KEY` | yes |
| `gemini` | `GEMINI_API_KEY` | yes |
| `openrouter` | `OPENROUTER_API_KEY` | yes |
| `groq`, `mistral`, `deepseek`, `xai`, `together` | `GROQ_API_KEY`, `MISTRAL_API_KEY`, `DEEPSEEK_API_KEY`, `XAI_API_KEY`, `TOGETHER_API_KEY` | yes |
| `ollama` (local) | none | yes |
| `custom` (any OpenAI-compatible server) | `REVIEW_API_KEY` if it wants one | yes, plus `REVIEW_BASE_URL` |

`REVIEW_API_KEY` works for whichever provider is selected, so a service not listed needs no code or workflow edit.

- **In GitHub:** add the key as a Secret, and `REVIEW_PROVIDER` / `REVIEW_MODEL` / `REVIEW_BASE_URL` as Variables.
  Only the keys named in `.github/workflows/ai-review.yml` are passed to the job: add a line there for another one.
- **Locally:** copy `.env.example` to `.env` (git-ignored) and fill it in, or set the variables in your shell.
- Run `python -m ai_pr_reviewer --list-providers` to see which providers have a key set (names only, never values).
- Use the model id exactly as the provider documents it. Keys are read from the environment only, are never printed or
  put in a comment, and are sent only to that provider's own address.
- Review quality depends on the model. A model that can't produce JSON matching the schema, or that
  has weak code reasoning, will give weaker reviews: the eval below is how to compare models.

## Settings (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `REVIEW_PROVIDER` | `anthropic` | Which provider, see above |
| `REVIEW_MODEL` | `claude-opus-5-5` for anthropic; none otherwise | Model id |
| `REVIEW_BASE_URL` | the provider's own | Address for `custom` or self-hosted servers |
| `REVIEW_EFFORT` | `high` | `low` / `medium` / `high` / `xhigh` / `max`. Sent as reasoning effort where the provider supports it (OpenAI, Gemini; `xhigh`/`max` become `high`), otherwise ignored |
| `REVIEW_MIN_CONFIDENCE` | `medium` | `low` / `medium` / `high`; findings below this are dropped |
| `REVIEW_MAX_FILES` | `25` | Files reviewed per PR |
| `REVIEW_MAX_FINDINGS` | `30` | Findings shown per PR |
| `REVIEW_IGNORE` | | Extra comma-separated glob patterns to skip |

## Try it locally (no comment posted)

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
$env:ANTHROPIC_API_KEY = "..."; $env:GITHUB_TOKEN = "..."     # or put them in .env
.venv\Scripts\python -m ai_pr_reviewer --repo owner/name --pr 123 --dry-run
.venv\Scripts\python -m ai_pr_reviewer --repo owner/name --range <base-sha>..<head-sha> --dry-run   # no PR needed
.venv\Scripts\python -m ai_pr_reviewer --repo owner/name --pr 123 --dry-run --provider codex --model <model id>
.venv\Scripts\python -m pytest
```

## Evaluate a model

`evals/` holds 30 pairs (60 cases) built from real bug-fix commits: a buggy diff the reviewer should flag, and the
fix, which it should leave alone. It is how to compare models on this task:

```powershell
.venv\Scripts\python -m evals.run_eval --provider codex --model <model id> --variant v1 --pairs 2   # small pilot first
.venv\Scripts\python -m evals.summarize --variant v1
```

`--reviewer oracle|null|spam` self-tests the harness offline for free. Prices for models the summary doesn't know
go in `evals/prices.json` as `{"model-id": [input_usd_per_million, output_usd_per_million]}`.
The first model-calling run needs a one-time `--approve-harness` from you.

## Security notes

- PR text and code are untrusted input. The prompt tells the model to treat them as data, and the model's output
  is only ever rendered as a comment, never executed.
- The workflow runs only for same-repo PRs and runs the reviewer from the base branch, not the PR's copy. A PR can
  still edit the workflow file itself, so treat anyone with write access as able to reach the secrets. Don't switch it
  to `pull_request_target`.
- The token is limited to `contents: read` and `pull-requests: write`.

## Not yet built

Planned:

- Static scanners (Semgrep, gitleaks)
- A verification pass over findings
- A GitHub App
