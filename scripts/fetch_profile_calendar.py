#!/usr/bin/env python3
"""Fetch the authoritative daily contribution calendar from GitHub GraphQL.

Uses only the Python standard library. The export preserves exact day counts and
levels from GraphQL; it deliberately does not invent per-event clock times.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

GRAPHQL_URL = "https://api.github.com/graphql"
PERIOD_RE = re.compile(r"(\d{4}-\d{2}-\d{2})\s*/\s*(\d{4}-\d{2}-\d{2})")
SVG_NS = "{http://www.w3.org/2000/svg}"
MAX_GRAPHQL_RESPONSE_BYTES = 2 * 1024 * 1024


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    """The GraphQL bearer token is valid only for api.github.com."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


_GRAPHQL_OPENER = urllib.request.build_opener(_RejectRedirects)

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            contributionCount
            contributionLevel
            date
          }
        }
      }
    }
  }
}
"""


def extract_svg_period(svg_path: Path) -> tuple[dt.date, dt.date]:
    """Read the exact date range from the SVG produced by the upstream generator."""
    if not svg_path.is_file():
        raise FileNotFoundError(f"Generated contribution SVG not found: {svg_path}")
    root = ET.parse(svg_path).getroot()
    for node in root.iter(f"{SVG_NS}text"):
        match = PERIOD_RE.search("".join(node.itertext()).strip())
        if match:
            start = dt.date.fromisoformat(match.group(1))
            end = dt.date.fromisoformat(match.group(2))
            if end < start:
                raise ValueError("Generated SVG period ends before it starts.")
            return start, end
    raise ValueError("Could not read the generated SVG's ISO contribution period.")


def parse_graphql_calendar(
    payload: dict[str, Any],
    username: str,
    expected_start: dt.date | None = None,
    expected_end: dt.date | None = None,
) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise ValueError("GitHub GraphQL response is not a JSON object.")
    errors = payload.get("errors")
    if errors:
        messages = [
            str(item.get("message", "Unknown GraphQL error"))
            for item in errors
            if isinstance(item, dict)
        ]
        raise RuntimeError("GitHub GraphQL returned errors: " + "; ".join(messages))
    try:
        calendar = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        weeks = calendar["weeks"]
        total = calendar["totalContributions"]
    except (KeyError, TypeError) as exc:
        raise ValueError("GitHub GraphQL response is missing contribution-calendar fields.") from exc

    if type(total) is not int or total < 0 or not isinstance(weeks, list):
        raise ValueError("GitHub GraphQL contribution calendar has invalid totals or weeks.")

    levels = {"NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"}
    days: list[dict[str, Any]] = []
    seen: set[str] = set()
    for week in weeks:
        if not isinstance(week, dict) or not isinstance(week.get("contributionDays"), list):
            raise ValueError("GitHub GraphQL contribution week is malformed.")
        for item in week["contributionDays"]:
            if not isinstance(item, dict):
                raise ValueError("GitHub GraphQL contribution day is malformed.")
            raw_date = item.get("date")
            count = item.get("contributionCount")
            level = item.get("contributionLevel")
            if not isinstance(raw_date, str):
                raise ValueError("GitHub GraphQL contribution day has no ISO date.")
            day = dt.date.fromisoformat(raw_date[:10])
            iso_date = day.isoformat()
            if iso_date in seen:
                raise ValueError(f"GitHub GraphQL returned a duplicate date: {iso_date}")
            if type(count) is not int or count < 0:
                raise ValueError(f"GitHub GraphQL returned an invalid count for {iso_date}.")
            if level not in levels:
                raise ValueError(f"GitHub GraphQL returned an invalid level for {iso_date}.")
            seen.add(iso_date)
            days.append(
                {
                    "date": iso_date,
                    "contributionCount": count,
                    "contributionLevel": level,
                }
            )

    if not days:
        raise ValueError("GitHub GraphQL returned an empty contribution calendar.")
    dates = [dt.date.fromisoformat(item["date"]) for item in days]
    if dates != sorted(dates):
        raise ValueError("GitHub GraphQL contribution days are not in chronological order.")
    if expected_start is not None or expected_end is not None:
        if expected_start is None or expected_end is None:
            raise ValueError("Both expected SVG period boundaries must be supplied.")
        expected_dates = [
            expected_start + dt.timedelta(days=index)
            for index in range((expected_end - expected_start).days + 1)
        ]
        if dates != expected_dates:
            raise ValueError(
                "GitHub GraphQL date range does not match the generated SVG period exactly."
            )
    if sum(item["contributionCount"] for item in days) != total:
        raise ValueError("GitHub GraphQL daily counts do not sum to totalContributions.")
    if not re.fullmatch(r"[A-Za-z0-9-]+", username):
        raise ValueError("GitHub username contains unsupported characters.")

    return {
        "schemaVersion": 1,
        "source": "GitHub GraphQL ContributionCalendar",
        "username": username,
        "dateStart": days[0]["date"],
        "dateEnd": days[-1]["date"],
        "timezone": "UTC",
        "timePrecision": "date-only",
        "totalContributions": total,
        "days": days,
    }


def fetch_calendar(
    token: str,
    username: str,
    start_date: dt.date,
    end_date: dt.date,
) -> dict[str, Any]:
    if not isinstance(token, str) or not token or len(token) > 8192 or any(ord(char) < 32 or ord(char) == 127 for char in token):
        raise ValueError("GITHUB_TOKEN is required and must not contain control characters or exceed 8192 characters.")
    if not isinstance(username, str) or not re.fullmatch(r"[A-Za-z0-9-]{1,39}", username):
        raise ValueError("GitHub username must be a valid login.")
    if not isinstance(start_date, dt.date) or not isinstance(end_date, dt.date):
        raise ValueError("Contribution calendar boundaries must be date values.")
    if end_date < start_date:
        raise ValueError("Contribution calendar end date is before its start date.")
    variables = {
        "login": username,
        "from": f"{start_date.isoformat()}T00:00:00Z",
        "to": f"{end_date.isoformat()}T23:59:59Z",
    }
    request_body = json.dumps(
        {"query": QUERY, "variables": variables}
    ).encode("utf-8")
    request = urllib.request.Request(
        GRAPHQL_URL,
        data=request_body,
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "Content-Type": "application/json",
            "User-Agent": "FLASH-Fallen-Silver-SVG-Engine",
        },
        method="POST",
    )
    try:
        with _GRAPHQL_OPENER.open(request, timeout=30) as response:
            body = response.read(MAX_GRAPHQL_RESPONSE_BYTES + 1)
            if len(body) > MAX_GRAPHQL_RESPONSE_BYTES:
                raise RuntimeError(
                    f"GitHub GraphQL response exceeded {MAX_GRAPHQL_RESPONSE_BYTES} bytes."
                )
            payload = json.loads(body.decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read(2048).decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {detail[:1000]}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach GitHub GraphQL: {exc.reason}") from None
    except (TimeoutError, OSError) as exc:
        raise RuntimeError(f"GitHub GraphQL request failed: {exc}") from None
    return parse_graphql_calendar(payload, username, start_date, end_date)


def write_json_atomic(output: Path, payload: dict[str, Any]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=f".{output.name}.",
        suffix=".tmp",
        dir=str(output.parent),
    )
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, output)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        finally:
            raise


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Export exact daily GitHub contribution counts for the FLASH SVG engine."
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("USERNAME") or os.environ.get("GITHUB_REPOSITORY_OWNER"),
        help="GitHub profile owner.",
    )
    parser.add_argument(
        "--svg",
        type=Path,
        default=Path("profile-3d-contrib/profile-fallen-silver.svg"),
        help="Generated upstream SVG whose exact date range must be fetched.",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("/tmp/flash-contribution-calendar.json"),
        help="Output JSON file (default: /tmp/flash-contribution-calendar.json).",
    )
    args = parser.parse_args()
    token = os.environ.get("GITHUB_TOKEN", "")
    if not args.username:
        parser.error("Set USERNAME or GITHUB_REPOSITORY_OWNER.")
    try:
        start_date, end_date = extract_svg_period(args.svg)
        payload = fetch_calendar(token, args.username, start_date, end_date)
        write_json_atomic(args.output, payload)
    except (ValueError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"Contribution calendar export failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Exported {len(payload['days'])} exact UTC contribution days "
        f"({payload['totalContributions']} contributions) for {args.username} "
        f"to {args.output}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
