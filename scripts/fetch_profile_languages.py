#!/usr/bin/env python3
"""Aggregate language byte counts across a user's public, non-fork GitHub repositories.

Uses only the Python standard library. The GitHub Languages API reports byte
counts per repository; this module aggregates those exact counts and never
substitutes repository counts, commit counts, or guessed percentages.
"""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import json
import math
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Callable

API_ROOT = "https://api.github.com"
MAX_RESPONSE_BYTES = 5 * 1024 * 1024
LOGIN_RE = re.compile(r"[A-Za-z0-9-]{1,39}")
USER_AGENT = "FLASH-Repository-Language-Profile"


class _RejectRedirects(urllib.request.HTTPRedirectHandler):
    """Do not forward authenticated API requests to a redirect destination."""

    def redirect_request(self, request, file_pointer, code, message, headers, new_url):
        return None


_OPENER = urllib.request.build_opener(_RejectRedirects)


def _retry_delay(headers: Any, attempt: int) -> float:
    retry_after = headers.get("Retry-After") if headers is not None else None
    if retry_after:
        try:
            return min(60.0, max(1.0, float(retry_after)))
        except (TypeError, ValueError):
            pass
    reset = headers.get("X-RateLimit-Reset") if headers is not None else None
    remaining = headers.get("X-RateLimit-Remaining") if headers is not None else None
    if reset and remaining == "0":
        try:
            return min(180.0, max(1.0, float(reset) - time.time() + 1.0))
        except (TypeError, ValueError):
            pass
    return min(16.0, 2.0 ** attempt)


def request_json(url: str, token: str, opener: Any = None) -> Any:
    if not url.startswith(API_ROOT + "/"):
        raise ValueError("GitHub API request URL must remain on api.github.com.")
    if not isinstance(token, str) or not token or len(token) > 8192:
        raise ValueError("GITHUB_TOKEN is required for repository language aggregation.")
    if any(ord(char) < 32 or ord(char) == 127 for char in token):
        raise ValueError("GITHUB_TOKEN must not contain control characters.")

    request = urllib.request.Request(
        url,
        headers={
            "Authorization": "Bearer " + token,
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": USER_AGENT,
        },
        method="GET",
    )
    client = opener or _OPENER
    for attempt in range(5):
        try:
            with client.open(request, timeout=30) as response:
                body = response.read(MAX_RESPONSE_BYTES + 1)
                if len(body) > MAX_RESPONSE_BYTES:
                    raise RuntimeError(f"GitHub API response exceeded {MAX_RESPONSE_BYTES} bytes.")
                return json.loads(body.decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read(2048).decode("utf-8", errors="replace")
            if exc.code in (429, 500, 502, 503, 504) and attempt < 4:
                time.sleep(_retry_delay(exc.headers, attempt))
                continue
            if exc.code == 403 and exc.headers.get("X-RateLimit-Remaining") == "0" and attempt < 4:
                time.sleep(_retry_delay(exc.headers, attempt))
                continue
            if exc.code == 404:
                return None
            raise RuntimeError(f"GitHub API HTTP {exc.code} for {url}: {detail[:800]}") from None
        except urllib.error.URLError as exc:
            if attempt < 4:
                time.sleep(min(16.0, 2.0 ** attempt))
                continue
            raise RuntimeError(f"Could not reach GitHub API: {exc.reason}") from None
        except (TimeoutError, OSError) as exc:
            if attempt < 4:
                time.sleep(min(16.0, 2.0 ** attempt))
                continue
            raise RuntimeError(f"GitHub API request failed: {exc}") from None
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"GitHub API returned invalid JSON: {exc}") from None
    raise RuntimeError("GitHub API request exhausted its retry budget.")


