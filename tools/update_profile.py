#!/usr/bin/env python3
"""Refresh the generated, public-data portion of the FLASH GitHub profile."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
README_PATH = ROOT / "README.md"
UPDATES_PATH = ROOT / "profile" / "updates.json"
START_MARKER = "<!-- FLASH_PROFILE_AUTO_START -->"
END_MARKER = "<!-- FLASH_PROFILE_AUTO_END -->"
USERNAME = "flashhez777"
PROFILE_REPOSITORY = f"{USERNAME}/{USERNAME}"
API_ROOT = "https://api.github.com"
USER_AGENT = "FLASH-Profile-Auto-Refresh/1.0"
MAX_REPOSITORIES = 30
EXCLUDED_REPOSITORY_NAMES = {
    "windows-tools", "windows-nt5", "win11src", "windows-research-kernel-wrk-",
    "winring0", "inpout32", "winio", "pawnio.modules", "dwm-basic",
    "zwtimerresolution", "threadtool", "vain", "windowsnoirtheme",
}
NON_LINUX_PROFILE_PATTERN = re.compile(
    r"(?i)(?:\bwindows?\b|\bwin(?:32|64|nt|11)\b|\bpowershell\b|"
    r"\bwinring0\b|\binpout32\b|\bwinio\b|\bdwm\b|"
    r"\bzwtimerresolution\b|\bthreadtool\b|\bregistry\b|\bbatch(?:file)?\b)"
)


class ProfileRefreshError(RuntimeError):
    """Raised when input data or generated README markers are invalid."""


def _clean_inline(value: Any, limit: int = 220) -> str:
    text = " ".join(str(value or "").split())[:limit]
    # Escape Markdown metacharacters so public repository descriptions cannot
    # inject headings, links, images, or additional list entries into the profile.
    text = html.escape(text, quote=False)
    return re.sub(r"([\\`*_{}\[\]()#+.!|>~-])", r"\\\1", text)


def validate_updates(data: Any) -> list[dict[str, str]]:
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise ProfileRefreshError("profile/updates.json must use schema_version 1")
    entries = data.get("entries")
    if not isinstance(entries, list):
        raise ProfileRefreshError("profile/updates.json entries must be an array")

    validated: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ProfileRefreshError(f"entry {index} must be an object")
        required = ("id", "date", "kind", "area", "title", "summary", "source_url")
        if any(not isinstance(entry.get(key), str) or not entry[key].strip() for key in required):
            raise ProfileRefreshError(f"entry {index} must contain non-empty string fields: {', '.join(required)}")
        item = {key: entry[key].strip() for key in required}
        if item["id"] in seen_ids:
            raise ProfileRefreshError(f"duplicate profile update id: {item['id']}")
        seen_ids.add(item["id"])
        try:
            dt.date.fromisoformat(item["date"])
        except ValueError as exc:
            raise ProfileRefreshError(f"entry {index} has an invalid ISO date") from exc
        if item["kind"] not in {"discovery", "research", "project", "milestone", "learning"}:
            raise ProfileRefreshError(f"entry {index} has unsupported kind: {item['kind']}")
        if len(item["title"]) > 120 or len(item["summary"]) > 600:
            raise ProfileRefreshError(f"entry {index} title or summary is too long")
        parsed = urllib.parse.urlparse(item["source_url"])
        if parsed.scheme != "https" or not parsed.netloc:
            raise ProfileRefreshError(f"entry {index} source_url must be an HTTPS URL")
        validated.append(item)

    return sorted(validated, key=lambda x: (x["date"], x["id"]), reverse=True)


def load_updates(path: Path = UPDATES_PATH) -> list[dict[str, str]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ProfileRefreshError(f"missing profile updates file: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ProfileRefreshError(f"invalid JSON in {path}: {exc}") from exc
    return validate_updates(data)


def select_public_repositories(raw_repositories: Any, username: str = USERNAME) -> list[dict[str, Any]]:
    if not isinstance(raw_repositories, list):
        raise ProfileRefreshError("GitHub repository API response must be an array")

    selected: list[dict[str, Any]] = []
    profile_full_name = f"{username}/{username}".lower()
    for repo in raw_repositories:
        if not isinstance(repo, dict):
            continue
        full_name = str(repo.get("full_name") or "")
        visibility = repo.get("visibility")
        if visibility != "public" or full_name.lower() == profile_full_name:
            continue
        repository_name = full_name.rsplit("/", 1)[-1]
        description = str(repo.get("description") or "")
        searchable_identity = f"{full_name} {repository_name} {description}"
        if repository_name.casefold() in EXCLUDED_REPOSITORY_NAMES:
            continue
        if NON_LINUX_PROFILE_PATTERN.search(searchable_identity):
            continue
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", full_name):
            continue
        selected.append({
            "full_name": full_name,
            "name": str(repo.get("name") or full_name.split("/", 1)[1]),
            "url": f"https://github.com/{full_name}",
            "description": str(repo.get("description") or ""),
            "language": str(repo.get("language") or "Not specified"),
            "pushed_at": str(repo.get("pushed_at") or ""),
            "stars": int(repo.get("stargazers_count") or 0),
            "archived": bool(repo.get("archived")),
        })

    selected.sort(key=lambda r: (r["pushed_at"], r["full_name"].lower()), reverse=True)
    return selected[:MAX_REPOSITORIES]


def fetch_public_repositories(username: str = USERNAME, token: str | None = None) -> list[dict[str, Any]]:
    repos: list[dict[str, Any]] = []
    page = 1
    while page <= 5:
        url = f"{API_ROOT}/users/{urllib.parse.quote(username)}/repos?type=public&sort=updated&per_page=100&page={page}"
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": USER_AGENT,
        }
        if token:
            headers["Authorization"] = f"Bearer {token}"
        request = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError) as exc:
            raise ProfileRefreshError(f"GitHub repository discovery failed: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise ProfileRefreshError("GitHub returned invalid JSON while listing repositories") from exc
        if not isinstance(payload, list):
            raise ProfileRefreshError("GitHub repository listing returned an unexpected response")
        repos.extend(payload)
        if len(payload) < 100:
            break
        page += 1
    return select_public_repositories(repos, username=username)


def _format_date(timestamp: str) -> str:
    if not timestamp:
        return "Date unavailable"
    try:
        parsed = dt.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        return parsed.date().isoformat()
    except ValueError:
        return "Date unavailable"


def render_managed_section(
    repositories: list[dict[str, Any]],
    updates: list[dict[str, str]],
    generated_at: dt.datetime | None = None,
) -> str:
    generated_at = generated_at or dt.datetime.now(dt.timezone.utc)
    lines = [
        "<!-- Generated by tools/update_profile.py. Edit profile/updates.json for research notes. -->",
        "#### Public GitHub projects",
        "",
        "This list is refreshed from public GitHub repository metadata. Private repositories and platform-specific projects outside this Linux/Kali profile are excluded. The profile text above remains curated separately.",
        "",
    ]

    if repositories:
        for repo in repositories:
            name = _clean_inline(repo["name"], 100)
            description = _clean_inline(repo["description"], 220)
            language = _clean_inline(repo["language"], 50)
            pushed = _format_date(repo["pushed_at"])
            archived = " · archived" if repo["archived"] else ""
            summary = f" — {description}" if description else ""
            safe_url = html.escape(str(repo["url"]), quote=True)
            badge_alt = html.escape(f"Open {name} repository", quote=True)
            lines.append(
                f'- **{name}**{summary} '
                f'<a class="profile-project-tab" href="{safe_url}">'
                f'<img src="https://img.shields.io/badge/OPEN-REPOSITORY-367BF5?style=flat-square&logo=github&logoColor=white" '
                f'alt="{badge_alt}" /></a>'
            )
            lines.append(f"  <code>{language}</code> · {repo['stars']} stars · last pushed {pushed}{archived}")
    else:
        lines.append("No public repositories were returned by GitHub at the time of this refresh.")

    lines.extend(["", "#### Research and development notes", ""])
    if updates:
        for item in updates:
            title = _clean_inline(item["title"], 120)
            area = _clean_inline(item["area"], 80)
            summary = _clean_inline(item["summary"], 600)
            kind = _clean_inline(item["kind"], 20)
            safe_url = html.escape(item["source_url"], quote=True)
            lines.append(f'- **{item["date"]} · {kind} · {area}:** <a class="profile-project-tab" href="{safe_url}"><img src="https://img.shields.io/badge/OPEN-RESEARCH-20C5EF?style=flat-square&logo=readthedocs&logoColor=071326" alt="Open research note: {html.escape(title, quote=True)}" /></a> — {summary}')
    else:
        lines.append("No public research notes have been added yet. New public-safe discoveries, completed project milestones, and research outcomes can be recorded in <code>profile/updates.json</code>.")

    lines.extend([
        "",
        "#### Synchronization status",
        "",
        f"Profile data refreshed: **{generated_at.astimezone(dt.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}**.",
        "",
        "GitHub Actions refreshes this generated section daily and when profile data or the generator changes. It discovers public repository metadata; it does not read private conversations, local files, or private repositories. Research notes are added only when a public-safe summary and source are deliberately recorded in `profile/updates.json`.",
    ])
    return "\n".join(lines)


def replace_managed_section(readme: str, generated: str) -> str:
    if readme.count(START_MARKER) != 1 or readme.count(END_MARKER) != 1:
        raise ProfileRefreshError("README must contain each profile auto-update marker exactly once")
    start = readme.index(START_MARKER) + len(START_MARKER)
    end = readme.index(END_MARKER)
    if end < start:
        raise ProfileRefreshError("README profile auto-update markers are out of order")
    return readme[:start] + "\n\n" + generated.rstrip() + "\n\n" + readme[end:]


def main() -> int:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    repositories = fetch_public_repositories(token=token)
    updates = load_updates()
    current = README_PATH.read_text(encoding="utf-8")
    generated = render_managed_section(repositories, updates)
    updated = replace_managed_section(current, generated)
    if updated != current:
        README_PATH.write_text(updated, encoding="utf-8", newline="\n")
        print("README.md updated")
    else:
        print("README.md is already current")
    print(f"Public repositories discovered: {len(repositories)}")
    print(f"Public research notes: {len(updates)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except ProfileRefreshError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
