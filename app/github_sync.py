"""Live GitHub repository synchronization using the GitHub REST API."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any


class GitHubSync:
    """Fetches and caches public GitHub repositories for a given username."""

    def __init__(self, username: str, ttl_seconds: int = 300) -> None:
        self.username = username
        self.ttl_seconds = ttl_seconds
        self._cached_at: float = 0.0
        self._cached_result: dict[str, Any] | None = None

    def fetch_repos(self, force_refresh: bool = False) -> dict[str, Any]:
        """Return normalized GitHub repositories with graceful offline fallback."""
        now = time.monotonic()
        if (
            not force_refresh
            and self._cached_result is not None
            and (now - self._cached_at) < self.ttl_seconds
        ):
            return self._cached_result

        url = (
            f"https://api.github.com/users/{self.username}/repos"
            "?sort=updated&per_page=12&type=owner"
        )
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "sharvesh-portfolio-api/1.0",
        }
        token = os.environ.get("GITHUB_TOKEN", "").strip()
        if token:
            headers["Authorization"] = f"Bearer {token}"

        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=5) as resp:
                raw = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            result = {
                "username": self.username,
                "synced": False,
                "repos": [],
                "error": str(exc),
            }
            self._cached_result = result
            self._cached_at = now
            return result

        repos = []
        for item in raw:
            if item.get("fork"):
                continue
            repos.append(
                {
                    "id": f"gh-{item.get('name', 'repo')}",
                    "title": item.get("name", "Repository"),
                    "category": item.get("language") or "GitHub Repo",
                    "status": "GitHub Live",
                    "featured": bool(item.get("stargazers_count", 0) > 0),
                    "summary": item.get("description")
                    or "Public repository synced live from GitHub.",
                    "stack": [
                        val
                        for val in [item.get("language"), *(item.get("topics") or [])[:3]]
                        if val
                    ],
                    "url": item.get("html_url", ""),
                    "stars": item.get("stargazers_count", 0),
                    "updated_at": item.get("updated_at", ""),
                    "source": "github",
                }
            )

        result = {
            "username": self.username,
            "synced": True,
            "count": len(repos),
            "repos": repos,
        }
        self._cached_result = result
        self._cached_at = now
        return result
