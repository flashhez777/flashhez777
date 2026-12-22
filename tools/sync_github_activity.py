#!/usr/bin/env python3
"""Build a public-only GitHub activity snapshot for the FLASH portfolio."""

from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

USERNAME = "flashhez777"
API_ROOT = "https://api.github.com"
API_VERSION = "2026-03-10"
USER_AGENT = "FLASH-GitHub-Activity-Telemetry/1.0"
MAX_REPOSITORY_PAGES = 10
MAX_EVENT_PAGES = 3
MAX_RECENT_EVENTS = 16
SCHEDULE_SECONDS = 300


class SyncError(RuntimeError):
    """Raised when GitHub data cannot be retrieved or validated."""


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def parse_timestamp(value: Any) -> dt.datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def _api_request(
    url: str,
    token: str | None,
    extra_headers: dict[str, str] | None = None,
) -> tuple[Any, dict[str, str], int]:
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": API_VERSION,
        "User-Agent": USER_AGENT,
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if extra_headers:
        headers.update(extra_headers)

    request = urllib.request.Request(url, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            payload = json.loads(response.read().decode("utf-8"))
            return payload, dict(response.headers.items()), response.status
    except urllib.error.HTTPError as exc:
        response_headers = dict(exc.headers.items()) if exc.headers else {}
        if exc.code == 304:
            return None, response_headers, 304
        retry_after = response_headers.get("Retry-After")
        suffix = f" (Retry-After: {retry_after})" if retry_after else ""
        raise SyncError(f"GitHub API returned HTTP {exc.code} for {url}{suffix}") from exc
    except (urllib.error.URLError, TimeoutError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SyncError(f"GitHub API request failed for {url}: {exc}") from exc


def _safe_github_url(value: Any, fallback: str) -> str:
    if isinstance(value, str) and value.startswith("https://github.com/") and not any(
        char in value for char in "\r\n"
    ):
        return value
    return fallback


def normalize_event(raw: Any, username: str = USERNAME) -> dict[str, Any] | None:
    """Reduce one public event performed by this account to display-ready fields."""
    if not isinstance(raw, dict) or raw.get("public") is not True:
        return None

    repo = raw.get("repo") if isinstance(raw.get("repo"), dict) else {}
    repo_name = str(repo.get("name") or "")
    # The account events endpoint already scopes events to this user. Include
    # public actions across any public repository, not only repositories owned
    # by the account, while validating the repository slug before making a link.
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo_name):
        return None

    created = parse_timestamp(raw.get("created_at"))
    if created is None:
        return None

    payload = raw.get("payload") if isinstance(raw.get("payload"), dict) else {}
    event_type = str(raw.get("type") or "")
    action = str(payload.get("action") or "").replace("_", " ").strip()
    title = ""
    commit_count = 0

    if event_type == "PushEvent":
        try:
            commit_count = max(0, int(payload.get("size") or len(payload.get("commits") or [])))
        except (TypeError, ValueError):
            commit_count = 0
        unit = "commit" if commit_count == 1 else "commits"
        summary = f"Pushed {commit_count} {unit}" if commit_count else "Pushed changes"
        kind = "push"
    elif event_type == "PullRequestEvent":
        pr = payload.get("pull_request") if isinstance(payload.get("pull_request"), dict) else {}
        title = str(pr.get("title") or "")[:160]
        verb = action or "updated"
        summary = f"{verb.capitalize()} pull request"
        if title:
            summary += f": {title}"
        kind = "pull_request"
    elif event_type == "PullRequestReviewEvent":
        pr = payload.get("pull_request") if isinstance(payload.get("pull_request"), dict) else {}
        title = str(pr.get("title") or "")[:160]
        summary = "Reviewed a pull request" + (f": {title}" if title else "")
        kind = "review"
    elif event_type == "IssuesEvent":
        issue = payload.get("issue") if isinstance(payload.get("issue"), dict) else {}
        title = str(issue.get("title") or "")[:160]
        summary = f"{(action or 'updated').capitalize()} issue" + (f": {title}" if title else "")
        kind = "issue"
    elif event_type == "IssueCommentEvent":
        issue = payload.get("issue") if isinstance(payload.get("issue"), dict) else {}
        title = str(issue.get("title") or "")[:160]
        summary = "Commented on an issue" + (f": {title}" if title else "")
        kind = "comment"
    elif event_type == "WatchEvent":
        summary, kind = "Starred the repository", "star"
    elif event_type == "ForkEvent":
        summary, kind = "Forked the repository", "fork"
    elif event_type == "ReleaseEvent":
        release = payload.get("release") if isinstance(payload.get("release"), dict) else {}
        tag = str(release.get("tag_name") or "")[:80]
        summary = f"{(action or 'published').capitalize()} release" + (f" {tag}" if tag else "")
        kind = "release"
    elif event_type == "CreateEvent":
        ref_type = str(payload.get("ref_type") or "reference")
        ref = str(payload.get("ref") or "")[:100]
        summary = f"Created {ref_type}" + (f": {ref}" if ref else "")
        kind = "create"
    elif event_type == "DeleteEvent":
        ref_type = str(payload.get("ref_type") or "reference")
        ref = str(payload.get("ref") or "")[:100]
        summary = f"Deleted {ref_type}" + (f": {ref}" if ref else "")
        kind = "delete"
    elif event_type == "PublicEvent":
        summary, kind = "Made the repository public", "public"
    elif event_type == "GollumEvent":
        summary, kind = "Updated repository documentation", "wiki"
    else:
        return None

    repo_url = f"https://github.com/{repo_name}"
    if kind == "pull_request":
        pr = payload.get("pull_request") if isinstance(payload.get("pull_request"), dict) else {}
        event_url = _safe_github_url(pr.get("html_url"), repo_url)
    elif kind in {"issue", "comment"}:
        issue = payload.get("issue") if isinstance(payload.get("issue"), dict) else {}
        event_url = _safe_github_url(issue.get("html_url"), repo_url)
    else:
        event_url = repo_url

    return {
        "id": str(raw.get("id") or f"{event_type}:{repo_name}:{created.isoformat()}"),
        "kind": kind,
        "event_type": event_type,
        "summary": summary[:220],
        "title": title,
        "repository": repo_name,
        "url": event_url,
        "created_at": created.isoformat().replace("+00:00", "Z"),
        "commit_count": commit_count,
    }


def _normalise_page(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, list):
        raise SyncError("GitHub public events endpoint returned an unexpected response")
    events = [event for event in (normalize_event(item) for item in payload) if event]
    events.sort(key=lambda item: item["created_at"], reverse=True)
    return events


def fetch_public_events(
    token: str | None,
    state: dict[str, Any],
    now: dt.datetime,
) -> tuple[list[dict[str, Any]], dict[str, Any], int]:
    """Fetch up to GitHub's 300-event public timeline, using ETags and poll hints."""
    pages = state.get("pages") if isinstance(state.get("pages"), dict) else {}
    next_pages: dict[str, Any] = {}
    all_events: list[dict[str, Any]] = []
    poll_intervals: list[int] = []

    for page in range(1, MAX_EVENT_PAGES + 1):
        key = str(page)
        previous = pages.get(key) if isinstance(pages.get(key), dict) else {}
        last_checked = parse_timestamp(previous.get("last_checked_at"))
        previous_interval = int(previous.get("poll_interval_seconds") or 60)
        cached_events = previous.get("events") if isinstance(previous.get("events"), list) else []
        cached_page_count = int(previous.get("page_count") or len(cached_events))

        # GitHub can raise X-Poll-Interval during load. Preserve cached events
        # and avoid a request until the advertised interval has elapsed.
        if (
            previous_interval > SCHEDULE_SECONDS
            and last_checked is not None
            and (now - last_checked).total_seconds() < previous_interval
        ):
            next_pages[key] = previous
            all_events.extend(cached_events)
            poll_intervals.append(previous_interval)
            if cached_page_count < 100:
                break
            continue

        url = f"{API_ROOT}/users/{USERNAME}/events/public?per_page=100&page={page}"
        extra = {}
        if previous.get("etag"):
            extra["If-None-Match"] = str(previous["etag"])

        payload, headers, status = _api_request(url, token, extra)
        try:
            interval = max(1, int(headers.get("X-Poll-Interval", "60")))
        except (TypeError, ValueError):
            interval = 60
        poll_intervals.append(interval)

        if status == 304:
            events = cached_events
            page_count = cached_page_count
        else:
            events = _normalise_page(payload)
            page_count = len(payload) if isinstance(payload, list) else 0

        page_state: dict[str, Any] = {
            "etag": headers.get("ETag") or previous.get("etag") or "",
            "events": events,
            "page_count": page_count,
            "poll_interval_seconds": interval,
        }
        if interval > SCHEDULE_SECONDS:
            page_state["last_checked_at"] = now.isoformat().replace("+00:00", "Z")
        next_pages[key] = page_state
        all_events.extend(events)

        if page_count < 100:
            break

    # Deduplicate across pages, then restore newest-first ordering.
    unique: dict[str, dict[str, Any]] = {}
    for event in all_events:
        unique[event["id"]] = event
    ordered = sorted(unique.values(), key=lambda item: item["created_at"], reverse=True)
    return ordered[:300], {"schema_version": 1, "pages": next_pages}, max(poll_intervals or [60])


def fetch_public_repositories(token: str | None) -> list[dict[str, Any]]:
    repositories: list[dict[str, Any]] = []
    for page in range(1, MAX_REPOSITORY_PAGES + 1):
        url = (
            f"{API_ROOT}/users/{USERNAME}/repos?type=owner&sort=updated"
            f"&per_page=100&page={page}"
        )
        payload, _, _ = _api_request(url, token)
        if not isinstance(payload, list):
            raise SyncError("GitHub repository endpoint returned an unexpected response")
        for item in payload:
            if not isinstance(item, dict):
                continue
            if item.get("private") is True or item.get("visibility") == "private":
                continue
            owner = item.get("owner") if isinstance(item.get("owner"), dict) else {}
            if str(owner.get("login", "")).casefold() != USERNAME.casefold():
                continue
            full_name = str(item.get("full_name") or "")
            if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", full_name):
                continue
            repositories.append(item)
        if len(payload) < 100:
            break
    return repositories


def build_snapshot(
    profile: dict[str, Any],
    repositories: list[dict[str, Any]],
    events: list[dict[str, Any]],
    now: dt.datetime | None = None,
    poll_interval_seconds: int = 60,
) -> dict[str, Any]:
    now = now or utc_now()
    now = now.astimezone(dt.timezone.utc)
    cutoff_30d = now - dt.timedelta(days=30)
    cutoff_14d = now.date() - dt.timedelta(days=13)

    recent_30d = [
        event for event in events
        if (stamp := parse_timestamp(event.get("created_at"))) is not None and stamp >= cutoff_30d
    ]

    totals = {
        "commits_30d": sum(int(event.get("commit_count") or 0) for event in recent_30d),
        "pushes_30d": sum(event.get("kind") == "push" for event in recent_30d),
        "pull_requests_30d": sum(event.get("kind") == "pull_request" for event in recent_30d),
        "reviews_30d": sum(event.get("kind") == "review" for event in recent_30d),
        "issues_30d": sum(event.get("kind") == "issue" for event in recent_30d),
        "releases_30d": sum(event.get("kind") == "release" for event in recent_30d),
        "stars_30d": sum(event.get("kind") == "star" for event in recent_30d),
        "forks_30d": sum(event.get("kind") == "fork" for event in recent_30d),
    }

    daily: list[dict[str, Any]] = []
    for offset in range(14):
        day = cutoff_14d + dt.timedelta(days=offset)
        day_events = [
            event for event in events
            if (stamp := parse_timestamp(event.get("created_at"))) is not None and stamp.date() == day
        ]
        daily.append({
            "date": day.isoformat(),
            "events": len(day_events),
            "commits": sum(int(event.get("commit_count") or 0) for event in day_events),
        })

    languages: dict[str, int] = {}
    for repo in repositories:
        language = repo.get("language")
        if isinstance(language, str) and language.strip():
            languages[language.strip()] = languages.get(language.strip(), 0) + 1

    top_repositories = sorted(
        repositories,
        key=lambda item: (
            int(item.get("stargazers_count") or 0),
            str(item.get("pushed_at") or ""),
        ),
        reverse=True,
    )[:8]
    repo_cards = []
    for repo in top_repositories:
        full_name = str(repo.get("full_name") or "")
        if not full_name.startswith(USERNAME + "/"):
            continue
        repo_cards.append({
            "name": str(repo.get("name") or full_name.split("/", 1)[-1])[:100],
            "full_name": full_name,
            "url": f"https://github.com/{full_name}",
            "description": str(repo.get("description") or "")[:180],
            "language": str(repo.get("language") or "Not specified")[:50],
            "stars": int(repo.get("stargazers_count") or 0),
            "forks": int(repo.get("forks_count") or 0),
            "pushed_at": str(repo.get("pushed_at") or ""),
        })

    latest = sorted(events, key=lambda item: item["created_at"], reverse=True)[:MAX_RECENT_EVENTS]
    last_activity = latest[0]["created_at"] if latest else None

    return {
        "schema_version": 1,
        "status": "ok",
        "generated_at": now.isoformat().replace("+00:00", "Z"),
        "username": USERNAME,
        "visibility": "public_only",
        "source": "GitHub public profile, public repositories and public Events API",
        "refresh_target_seconds": SCHEDULE_SECONDS,
        "event_poll_interval_seconds": int(poll_interval_seconds),
        "metrics": {
            "public_repositories": int(profile.get("public_repos") or len(repositories)),
            "followers": int(profile.get("followers") or 0),
            "following": int(profile.get("following") or 0),
            "stars": sum(int(repo.get("stargazers_count") or 0) for repo in repositories),
            "forks": sum(int(repo.get("forks_count") or 0) for repo in repositories),
            **totals,
            "events_14d": sum(item["events"] for item in daily),
            "tracked_public_repositories": len(repositories),
        },
        "daily_activity": daily,
        "language_repositories": [
            {"name": name, "repositories": count}
            for name, count in sorted(languages.items(), key=lambda item: (-item[1], item[0]))[:8]
        ],
        "top_repositories": repo_cards,
        "recent_events": latest,
        "last_activity_at": last_activity,
        "limitations": (
            "Public data only. GitHub's public Events API is delayed and limited to up to "
            "300 events from the past 30 days; this dashboard is near-real-time, not a "
            "second-by-second or complete private contribution record."
        ),
    }


def read_state(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"schema_version": 1, "pages": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SyncError(f"Could not read activity state {path}: {exc}") from exc
    if not isinstance(data, dict) or data.get("schema_version") != 1:
        raise SyncError(f"Activity state {path} has an unsupported schema")
    return data


def write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2, sort_keys=True)
            stream.write("\n")
        os.replace(temporary, path)
    except Exception:
        try:
            os.unlink(temporary)
        except OSError:
            pass
        raise


def run(output_path: Path, state_path: Path) -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    state = read_state(state_path)
    profile_url = f"{API_ROOT}/users/{USERNAME}"
    profile, _, _ = _api_request(profile_url, token)
    if not isinstance(profile, dict) or str(profile.get("login") or "").casefold() != USERNAME.casefold():
        raise SyncError("GitHub profile endpoint returned an unexpected account")
    repositories = fetch_public_repositories(token)
    events, next_state, poll_interval = fetch_public_events(token, state, utc_now())
    snapshot = build_snapshot(profile, repositories, events, utc_now(), poll_interval)

    # State is committed by the workflow only when ETags or public events change.
    write_json_atomic(state_path, next_state)
    write_json_atomic(output_path, snapshot)
    return snapshot


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("_build/data/activity.json"))
    parser.add_argument("--state", type=Path, default=Path("data/activity-state.json"))
    args = parser.parse_args()
    try:
        snapshot = run(args.output, args.state)
    except SyncError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(
        "GitHub activity snapshot ready: "
        f"{snapshot['metrics']['public_repositories']} public repositories, "
        f"{snapshot['metrics']['stars']} stars, "
        f"{snapshot['metrics']['events_14d']} recent public events."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
