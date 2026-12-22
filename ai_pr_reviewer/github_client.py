"""The few GitHub REST calls the reviewer needs."""

from __future__ import annotations

import os
from dataclasses import dataclass

import requests

COMMENT_MARKER = "<!-- ai-pr-reviewer -->"


@dataclass(frozen=True)
class PullRequest:
    number: int
    title: str
    body: str
    head_sha: str


@dataclass(frozen=True)
class ChangedFile:
    filename: str
    status: str  # added | modified | removed | renamed | copied | changed | unchanged
    patch: str | None  # GitHub omits it for binary files and very large diffs
    additions: int
    deletions: int


def _changed_file(f: dict) -> ChangedFile:
    return ChangedFile(
        filename=f["filename"],
        status=f["status"],
        patch=f.get("patch"),
        additions=f.get("additions", 0),
        deletions=f.get("deletions", 0),
    )


class GitHub:
    def __init__(self, token: str, repo: str, session: requests.Session | None = None):
        self.repo = repo
        self.api = os.environ.get("GITHUB_API_URL", "https://api.github.com").rstrip("/")
        self.session = session or requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "ai-pr-reviewer",
            }
        )

    def _request(self, method: str, path: str, **kwargs) -> requests.Response:
        response = self.session.request(method, f"{self.api}/repos/{self.repo}{path}", timeout=30, **kwargs)
        response.raise_for_status()
        return response

    def _paginate(self, path: str, limit: int = 3000) -> list[dict]:
        items: list[dict] = []
        page = 1
        while len(items) < limit:
            batch = self._request("GET", path, params={"per_page": 100, "page": page}).json()
            items.extend(batch)
            if len(batch) < 100:
                break
            page += 1
        return items[:limit]

    def get_pull(self, number: int) -> PullRequest:
        data = self._request("GET", f"/pulls/{number}").json()
        return PullRequest(
            number=number,
            title=data.get("title") or "",
            body=data.get("body") or "",
            head_sha=data["head"]["sha"],
        )

    def list_files(self, number: int) -> list[ChangedFile]:
        return [_changed_file(f) for f in self._paginate(f"/pulls/{number}/files")]

    def get_compare(self, base: str, head: str) -> tuple[PullRequest, list[ChangedFile]]:
        """Pushed commits, shaped like a pull request so the same pipeline reviews them. GitHub caps this at 300 files."""
        data = self._request("GET", f"/compare/{base}...{head}").json()
        commits = data.get("commits") or []
        messages = [c["commit"]["message"] for c in commits]
        pushed = PullRequest(
            number=0,
            title=messages[-1].split("\n")[0] if messages else "",
            body="\n\n".join(messages),
            head_sha=commits[-1]["sha"] if commits else head,
        )
        return pushed, [_changed_file(f) for f in data.get("files") or []]

    def add_commit_comment(self, sha: str, body: str) -> None:
        # Always a new comment: editing one needs `contents: write`, creating one only `contents: read`.
        self._request("POST", f"/commits/{sha}/comments", json={"body": body})

    def get_file_content(self, path: str, ref: str) -> str | None:
        """The file as it is at the PR's head commit, or None if it can't be read as text."""
        try:
            response = self._request(
                "GET",
                f"/contents/{requests.utils.quote(path)}",
                params={"ref": ref},
                headers={"Accept": "application/vnd.github.raw+json"},
            )
        except requests.HTTPError:
            return None
        try:
            return response.content.decode("utf-8")
        except UnicodeDecodeError:
            return None

    def upsert_comment(self, number: int, body: str) -> None:
        """Edit the reviewer's earlier comment if there is one, so re-pushes don't stack comments."""
        for comment in self._paginate(f"/issues/{number}/comments"):
            if COMMENT_MARKER in (comment.get("body") or ""):
                self._request("PATCH", f"/issues/comments/{comment['id']}", json={"body": body})
                return
        self._request("POST", f"/issues/{number}/comments", json={"body": body})

    def post_inline_comments(self, number: int, head_sha: str, comments: list[tuple[str, int, str]]) -> None:
        """Post (path, line, body) comments as one review, skipping lines we commented on in an earlier push."""
        # ponytail: matches on path + line only, so a different problem found later on the same line shows up in the
        # summary comment alone. Key on a finding fingerprint if that matters.
        seen = {
            (c["path"], c.get("line"))  # line is null once the code under a comment changes, so it can be re-posted
            for c in self._paginate(f"/pulls/{number}/comments")
            if COMMENT_MARKER in (c.get("body") or "")
        }
        new = [
            {"path": path, "line": line, "side": "RIGHT", "body": f"{COMMENT_MARKER}\n{body}"}
            for path, line, body in comments
            if (path, line) not in seen
        ]
        if new:
            review = {"commit_id": head_sha, "event": "COMMENT", "body": f"AI review: {len(new)} inline comment(s).", "comments": new}
            self._request("POST", f"/pulls/{number}/reviews", json=review)
