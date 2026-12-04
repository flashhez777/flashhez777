from __future__ import annotations

import copy
import datetime as dt
import json
import tempfile
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from fetch_profile_languages import collect_language_stats, validate_language_stats
from render_profile_languages import build_svg, load_palette
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
Q = lambda name: f"{{{SVG_NS}}}{name}"


def fake_request(url: str, token: str):
    if not token:
        raise ValueError("token missing")
    parsed = urlparse(url)
    if parsed.path == "/users/flashhez777/repos":
        query = parse_qs(parsed.query)
        if query.get("page") == ["1"]:
            return [
                {"name": "alpha", "full_name": "flashhez777/alpha", "owner": {"login": "flashhez777"}, "private": False, "fork": False},
                {"name": "beta", "full_name": "flashhez777/beta", "owner": {"login": "flashhez777"}, "private": False, "fork": False},
                {"name": "forked", "full_name": "flashhez777/forked", "owner": {"login": "flashhez777"}, "private": False, "fork": True},
                {"name": "private", "full_name": "flashhez777/private", "owner": {"login": "flashhez777"}, "private": True, "fork": False},
                {"name": "someone", "full_name": "other/someone", "owner": {"login": "other"}, "private": False, "fork": False},
            ]
        return []
    if parsed.path == "/repos/flashhez777/alpha/languages":
        return {"Python": 2000, "C": 500}
    if parsed.path == "/repos/flashhez777/beta/languages":
        return {"JavaScript": 1000, "Python": 1000}
    raise AssertionError(f"Unexpected URL: {url}")


class ProfileLanguageTests(unittest.TestCase):
    def test_only_owned_public_non_fork_repositories_contribute(self):
        result = collect_language_stats("flashhez777", "test-token", fake_request)
        self.assertEqual(result["repositoriesDiscovered"], 2)
        self.assertEqual(result["repositoriesScanned"], 2)
        self.assertEqual(result["repositoryPolicy"], "public-owned-non-fork")
        self.assertEqual(result["totalBytes"], 4500)
        self.assertEqual(
            {item["name"]: item["bytes"] for item in result["languages"]},
            {"Python": 3000, "JavaScript": 1000, "C": 500},
        )
        self.assertAlmostEqual(sum(item["sharePercent"] for item in result["languages"]), 100.0, places=2)

    def test_stats_reject_owner_mismatch_and_byte_total_mismatch(self):
        good = collect_language_stats("flashhez777", "test-token", fake_request)
        wrong_owner = copy.deepcopy(good)
        wrong_owner["username"] = "other"
        with self.assertRaisesRegex(ValueError, "owner does not match"):
            validate_language_stats(wrong_owner, "flashhez777")
        wrong_total = copy.deepcopy(good)
        wrong_total["totalBytes"] += 1
        with self.assertRaisesRegex(ValueError, "do not sum"):
            validate_language_stats(wrong_total, "flashhez777")

    def test_language_svg_has_4k_dimensions_and_exact_source_metadata(self):
        stats = collect_language_stats("flashhez777", "test-token", fake_request)
        root = ET.fromstring(build_svg(stats, {}))
        self.assertEqual(root.get("width"), "3840")
        self.assertEqual(root.get("height"), "2160")
        self.assertEqual(root.get("viewBox"), "0 0 1920 1080")
        self.assertEqual(root.get("data-flash-profile"), "live-language-profile-v1")
        self.assertIn("prefers-reduced-motion:reduce", root.find(Q("style")).text)
        metadata = json.loads(root.find(Q("metadata")).text)
        self.assertEqual(metadata["totalBytes"], 4500)
        self.assertEqual(metadata["languageCount"], 3)
        self.assertEqual(metadata["repositoriesScanned"], 2)
        self.assertEqual(metadata["source"], "GitHub REST Languages API")

    def test_language_names_and_counts_are_embedded_in_visible_chart(self):
        stats = collect_language_stats("flashhez777", "test-token", fake_request)
        root = ET.fromstring(build_svg(stats, {}))
        text = [node.text for node in root.iter(Q("text")) if node.text]
        for name in ("Python", "JavaScript", "C"):
            self.assertIn(name, text)
        self.assertIn("LANGUAGES", text)

    def test_palette_loader_accepts_only_hex_colors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "colors.json"
            path.write_text(json.dumps({
                "Python": "#3572A5",
                "Unsafe": "url(javascript:alert(1))",
            }), encoding="utf-8")
            self.assertEqual(load_palette(path), {"python": "#3572A5"})

    def test_invalid_repo_login_fails_before_network(self):
        with self.assertRaisesRegex(ValueError, "valid login"):
            collect_language_stats("../not-a-user", "token", fake_request)


if __name__ == "__main__":
    unittest.main()
