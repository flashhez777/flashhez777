from __future__ import annotations

import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from sync_github_activity import build_snapshot, normalize_event  # noqa: E402


class NormalizeEventTests(unittest.TestCase):
    def test_push_event_includes_commit_count_and_safe_repository_link(self) -> None:
        raw = {
            "id": "evt-1",
            "type": "PushEvent",
            "public": True,
            "created_at": "2026-12-22T10:00:00Z",
            "repo": {"name": "flashhez777/windows-tools"},
            "payload": {"size": 3, "ref": "refs/heads/main"},
        }

        event = normalize_event(raw)

        self.assertIsNotNone(event)
        assert event is not None
        self.assertEqual(event["kind"], "push")
        self.assertEqual(event["commit_count"], 3)
        self.assertIn("3 commits", event["summary"])
        self.assertEqual(event["url"], "https://github.com/flashhez777/windows-tools")

    def test_private_events_are_excluded_but_public_events_in_foreign_repos_are_tracked(self) -> None:
        private = {
            "id": "evt-private",
            "type": "PushEvent",
            "public": False,
            "created_at": "2026-12-22T10:00:00Z",
            "repo": {"name": "flashhez777/private-repo"},
            "payload": {"size": 1},
        }
        foreign_public = {
            **private,
            "id": "evt-foreign",
            "public": True,
            "repo": {"name": "upstream-owner/public-project"},
        }

        self.assertIsNone(normalize_event(private))
        event = normalize_event(foreign_public)
        self.assertIsNotNone(event)
        assert event is not None
        self.assertEqual(event["repository"], "upstream-owner/public-project")
        self.assertEqual(event["url"], "https://github.com/upstream-owner/public-project")

    def test_pull_request_link_is_only_kept_for_github(self) -> None:
        raw = {
            "id": "evt-pr",
            "type": "PullRequestEvent",
            "public": True,
            "created_at": "2026-12-22T10:00:00Z",
            "repo": {"name": "flashhez777/windows-tools"},
            "payload": {
                "action": "opened",
                "pull_request": {
                    "title": "Improve setup",
                    "html_url": "https://example.invalid/phishing",
                },
            },
        }

        event = normalize_event(raw)

        self.assertIsNotNone(event)
        assert event is not None
        self.assertEqual(event["kind"], "pull_request")
        self.assertEqual(event["url"], "https://github.com/flashhez777/windows-tools")


class SnapshotTests(unittest.TestCase):
    def test_snapshot_aggregates_public_metrics_and_fourteen_day_series(self) -> None:
        now = datetime(2026, 12, 22, 12, 0, tzinfo=timezone.utc)
        profile = {"public_repos": 12, "followers": 4, "following": 8}
        repos = [
            {"full_name": "flashhez777/windows-tools", "name": "windows-tools",
             "stargazers_count": 3, "forks_count": 2, "language": "PowerShell",
             "html_url": "https://github.com/flashhez777/windows-tools",
             "pushed_at": "2026-12-21T12:00:00Z"},
            {"full_name": "flashhez777/comfyui-latent-nodes", "name": "comfyui-latent-nodes",
             "stargazers_count": 5, "forks_count": 1, "language": "Python",
             "html_url": "https://github.com/flashhez777/comfyui-latent-nodes",
             "pushed_at": "2026-12-20T12:00:00Z"},
        ]
        raw_events = [
            {
                "id": "push-1", "type": "PushEvent", "public": True,
                "created_at": "2026-12-22T10:00:00Z",
                "repo": {"name": "flashhez777/windows-tools"},
                "payload": {"size": 2},
            },
            {
                "id": "pr-1", "type": "PullRequestEvent", "public": True,
                "created_at": "2026-12-20T08:00:00Z",
                "repo": {"name": "flashhez777/comfyui-latent-nodes"},
                "payload": {"action": "opened", "pull_request": {"title": "Node fix"}},
            },
        ]
        events = [event for event in (normalize_event(item) for item in raw_events) if event]

        snapshot = build_snapshot(profile, repos, events, now)

        self.assertEqual(snapshot["metrics"]["public_repositories"], 12)
        self.assertEqual(snapshot["metrics"]["followers"], 4)
        self.assertEqual(snapshot["metrics"]["stars"], 8)
        self.assertEqual(snapshot["metrics"]["forks"], 3)
        self.assertEqual(snapshot["metrics"]["commits_30d"], 2)
        self.assertEqual(snapshot["metrics"]["pull_requests_30d"], 1)
        self.assertEqual(len(snapshot["daily_activity"]), 14)
        self.assertEqual(sum(day["events"] for day in snapshot["daily_activity"]), 2)
        self.assertEqual(snapshot["top_repositories"][0]["name"], "comfyui-latent-nodes")
        self.assertEqual(snapshot["visibility"], "public_only")


if __name__ == "__main__":
    unittest.main()