def fetch_owned_public_repositories(
    username: str,
    token: str,
    requester: Callable[[str, str], Any] = request_json,
) -> list[dict[str, Any]]:
    if not isinstance(username, str) or not LOGIN_RE.fullmatch(username):
        raise ValueError("GitHub username must be a valid login.")
    repositories: list[dict[str, Any]] = []
    page = 1
    while True:
        query = urllib.parse.urlencode({
            "type": "owner",
            "sort": "updated",
            "direction": "desc",
            "per_page": 100,
            "page": page,
        })
        payload = requester(f"{API_ROOT}/users/{username}/repos?{query}", token)
        if payload is None:
            raise RuntimeError(f"GitHub returned no repository list for {username}.")
        if not isinstance(payload, list):
            raise ValueError("GitHub repository listing must be a JSON array.")
        for item in payload:
            if not isinstance(item, dict):
                raise ValueError("GitHub repository listing contains a malformed entry.")
            owner = item.get("owner")
            if not isinstance(owner, dict):
                raise ValueError("GitHub repository entry is missing its owner.")
            login = owner.get("login")
            full_name = item.get("full_name")
            name = item.get("name")
            if not isinstance(login, str) or not isinstance(full_name, str) or not isinstance(name, str):
                raise ValueError("GitHub repository entry has invalid owner or name fields.")
            if login.casefold() != username.casefold():
                continue
            if item.get("private") is not False or item.get("fork") is True:
                continue
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
                raise ValueError(f"Unsupported repository name returned by GitHub: {name!r}")
            if full_name.casefold() != f"{username}/{name}".casefold():
                raise ValueError("GitHub returned an inconsistent repository full_name.")
            repositories.append({"name": name, "full_name": full_name})
        if len(payload) < 100:
            break
        page += 1
        if page > 100:
            raise RuntimeError("Repository pagination exceeded the safety limit of 100 pages.")
    return repositories


def collect_language_stats(
    username: str,
    token: str,
    requester: Callable[[str, str], Any] = request_json,
    max_workers: int = 8,
) -> dict[str, Any]:
    repositories = fetch_owned_public_repositories(username, token, requester)
    totals: dict[str, int] = {}
    scanned = 0
    missing = 0

    def fetch_one(repository: dict[str, str]) -> tuple[str, Any]:
        encoded_owner = urllib.parse.quote(username, safe="-")
        encoded_name = urllib.parse.quote(repository["name"], safe="._-")
        url = f"{API_ROOT}/repos/{encoded_owner}/{encoded_name}/languages"
        return repository["full_name"], requester(url, token)

    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(16, max_workers))) as executor:
        futures = [executor.submit(fetch_one, repository) for repository in repositories]
        for future in concurrent.futures.as_completed(futures):
            full_name, payload = future.result()
            if payload is None:
                missing += 1
                continue
            if not isinstance(payload, dict):
                raise ValueError(f"GitHub language response for {full_name} is not an object.")
            for language, byte_count in payload.items():
                if not isinstance(language, str) or not language.strip():
                    raise ValueError(f"GitHub returned an invalid language name for {full_name}.")
                if type(byte_count) is not int or byte_count < 0:
                    raise ValueError(f"GitHub returned an invalid byte count for {full_name}/{language}.")
                if byte_count:
                    totals[language] = totals.get(language, 0) + byte_count
            scanned += 1

    total_bytes = sum(totals.values())
    if total_bytes <= 0:
        raise RuntimeError(
            f"No language bytes were returned for {username}; refusing to publish an empty profile."
        )
    languages = [
        {
            "name": name,
            "bytes": count,
            "sharePercent": round(count / total_bytes * 100.0, 4),
        }
        for name, count in sorted(totals.items(), key=lambda item: (-item[1], item[0].casefold()))
    ]
    if abs(sum(item["sharePercent"] for item in languages) - 100.0) > 0.02:
        raise ValueError("Aggregated language percentages do not sum to 100 percent.")

    return {
        "schemaVersion": 1,
        "source": "GitHub REST Languages API",
        "username": username,
        "updatedAt": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "repositoryPolicy": "public-owned-non-fork",
        "repositoriesDiscovered": len(repositories),
        "repositoriesScanned": scanned,
        "repositoriesMissingDuringScan": missing,
        "totalBytes": total_bytes,
        "languageCount": len(languages),
        "languages": languages,
    }


