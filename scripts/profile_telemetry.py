#!/usr/bin/env python3
"""Build a monochrome, near-real-time GitHub public activity dashboard.

Uses only Python's standard library. The workflow supplies GITHUB_TOKEN.
Only public profile, repository, and public event data are requested.
"""
from __future__ import annotations

import collections
import datetime as dt
import html
import json
import os
import pathlib
import re
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

USERNAME = os.environ.get("GITHUB_USERNAME", "flashhez777").strip()
TOKEN = (os.environ.get("PROFILE_GITHUB_TOKEN") or os.environ.get("GITHUB_TOKEN", "")).strip()
API = "https://api.github.com"
ROOT = pathlib.Path(__file__).resolve().parents[1]
SVG_PATH = ROOT / "assets" / "flash-live-telemetry.svg"
JSON_PATH = ROOT / "data" / "live-telemetry.json"
UTC = dt.timezone.utc
MAX_API_RESPONSE_BYTES = 8 * 1024 * 1024


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    """A fixed GitHub API bearer token must never follow an arbitrary redirect."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


_GITHUB_API_OPENER = urllib.request.build_opener(_RejectRedirects)


def validate_username(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,39}", value):
        raise ValueError("GITHUB_USERNAME must be a valid GitHub login.")
    return value


def validate_api_token(value: str) -> str:
    if not isinstance(value, str) or len(value) > 8192 or any(ord(char) < 32 or ord(char) == 127 for char in value):
        raise ValueError("GitHub API token contains invalid characters or is too long.")
    return value


def api_get(path: str):
    if not isinstance(path, str) or not path.startswith("/") or path.startswith("//") or "\\" in path:
        raise ValueError("GitHub API path must be a same-origin absolute path.")
    url = API + path
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "flash-profile-telemetry",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    last_error = None
    for attempt in range(4):
        request = urllib.request.Request(url, headers=headers)
        try:
            with _GITHUB_API_OPENER.open(request, timeout=30) as response:
                payload = response.read(MAX_API_RESPONSE_BYTES + 1)
                if len(payload) > MAX_API_RESPONSE_BYTES:
                    raise RuntimeError(f"GitHub API response exceeded {MAX_API_RESPONSE_BYTES} bytes for {path}.")
                return json.loads(payload.decode("utf-8"))
        except urllib.error.HTTPError as error:
            last_error = error
            if error.code not in (403, 429, 500, 502, 503, 504) or attempt == 3:
                detail = error.read(500).decode("utf-8", "replace")
                raise RuntimeError(f"GitHub API returned HTTP {error.code} for {path}: {detail}") from error
        except (urllib.error.URLError, TimeoutError) as error:
            last_error = error
            if attempt == 3:
                raise RuntimeError(f"GitHub API request failed for {path}: {error}") from error
        time.sleep(2 ** attempt)
    raise RuntimeError(f"GitHub API request failed: {last_error}")


def parse_time(value: str | None):
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(UTC)
    except (TypeError, ValueError):
        return None


def get_repositories():
    repositories = []
    capped = False
    for page in range(1, 11):
        query = urllib.parse.urlencode({
            "type": "owner", "per_page": 100, "page": page, "sort": "updated"
        })
        batch = api_get(f"/users/{urllib.parse.quote(USERNAME, safe="")}/repos?{query}")
        if not isinstance(batch, list):
            raise RuntimeError("Unexpected response while reading public repositories.")
        repositories.extend(batch)
        if len(batch) < 100:
            break
        if page == 10:
            capped = True
    return repositories, capped


def get_public_events():
    events = []
    capped = False
    # GitHub's user event timeline is limited to 300 events / 30 days.
    for page in range(1, 4):
        query = urllib.parse.urlencode({"per_page": 100, "page": page})
        batch = api_get(f"/users/{urllib.parse.quote(USERNAME)}/events/public?{query}")
        if not isinstance(batch, list):
            raise RuntimeError("Unexpected response while reading public activity.")
        events.extend(batch)
        if len(batch) < 100:
            break
        if page == 3:
            capped = True
    return events, capped


def event_label(event_type: str) -> str:
    labels = {
        "PushEvent": "PUSHED COMMITS",
        "CreateEvent": "CREATED A BRANCH OR REPOSITORY",
        "PullRequestEvent": "PULL REQUEST ACTIVITY",
        "IssuesEvent": "ISSUE ACTIVITY",
        "ReleaseEvent": "PUBLISHED A RELEASE",
        "WatchEvent": "STARRED A REPOSITORY",
        "ForkEvent": "FORKED A REPOSITORY",
        "DeleteEvent": "DELETED A REF",
        "PublicEvent": "MADE A REPOSITORY PUBLIC",
        "IssueCommentEvent": "COMMENTED ON AN ISSUE",
        "CommitCommentEvent": "COMMENTED ON A COMMIT",
        "PullRequestReviewEvent": "REVIEWED A PULL REQUEST",
    }
    return labels.get(event_type, event_type.replace("Event", "").replace("_", " ").upper() or "PUBLIC ACTIVITY")


def relative_time(when: dt.datetime | None, now: dt.datetime) -> str:
    if when is None:
        return "NO RECENT PUBLIC EVENT"
    seconds = max(0, int((now - when).total_seconds()))
    if seconds < 60:
        return f"{seconds}s AGO"
    if seconds < 3600:
        return f"{seconds // 60}m AGO"
    if seconds < 86400:
        return f"{seconds // 3600}h AGO"
    return f"{seconds // 86400}d AGO"


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def atomic_write(path: pathlib.Path, content: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as handle:
        handle.write(content)
        temporary = pathlib.Path(handle.name)
    temporary.replace(path)


def resolve_follower_metrics(public_profile: dict, authenticated_profile: dict | None, username: str):
    """Return verified follower/following counts without publishing private-profile zeroes."""
    if (
        isinstance(authenticated_profile, dict)
        and str(authenticated_profile.get("login", "")).lower() == username.lower()
    ):
        return {
            "followers": int(authenticated_profile.get("followers", 0) or 0),
            "following": int(authenticated_profile.get("following", 0) or 0),
            "status": "verified_owner_token",
        }
    followers = int(public_profile.get("followers", 0) or 0)
    following = int(public_profile.get("following", 0) or 0)
    # GitHub documents that private-profile follower/following values may be zero
    # for requests not authenticated as the account owner. A zero is ambiguous.
    return {
        "followers": followers if followers > 0 else None,
        "following": following if following > 0 else None,
        "status": "public_api" if followers > 0 or following > 0 else "owner_token_required",
    }


def build_snapshot():
    validate_username(USERNAME)
    validate_api_token(TOKEN)
    now = dt.datetime.now(UTC)
    profile = api_get(f"/users/{urllib.parse.quote(USERNAME)}")
    if not isinstance(profile, dict) or profile.get("login", "").lower() != USERNAME.lower():
        raise RuntimeError("GitHub returned an unexpected profile identity.")

    authenticated_profile = None
    if TOKEN:
        try:
            candidate = api_get("/user")
            if isinstance(candidate, dict) and str(candidate.get("login", "")).lower() == USERNAME.lower():
                authenticated_profile = candidate
        except RuntimeError:
            # Public metrics remain usable; owner-only follower fields will be marked unavailable.
            authenticated_profile = None
    follower_metrics = resolve_follower_metrics(profile, authenticated_profile, USERNAME)

    repos, repos_capped = get_repositories()
    events, events_capped = get_public_events()

    parsed_events = []
    for event in events:
        created = parse_time(event.get("created_at"))
        if created and now - dt.timedelta(days=30) <= created <= now + dt.timedelta(minutes=5):
            parsed_events.append((created, event))
    parsed_events.sort(key=lambda item: item[0])

    cutoff_7d = now - dt.timedelta(days=7)
    recent_7d = [(created, event) for created, event in parsed_events if created >= cutoff_7d]
    pushes_7d = [(created, event) for created, event in recent_7d if event.get("type") == "PushEvent"]

    push_by_date = collections.Counter()
    for created, event in recent_7d:
        if event.get("type") == "PushEvent":
            push_by_date[created.date().isoformat()] += 1

    last_event = parsed_events[-1] if parsed_events else None
    latest_event = last_event[1] if last_event else {}
    latest_created = last_event[0] if last_event else None
    latest_repo = (latest_event.get("repo") or {}).get("name", "No public activity yet")
    if len(latest_repo) > 42:
        latest_repo = "…" + latest_repo[-41:]

    days = [now.date() - dt.timedelta(days=offset) for offset in range(6, -1, -1)]
    daily_pushes = [
        {"day": day.strftime("%a").upper(), "date": day.isoformat(), "pushes": int(push_by_date[day.isoformat()])}
        for day in days
    ]

    snapshot = {
        "schema_version": 1,
        "username": USERNAME,
        "visibility": "public_only",
        "generated_at": now.isoformat(timespec="seconds").replace("+00:00", "Z"),
        "profile": {
            "followers": follower_metrics["followers"],
            "public_repositories": int(profile.get("public_repos", 0)),
            "following": follower_metrics["following"],
            "followers_status": follower_metrics["status"],
        },
        "owned_public_repository_totals": {
            "repositories_observed": len(repos),
            "stars": sum(int(repo.get("stargazers_count", 0) or 0) for repo in repos),
            "forks": sum(int(repo.get("forks_count", 0) or 0) for repo in repos),
            "pagination_capped": repos_capped,
        },
        "public_activity": {
            "events_observed_30d": len(parsed_events),
            "events_observed_7d": len(recent_7d),
            "pushes_observed_7d": len(pushes_7d),
            "event_timeline_capped_at_300": events_capped,
            "latest": {
                "type": latest_event.get("type", "None"),
                "label": event_label(latest_event.get("type", "")) if latest_event else "NO RECENT PUBLIC EVENT",
                "repository": latest_repo,
                "created_at": latest_created.isoformat(timespec="seconds").replace("+00:00", "Z") if latest_created else None,
                "relative": relative_time(latest_created, now),
            },
            "pushes_by_day_7d": daily_pushes,
        },
        "source": "GitHub REST API public profile, owned public repositories, and public user event timeline",
    }
    return snapshot


def metric_card(x: int, title: str, value: str, note: str) -> str:
    return f"""
    <g>
      <rect x="{x}" y="91" width="286" height="111" rx="13" fill="#111110" stroke="#77756F" stroke-opacity=".48"/>
      <path d="M{x+14} 92 H{x+272}" stroke="#F7F5F0" stroke-opacity=".22"/>
      <text x="{x+20}" y="119" fill="#A19F96" font-size="10" letter-spacing="2.4">{esc(title)}</text>
      <text x="{x+20}" y="164" fill="url(#silver)" font-family="Georgia,serif" font-size="38">{esc(value)}</text>
      <text x="{x+20}" y="185" fill="#77756F" font-size="9" letter-spacing="1.2">{esc(note)}</text>
    </g>"""


def render_svg(data: dict) -> str:
    generated = parse_time(data["generated_at"])
    now = generated or dt.datetime.now(UTC)
    profile = data["profile"]
    totals = data["owned_public_repository_totals"]
    activity = data["public_activity"]
    latest = activity["latest"]
    capped_note = " · 300-EVENT API LIMIT REACHED" if activity["event_timeline_capped_at_300"] else ""
    repo_note = " · REPO PAGE CAP" if totals["pagination_capped"] else ""
    follower_value = (
        f"{profile['followers']:,}"
        if profile["followers"] is not None
        else "HIDDEN"
    )
    follower_note = (
        "VERIFIED OWNER PROFILE"
        if profile.get("followers_status") == "verified_owner_token"
        else "PROFILE_GITHUB_TOKEN REQUIRED"
        if profile["followers"] is None
        else "PUBLIC PROFILE"
    )
    follower_description = (
        "Followers are verified through the owner-authenticated GitHub profile."
        if profile.get("followers_status") == "verified_owner_token"
        else "The follower total is hidden until PROFILE_GITHUB_TOKEN authenticates as the profile owner."
        if profile["followers"] is None
        else "Follower total is sourced from the public GitHub profile."
    )
    cards = "".join([
        metric_card(54, "FOLLOWERS", follower_value, follower_note),
        metric_card(366, "PUBLIC REPOSITORIES", f"{profile['public_repositories']:,}", "PROFILE COUNT"),
        metric_card(678, "REPOSITORY STARS", f"{totals['stars']:,}", "OWNED PUBLIC REPOSITORIES" + repo_note),
        metric_card(990, "REPOSITORY FORKS", f"{totals['forks']:,}", "OWNED PUBLIC REPOSITORIES"),
    ])

    chart = []
    values = [int(item["pushes"]) for item in activity["pushes_by_day_7d"]]
    maximum = max(values, default=0) or 1
    for index, item in enumerate(activity["pushes_by_day_7d"]):
        x = 113 + index * 78
        height = max(4, int(53 * item["pushes"] / maximum)) if item["pushes"] else 4
        y = 321 - height
        chart.append(
            f'<rect x="{x}" y="{y}" width="27" height="{height}" rx="4" fill="url(#silver)" opacity=".86">'
            f'<animate attributeName="opacity" values=".58;.98;.58" dur="4s" begin="-{index * 0.37}s" repeatCount="indefinite"/>'
            f'</rect>'
            f'<text x="{x+13}" y="340" text-anchor="middle" fill="#A19F96" font-size="8" letter-spacing=".8">{esc(item["day"])}</text>'
        )
    chart_svg = "\n".join(chart)
    latest_label = latest["label"]
    latest_repo = latest["repository"]
    latest_relative = latest["relative"]
    generated_label = now.strftime("%Y-%m-%d %H:%M:%S UTC")
    event_count_label = f"{activity['events_observed_30d']:,} EVENTS IN OBSERVED 30D WINDOW{capped_note}"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="380" viewBox="0 0 1400 380" role="img" aria-labelledby="title desc">
<title id="title">FLASH — Live GitHub Telemetry</title>
<desc id="desc">Automatically refreshed public GitHub profile metrics, public repository totals, seven-day push activity, and the latest public event. {esc(follower_description)} Last synchronized {esc(generated_label)}.</desc>
<style>
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation: none !important; transition: none !important; }}
  animate, animateTransform {{ display: none !important; }}
}}
</style>
<defs>
  <linearGradient id="background" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#080808"/><stop offset=".52" stop-color="#1B1B1A"/><stop offset="1" stop-color="#070707"/></linearGradient>
  <linearGradient id="silver" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7F5F0"/><stop offset=".48" stop-color="#C9C6BE"/><stop offset="1" stop-color="#77756F"/></linearGradient>
  <linearGradient id="rgbFlow" x1="0%" y1="0%" x2="100%" y2="0%">
    <stop offset="0%" stop-color="#ff647c"/><stop offset="16%" stop-color="#ffb86b"/>
    <stop offset="32%" stop-color="#f0e78a"/><stop offset="48%" stop-color="#8de0a7"/>
    <stop offset="64%" stop-color="#80d9e8"/><stop offset="80%" stop-color="#91a8ff"/>
    <stop offset="100%" stop-color="#d49aff"/>
  </linearGradient>
  <radialGradient id="aura"><stop offset="0" stop-color="#E7E4DC" stop-opacity=".13"/><stop offset="1" stop-color="#E7E4DC" stop-opacity="0"/></radialGradient>
  <filter id="blur"><feGaussianBlur stdDeviation="20"/></filter>
</defs>
<rect width="1400" height="380" rx="22" fill="url(#background)"/>
<rect x="1" y="1" width="1398" height="378" rx="21" fill="none" stroke="#A19F96" stroke-opacity=".27"/>
<rect x="2" y="2" width="1396" height="376" rx="20" fill="none" stroke="url(#rgbFlow)" stroke-width="1" opacity=".11"/>
<rect x="2" y="2" width="1396" height="376" rx="20" fill="none" stroke="url(#rgbFlow)" stroke-width="2" stroke-dasharray="180 420" opacity=".35">
<animate attributeName="stroke-dashoffset" values="0;-1600" dur="36s" repeatCount="indefinite"/>
<animate attributeName="opacity" values=".10;.38;.10" keyTimes="0;.5;1" keySplines="0.42 0 0.58 1;0.42 0 0.58 1" calcMode="spline" dur="20s" repeatCount="indefinite"/>
</rect>
<ellipse cx="700" cy="140" rx="580" ry="190" fill="url(#aura)" filter="url(#blur)"/>
<rect x="-320" y="0" width="190" height="380" fill="#F7F5F0" opacity=".025" transform="skewX(-18)">
  <animate attributeName="x" values="-320;1510" dur="22s" repeatCount="indefinite"/>
</rect>
<path d="M34 66 H1366 M34 355 H1366" stroke="#A19F96" stroke-opacity=".15"/>
<g font-family="Arial,Helvetica,sans-serif">
  <circle cx="64" cy="39" r="5" fill="#E7E4DC">
    <animate attributeName="opacity" values=".25;1;.25" dur="2.4s" repeatCount="indefinite"/>
    <animate attributeName="r" values="4;6;4" dur="2.4s" repeatCount="indefinite"/>
  </circle>
  <text x="82" y="43" fill="#E7E4DC" font-size="12" font-weight="bold" letter-spacing="3.2">LIVE SIGNAL / GITHUB TELEMETRY</text>
  <text x="1342" y="42" text-anchor="end" fill="#A19F96" font-size="9" letter-spacing="2">PUBLIC DATA ONLY · 30-MINUTE SYNC TARGET</text>
  {cards}
  <text x="62" y="238" fill="#E7E4DC" font-size="10" letter-spacing="2.2">7-DAY PUSH ACTIVITY</text>
  <text x="62" y="258" fill="#77756F" font-size="9" letter-spacing="1.3">{activity['pushes_observed_7d']:,} PUSH EVENTS · {activity['events_observed_7d']:,} PUBLIC EVENTS OBSERVED</text>
  <path d="M92 321 H660" stroke="#77756F" stroke-opacity=".42"/>
  {chart_svg}
  <path d="M728 228 V341" stroke="#77756F" stroke-opacity=".32"/>
  <text x="770" y="239" fill="#A19F96" font-size="9" letter-spacing="2.1">LATEST PUBLIC ACTIVITY</text>
  <text x="770" y="273" fill="url(#silver)" font-family="Georgia,serif" font-size="21">{esc(latest_label[:35])}</text>
  <text x="770" y="297" fill="#D0CDC5" font-size="12">{esc(latest_repo[:54])}</text>
  <text x="770" y="321" fill="#85827B" font-size="9" letter-spacing="1.4">{esc(latest_relative)} · {event_count_label}</text>
  <text x="62" y="369" fill="#77756F" font-size="8" letter-spacing="1.5">LAST SYNC: {esc(generated_label)} · SOURCE: GITHUB REST API · PUBLIC PROFILE / REPOSITORIES / EVENTS</text>
  <text x="1340" y="369" text-anchor="end" fill="#77756F" font-size="8" letter-spacing="1.5">FLASH / OBSIDIAN TELEMETRY</text>
</g>
</svg>'''


def main():
    if not USERNAME:
        raise SystemExit("GITHUB_USERNAME must not be empty.")
    data = build_snapshot()
    svg = render_svg(data)
    atomic_write(JSON_PATH, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    atomic_write(SVG_PATH, svg + "\n")
    print(
        "Telemetry updated: "
        f"{data['profile']['followers'] if data['profile']['followers'] is not None else 'follower count unavailable (set PROFILE_GITHUB_TOKEN)'} followers, "
        f"{data['profile']['public_repositories']} public repositories, "
        f"{data['public_activity']['pushes_observed_7d']} observed pushes in 7 days."
    )


if __name__ == "__main__":
    main()
