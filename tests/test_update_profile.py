import datetime as dt
import unittest

from tools.update_profile import (
    ProfileRefreshError,
    render_managed_section,
    replace_managed_section,
    select_public_repositories,
    validate_updates,
    START_MARKER,
    END_MARKER,
)


class ProfileUpdateTests(unittest.TestCase):
    def test_only_public_non_profile_repositories_are_listed(self):
        data = [
            {"full_name": "flashhez777/tool", "name": "tool", "visibility": "public", "pushed_at": "2026-12-19T10:00:00Z"},
            {"full_name": "flashhez777/secret", "name": "secret", "visibility": "private"},
            {"full_name": "flashhez777/flashhez777", "name": "flashhez777", "visibility": "public"},
            {"full_name": "flashhez777/older", "name": "older", "visibility": "public", "pushed_at": "2026-12-01T10:00:00Z"},
            {"full_name": "flashhez777/windows-tools", "name": "windows-tools", "visibility": "public"},
            {"full_name": "flashhez777/WinRing0", "name": "WinRing0", "visibility": "public"},
            {"full_name": "flashhez777/linux-shell-lab", "name": "linux-shell-lab", "visibility": "public", "pushed_at": "2026-12-15T10:00:00Z"},
        ]
        result = select_public_repositories(data)
        self.assertEqual(
            [item["full_name"] for item in result],
            ["flashhez777/tool", "flashhez777/linux-shell-lab", "flashhez777/older"],
        )

    def test_non_linux_repositories_are_excluded_from_linux_profile(self):
        repos = [
            {"full_name": "flashhez777/windows-tools", "name": "windows-tools", "visibility": "public"},
            {"full_name": "flashhez777/ThreadTool", "name": "ThreadTool", "visibility": "public"},
            {"full_name": "flashhez777/win-helper", "name": "win-helper", "visibility": "public", "description": "Windows administration utilities"},
            {"full_name": "flashhez777/kali-shell", "name": "kali-shell", "visibility": "public"},
        ]
        selected = select_public_repositories(repos)
        self.assertEqual([item["full_name"] for item in selected], ["flashhez777/kali-shell"])

    def test_research_entries_are_validated_and_sorted_newest_first(self):
        entries = validate_updates({"schema_version": 1, "entries": [
            {"id": "old", "date": "2026-01-01", "kind": "research", "area": "AI", "title": "Old", "summary": "Older note", "source_url": "https://example.com/old"},
            {"id": "new", "date": "2026-02-01", "kind": "discovery", "area": "Systems", "title": "New", "summary": "Newer note", "source_url": "https://example.com/new"},
        ]})
        self.assertEqual([item["id"] for item in entries], ["new", "old"])

    def test_research_entry_rejects_non_https_source(self):
        with self.assertRaises(ProfileRefreshError):
            validate_updates({"schema_version": 1, "entries": [
                {"id": "bad", "date": "2026-01-01", "kind": "research", "area": "AI", "title": "Bad", "summary": "No HTTPS", "source_url": "http://example.com"}
            ]})

    def test_readme_update_replaces_only_managed_region(self):
        readme = f"# FLASH\n\nBefore\n{START_MARKER}\nold content\n{END_MARKER}\n\nAfter\n"
        updated = replace_managed_section(readme, "new generated content")
        self.assertIn("Before", updated)
        self.assertIn("After", updated)
        self.assertIn("new generated content", updated)
        self.assertNotIn("old content", updated)

    def test_readme_update_rejects_missing_or_duplicate_markers(self):
        with self.assertRaises(ProfileRefreshError):
            replace_managed_section("# no managed region", "generated")
        duplicate = f"{START_MARKER}{START_MARKER}{END_MARKER}"
        with self.assertRaises(ProfileRefreshError):
            replace_managed_section(duplicate, "generated")

    def test_generated_section_escapes_untrusted_repository_descriptions(self):
        repos = [{
            "full_name": "flashhez777/sample", "name": "sample", "url": "https://github.com/flashhez777/sample",
            "description": "Project\n\n# Injected heading [click](https://evil.example)", "language": "Python",
            "pushed_at": "2026-12-19T10:00:00Z", "stars": 0, "archived": False,
        }]
        rendered = render_managed_section(repos, [])
        self.assertNotIn("\n# Injected heading", rendered)
        self.assertIn(r"\[click\]", rendered)

    def test_generated_section_contains_project_and_research_data(self):
        repos = [{
            "full_name": "flashhez777/sample", "name": "sample", "url": "https://github.com/flashhez777/sample",
            "description": "A sample project", "language": "Python", "pushed_at": "2026-12-19T10:00:00Z",
            "stars": 2, "archived": False,
        }]
        updates = [{
            "id": "r1", "date": "2026-12-19", "kind": "research", "area": "AI",
            "title": "Inference notes", "summary": "A public summary", "source_url": "https://example.com/research",
        }]
        rendered = render_managed_section(repos, updates, generated_at=dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc))
        self.assertIn("sample", rendered)
        self.assertIn("Inference notes", rendered)
        self.assertIn("2026-12-20 00:00 UTC", rendered)




    def test_generated_repository_links_render_as_badge_tabs(self):
        repos = [{
            "full_name": "flashhez777/sample", "name": "sample", "url": "https://github.com/flashhez777/sample",
            "description": "A sample project", "language": "Python", "pushed_at": "2026-12-19T10:00:00Z",
            "stars": 2, "archived": False,
        }]
        rendered = render_managed_section(repos, [])
        self.assertIn('img.shields.io/badge/OPEN-REPOSITORY', rendered)
        self.assertIn('alt="Open sample repository"', rendered)
        self.assertNotIn("- [sample](https://github.com/flashhez777/sample)", rendered)

if __name__ == "__main__":
    unittest.main()