def validate_language_stats(payload: Any, username: str | None = None) -> dict[str, Any]:
    if not isinstance(payload, dict) or payload.get("schemaVersion") != 1:
        raise ValueError("Language statistics must use schemaVersion 1.")
    owner = payload.get("username")
    if not isinstance(owner, str) or not LOGIN_RE.fullmatch(owner):
        raise ValueError("Language statistics contain an invalid username.")
    if username is not None and owner.casefold() != username.casefold():
        raise ValueError("Language statistics owner does not match the requested profile.")
    if payload.get("source") != "GitHub REST Languages API":
        raise ValueError("Language statistics do not identify the GitHub Languages API as their source.")
    if payload.get("repositoryPolicy") != "public-owned-non-fork":
        raise ValueError("Language statistics use an unexpected repository inclusion policy.")
    timestamp = payload.get("updatedAt")
    if not isinstance(timestamp, str):
        raise ValueError("Language statistics are missing their UTC update timestamp.")
    try:
        parsed_timestamp = dt.datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("Language statistics have an invalid update timestamp.") from exc
    if parsed_timestamp.tzinfo is None:
        raise ValueError("Language statistics update timestamp must include a timezone.")
    languages = payload.get("languages")
    total = payload.get("totalBytes")
    if not isinstance(languages, list) or type(total) is not int or total <= 0:
        raise ValueError("Language statistics contain an invalid list or total byte count.")
    discovered = payload.get("repositoriesDiscovered")
    scanned = payload.get("repositoriesScanned")
    missing = payload.get("repositoriesMissingDuringScan")
    if any(type(value) is not int or value < 0 for value in (discovered, scanned, missing)):
        raise ValueError("Language statistics contain invalid repository scan counts.")
    if scanned + missing != discovered:
        raise ValueError("Repository scan counts do not reconcile with the discovered repository total.")
    seen: set[str] = set()
    summed = 0
    for item in languages:
        if not isinstance(item, dict):
            raise ValueError("Language statistics contain a malformed language entry.")
        name, byte_count = item.get("name"), item.get("bytes")
        if not isinstance(name, str) or not name.strip() or name.casefold() in seen:
            raise ValueError("Language statistics contain an empty or duplicate language name.")
        if type(byte_count) is not int or byte_count <= 0:
            raise ValueError(f"Language statistics contain an invalid byte count for {name}.")
        share = item.get("sharePercent")
        expected_share = byte_count / total * 100.0
        if isinstance(share, bool) or not isinstance(share, (int, float)):
            raise ValueError(f"Language statistics contain an invalid share percentage for {name}.")
        if not math.isfinite(float(share)) or abs(float(share) - expected_share) > 0.0051:
            raise ValueError(f"Language percentage does not reconcile with byte totals for {name}.")
        seen.add(name.casefold())
        summed += byte_count
    if summed != total:
        raise ValueError("Language byte counts do not sum to totalBytes.")
    if payload.get("languageCount") != len(languages):
        raise ValueError("Language count does not match the language list.")
    return payload

def write_json_atomic(output: Path, payload: dict[str, Any]) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp", dir=str(output.parent))
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, output)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description="Aggregate live language byte counts for a GitHub profile.")
    parser.add_argument("--username", default=os.environ.get("USERNAME") or os.environ.get("GITHUB_REPOSITORY_OWNER"))
    parser.add_argument("--output", type=Path, default=Path("data/profile-language-stats.json"))
    args = parser.parse_args()
    if not args.username:
        parser.error("Set USERNAME or GITHUB_REPOSITORY_OWNER.")
    try:
        token = os.environ.get("GITHUB_TOKEN", "")
        result = collect_language_stats(args.username, token)
        validate_language_stats(result, args.username)
        # Keep the last-change timestamp stable when measured data is unchanged.
        # This avoids needlessly committing and redeploying an identical profile every 15 minutes.
        if args.output.is_file():
            try:
                previous = json.loads(args.output.read_text(encoding="utf-8"))
                validate_language_stats(previous, args.username)
                same_measurements = (
                    previous.get("totalBytes") == result.get("totalBytes")
                    and previous.get("repositoriesDiscovered") == result.get("repositoriesDiscovered")
                    and previous.get("repositoriesScanned") == result.get("repositoriesScanned")
                    and previous.get("repositoriesMissingDuringScan") == result.get("repositoriesMissingDuringScan")
                    and [
                        (item.get("name"), item.get("bytes"))
                        for item in previous.get("languages", [])
                    ] == [
                        (item.get("name"), item.get("bytes"))
                        for item in result.get("languages", [])
                    ]
                )
                if same_measurements:
                    result["updatedAt"] = previous["updatedAt"]
            except (OSError, ValueError, json.JSONDecodeError):
                pass
        write_json_atomic(args.output, result)
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"Language profile refresh failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Aggregated {result['languageCount']} languages across "
        f"{result['repositoriesScanned']}/{result['repositoriesDiscovered']} public non-fork repositories "
        f"({result['totalBytes']} source bytes) for {args.username}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
