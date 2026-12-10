"""Unit tests for the profile repository synchronizer."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from update_profile_readme import (
    END_MARKER,
    START_MARKER,
    render_recent_repository_tabs,
    select_recent_public_repositories,
    update_readme_content,
)


def repo(repository_name: str, created: str, **overrides):
    value = {
        "name": repository_name,
        "full_name": f"flashhez777/{repository_name}",
        "owner": {"login": "flashhez777"},
        "private": False,
        "html_url": f"https://github.com/flashhez777/{repository_name}",
        "created_at": created,
        "description": f"{repository_name} project description",
        "language": "Python",
    }
    value.update(overrides)
    return value


class SelectRecentRepositoriesTests(unittest.TestCase):
    def test_selects_newest_public_owned_repositories(self):
        items = [
            repo("older", "2026-01-01T00:00:00Z"),
            repo("newest", "2026-12-10T00:00:00Z"),
            repo("middle", "2026-06-01T00:00:00Z"),
        ]

        selected = select_recent_public_repositories(items, limit=2)

        self.assertEqual([item["name"] for item in selected], ["newest", "middle"])

    def test_excludes_private_foreign_and_profile_repositories(self):
        items = [
            repo("private", "2026-12-10T00:00:00Z", private=True),
            repo("foreign", "2026-12-09T00:00:00Z", owner={"login": "someone-else"}),
            repo("flashhez777", "2026-12-08T00:00:00Z", full_name="flashhez777/flashhez777"),
            repo("public", "2026-12-07T00:00:00Z"),
        ]

        selected = select_recent_public_repositories(items)

        self.assertEqual([item["name"] for item in selected], ["public"])

    def test_rejects_non_github_urls(self):
        items = [
            repo("unsafe", "2026-12-10T00:00:00Z", html_url="https://example.com/flashhez777/unsafe"),
        ]

        self.assertEqual(select_recent_public_repositories(items), [])

    def test_limit_must_be_positive(self):
        with self.assertRaises(ValueError):
            select_recent_public_repositories([], limit=0)


class RenderRepositoryTabsTests(unittest.TestCase):
    def test_renders_latest_tab_and_repository_links(self):
        items = [
            repo("newest", "2026-12-10T00:00:00Z"),
            repo("older", "2026-06-01T00:00:00Z"),
        ]

        rendered = render_recent_repository_tabs(items)

        self.assertIn("LATEST", rendered)
        self.assertIn("RECENT 02", rendered)
        self.assertIn("newest", rendered)
        self.assertIn("https://github.com/flashhez777/older", rendered)
        self.assertEqual(rendered.count("<td"), 2)
        self.assertIn('<table width="100%">', rendered)
        self.assertIn('width="50%"', rendered)

    def test_single_repository_tab_uses_full_row_width(self):
        rendered = render_recent_repository_tabs([
            repo("only-repo", "2026-12-10T00:00:00Z")
        ])

        self.assertIn('<table width="100%">', rendered)
        self.assertIn('width="100%"', rendered)

    def test_repository_title_uses_decorative_verified_badge_not_arrow(self):
        rendered = render_recent_repository_tabs([
            repo("sample-repo", "2026-12-10T00:00:00Z")
        ])

        self.assertIn("repository-verified-style.svg", rendered)
        self.assertIn('alt="Decorative verification-style badge"', rendered)
        self.assertNotIn("↗", rendered)
        self.assertIn("OPEN REPOSITORY", rendered)

    def test_escapes_repository_text_and_urls(self):
        item = repo(
            "sample-repo",
            "2026-12-10T00:00:00Z",
            name="<script>",
            html_url="https://github.com/flashhez777/<script>",
        )

        rendered = render_recent_repository_tabs([item])

        self.assertNotIn("<script>", rendered)
        self.assertIn("&lt;script&gt;", rendered)

    def test_empty_list_has_a_fallback(self):
        self.assertIn("NO PUBLIC REPOSITORIES FOUND", render_recent_repository_tabs([]))

    def test_description_and_language_changes_do_not_change_tabs(self):
        original = repo(
            "sample-repo",
            "2026-12-10T00:00:00Z",
            description="Original description",
            language="Python",
        )
        metadata_updated = repo(
            "sample-repo",
            "2026-12-10T00:00:00Z",
            description="Edited description",
            language="Rust",
        )

        self.assertEqual(
            render_recent_repository_tabs([original]),
            render_recent_repository_tabs([metadata_updated]),
        )


class UpdateReadmeTests(unittest.TestCase):
    def test_replaces_only_the_marked_generated_block(self):
        readme = (
            "# Profile\n\n"
            + START_MARKER
            + "\nold tabs\n"
            + END_MARKER
            + "\n\n## Footer\nKeep this.\n"
        )
        updated = update_readme_content(readme, [repo("newest", "2026-12-10T00:00:00Z")])

        self.assertIn("## Footer\nKeep this.", updated)
        self.assertNotIn("old tabs", updated)
        self.assertIn("newest", updated)

    def test_requires_exactly_one_marker_pair(self):
        with self.assertRaises(ValueError):
            update_readme_content("# Missing markers", [])


if __name__ == "__main__":
    unittest.main()
