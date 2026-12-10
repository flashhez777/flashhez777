#!/usr/bin/env python3
"""Refresh the profile README's recently-created public repository tabs.

Uses only the Python standard library. The scheduled GitHub Actions workflow runs
this every five minutes and commits only when the rendered repository list changes.
"""
from __future__ import annotations

import html
import json
import os
import re
import textwrap
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlparse
from urllib.request import Request, urlopen

USERNAME = "flashhez777"
PROFILE_REPOSITORY = "flashhez777/flashhez777"
MAX_REPOSITORIES = 4
START_MARKER = "<!-- RECENT_PUBLIC_REPOSITORIES:START -->"
END_MARKER = "<!-- RECENT_PUBLIC_REPOSITORIES:END -->"
API_BASE = f"https://api.github.com/users/{USERNAME}/repos"


def fetch_public_repositories(token: str | None = None) -> list[dict[str, Any]]:
    """Fetch all public repositories owned by USERNAME, newest first."""
    repositories: list[dict[str, Any]] = []
    page = 1

    while True:
        url = (
            f"{API_BASE}?type=owner&sort=created&direction=desc"
            f"&per_page=100&page={page}"
        )
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "flash-profile-repository-sync",
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"

        request = Request(url, headers=headers, method="GET")
        try:
            with urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError) as exc:
            detail = getattr(exc, "reason", None) or str(exc)
            raise RuntimeError(f"GitHub repository API request failed: {detail}") from exc
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise RuntimeError("GitHub repository API returned invalid JSON.") from exc

        if not isinstance(payload, list):
            raise RuntimeError("GitHub repository API response was not a list.")

        repositories.extend(item for item in payload if isinstance(item, dict))
        if len(payload) < 100:
            break
        page += 1

    return repositories


def _is_valid_owned_repository(repository: dict[str, Any]) -> bool:
    """Reject private, foreign-owned, profile-self, and malformed entries."""
    owner = repository.get("owner")
    if not isinstance(owner, dict):
        return False

    owner_login = owner.get("login")
    if not isinstance(owner_login, str) or owner_login.casefold() != USERNAME.casefold():
        return False

    if repository.get("private") is not False:
        return False

    full_name = repository.get("full_name")
    if not isinstance(full_name, str) or full_name.casefold() == PROFILE_REPOSITORY.casefold():
        return False

    created_at = repository.get("created_at")
    if not isinstance(created_at, str) or not created_at.strip():
        return False

    html_url = repository.get("html_url")
    if not isinstance(html_url, str):
        return False
    parsed = urlparse(html_url)
    parts = [part for part in parsed.path.split("/") if part]
    if (
        parsed.scheme != "https"
        or parsed.netloc.casefold() != "github.com"
        or len(parts) != 2
        or parts[0].casefold() != USERNAME.casefold()
    ):
        return False

    return True


def select_recent_public_repositories(
    repositories: list[dict[str, Any]],
    limit: int = MAX_REPOSITORIES,
) -> list[dict[str, Any]]:
    """Return the newest public repos owned by the profile account."""
    if limit < 1:
        raise ValueError("limit must be at least one")

    eligible = [repo for repo in repositories if _is_valid_owned_repository(repo)]
    eligible.sort(key=lambda repo: repo["created_at"], reverse=True)
    return eligible[:limit]


def _format_created_date(value: str) -> str:
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return parsed.strftime("%Y-%m-%d")
    except ValueError:
        return "DATE UNAVAILABLE"


def _safe_description(value: Any, repository_name: str | None = None) -> str:
    fallback = "Public repository by @flashhez777."
    if not isinstance(value, str) or not value.strip():
        return fallback
    compact = re.sub(r"\s+", " ", value).strip()
    # Some repositories use their own name as a placeholder description.
    normalized = compact.strip(" .").casefold()
    if repository_name and normalized == repository_name.strip().casefold():
        return fallback
    return html.escape(textwrap.shorten(compact, width=92, placeholder="…"))


def render_recent_repository_tabs(repositories: list[dict[str, Any]]) -> str:
    """Render a compact, GitHub-compatible row of clickable repository tabs."""
    if not repositories:
        return (
            '<p align="center"><sub>NO PUBLIC REPOSITORIES FOUND</sub></p>'
        )

    width = max(1, 100 // len(repositories))
    cells: list[str] = []

    for index, repository in enumerate(repositories, start=1):
        name = repository.get("name")
        url = repository.get("html_url")
        if not isinstance(name, str) or not isinstance(url, str):
            continue

        safe_name = html.escape(name)
        safe_url = html.escape(url, quote=True)
        language = repository.get("language")
        if not isinstance(language, str) or not language.strip():
            language = "PUBLIC REPOSITORY"
        safe_language = html.escape(language.strip().upper())
        created = _format_created_date(repository["created_at"])
        description = _safe_description(repository.get("description"), name)
        tab_label = "LATEST" if index == 1 else f"RECENT 0{index}"

        cells.append(
            f"""    <td width="{width}%" valign="top">
      <sub>{tab_label} &nbsp; / &nbsp; {created}</sub><br><br>
      <strong><a href="{safe_url}">{safe_name} ↗</a></strong><br>
      <sub>{safe_language}</sub><br><br>
      <sub>{description}</sub><br><br>
      <a href="{safe_url}"><sub>OPEN REPOSITORY ↗</sub></a>
    </td>"""
        )

    if not cells:
        return '<p align="center"><sub>NO PUBLIC REPOSITORIES FOUND</sub></p>'

    return "<table>\n  <tr>\n" + "\n".join(cells) + "\n  </tr>\n</table>"


def update_readme_content(readme: str, repositories: list[dict[str, Any]]) -> str:
    """Replace exactly one generated block and preserve the rest of the README."""
    if readme.count(START_MARKER) != 1 or readme.count(END_MARKER) != 1:
        raise ValueError("README must contain exactly one pair of repository markers.")

    start = readme.index(START_MARKER)
    end = readme.index(END_MARKER)
    if end <= start:
        raise ValueError("README repository markers are out of order.")

    block = (
        START_MARKER
        + "\n"
        + render_recent_repository_tabs(repositories)
        + "\n"
        + END_MARKER
    )
    return readme[:start] + block + readme[end + len(END_MARKER):]


def main() -> int:
    readme_path = Path(
        os.environ.get(
            "PROFILE_README_PATH",
            Path(__file__).resolve().parents[1] / "README.md",
        )
    )
    if not readme_path.is_file():
        raise RuntimeError(f"README file not found: {readme_path}")

    original = readme_path.read_text(encoding="utf-8")
    token = os.environ.get("GITHUB_TOKEN")
    repositories = select_recent_public_repositories(
        fetch_public_repositories(token)
    )
    updated = update_readme_content(original, repositories)

    if updated == original:
        print(f"No change: {len(repositories)} recent public repositories are current.")
        return 0

    readme_path.write_text(updated, encoding="utf-8", newline="\n")
    print(f"Updated recent public repository tabs: {len(repositories)} repositories.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
