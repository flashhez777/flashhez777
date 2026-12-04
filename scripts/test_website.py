#!/usr/bin/env python3
"""Dependency-free checks for the FLASH Origin System static website."""
from __future__ import annotations

import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]


class SiteParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.references: list[str] = []
        self.inline_handlers: list[str] = []
        self.scripts: list[str] = []
        self.stylesheets: list[str] = []
        self.meta: dict[str, str] = {}
        self.title_text = ""
        self._in_title = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key.lower(): (value or "") for key, value in attrs}
        if values.get("id"):
            self.ids.append(values["id"])
        for key, value in attrs:
            lowered = key.lower()
            if lowered.startswith("on"):
                self.inline_handlers.append(lowered)
            if lowered in {"src", "href"} and value:
                self.references.append(value)
        if tag.lower() == "meta":
            key = values.get("name") or values.get("property")
            if key:
                self.meta[key.lower()] = values.get("content", "")
        if tag.lower() == "script" and values.get("src"):
            self.scripts.append(values["src"])
        if tag.lower() == "link" and values.get("rel") == "stylesheet":
            self.stylesheets.append(values.get("href", ""))
        if tag.lower() == "title":
            self._in_title = True

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self.title_text += data


class WebsiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.index_path = ROOT / "index.html"
        cls.html = cls.index_path.read_text(encoding="utf-8")
        cls.parser = SiteParser()
        cls.parser.feed(cls.html)

    def test_required_website_files_exist(self) -> None:
        required = (
            "index.html", "styles.css", "script.js", "favicon.svg",
            "site.webmanifest", "robots.txt", "404.html",
            ".github/workflows/orbiter-render.yml", ".github/workflows/orbiter-motion.yml", ".github/workflows/profile-3d.yml",
            "docs/WEBSITE.md", "data/live-telemetry.json",
            "assets/flash-fallen-hero.svg",
            "assets/flash-fallen-orbiter-reference.webp",
            "assets/flash-fallen-orbiter-4k.svg",
            "assets/flash-fallen-orbiter-4k.mp4",
            "assets/flash-fallen-orbiter-poster.webp",
            "assets/origin-system-motion.css", "assets/origin-system-motion.js",
            "assets/flash-fallen-hero.css", "assets/origin-orbiter-video.js", "package.json",
            "scripts/dev-server.mjs", "scripts/validate-site.mjs",
            "scripts/build-site.mjs", "scripts/node-site.test.mjs",
            "scripts/fetch_profile_languages.py", "scripts/render_profile_languages.py",
            "scripts/render_orbiter_scene.py", "scripts/render_orbiter_motion.py", "scripts/activate_orbiter_hero.py",
            "scripts/test_profile_languages.py", "scripts/test_orbiter_activation.py",
            "assets/flash-live-telemetry.svg",
            "profile-3d-contrib/profile-fallen-silver.svg",
            "profile-3d-contrib/profile-languages.svg",
        )
        for relative in required:
            with self.subTest(path=relative):
                self.assertTrue((ROOT / relative).is_file(), f"Missing site file: {relative}")

    def test_html_has_valid_title_viewport_and_accessible_primary_landmarks(self) -> None:
        self.assertTrue(self.parser.title_text.strip())
        self.assertIn("viewport", self.parser.meta)
        self.assertIn("description", self.parser.meta)
        self.assertRegex(self.html, r"<main\b")
        self.assertRegex(self.html, r"<header\b")
        self.assertRegex(self.html, r"<footer\b")
        self.assertIn('href="#main"', self.html)
        self.assertIn('aria-label="Primary navigation"', self.html)
        self.assertIn("default-src 'self'", self.html)
        self.assertIn("object-src 'none'", self.html)

    def test_document_ids_are_unique_and_local_references_exist(self) -> None:
        ids = self.parser.ids
        self.assertEqual(len(ids), len(set(ids)), "HTML IDs must be unique.")
        known = set(ids)
        for reference in self.parser.references:
            if reference.startswith("#"):
                self.assertIn(reference[1:], known, f"Missing in-page anchor: {reference}")
                continue
            if reference.startswith(("https://", "http://", "mailto:", "tel:", "data:")):
                continue
            parsed = urlsplit(reference)
            if parsed.path.startswith(("./", "../")):
                relative = parsed.path
                target = (ROOT / relative).resolve()
                self.assertTrue(target.is_relative_to(ROOT.resolve()), f"Path escapes site root: {reference}")
                if parsed.path.endswith("/assets/flash-fallen-orbiter-4k.mp4") and not target.is_file():
                    motion_workflow = (ROOT / ".github/workflows/orbiter-motion.yml").read_text(encoding="utf-8")
                    self.assertIn("render_orbiter_motion.py", motion_workflow)
                    continue
                self.assertTrue(target.is_file(), f"Missing local reference: {reference}")

    def test_site_loads_only_local_styles_and_scripts(self) -> None:
        self.assertEqual(self.parser.stylesheets, [
            "./styles.css", "./assets/flash-fallen-hero.css",
            "./assets/origin-system-theme.css", "./assets/warframe-orbiter-ui.css",
            "./assets/origin-system-motion.css",
        ])
        self.assertEqual(self.parser.scripts, [
            "./script.js", "./assets/origin-system-motion.js", "./assets/origin-orbiter-video.js"
        ])
        self.assertNotRegex(self.html, r"<script\b(?![^>]*\bsrc=)")
        self.assertNotRegex(self.html, r"<style\b")
        self.assertFalse(self.parser.inline_handlers, "Do not use inline event handlers.")


    def test_orbiter_hero_uses_the_4k_svg_video_player(self) -> None:
        self.assertIn('<iframe class="orbiter-svg-player" src="./assets/flash-fallen-orbiter-4k.svg"', self.html)
        self.assertIn('allow="autoplay; fullscreen"', self.html)
        self.assertIn('href="./assets/flash-fallen-orbiter-4k.svg"', self.html)
        self.assertIn('class="orbiter-render-cta"', self.html)
        svg = (ROOT / "assets/flash-fallen-orbiter-4k.svg").read_text(encoding="utf-8")
        self.assertIn('width="3840" height="2160"', svg)
        self.assertIn("<foreignObject", svg)
        self.assertIn("<xhtml:video", svg)
        self.assertIn("./flash-fallen-orbiter-4k.mp4", svg)
        self.assertIn("./flash-fallen-orbiter-poster.webp", svg)
        self.assertTrue((ROOT / "assets/flash-fallen-orbiter-4k.mp4").is_file())
        self.assertTrue((ROOT / "assets/flash-fallen-orbiter-poster.webp").is_file())
        workflow = (ROOT / ".github/workflows/orbiter-motion.yml").read_text(encoding="utf-8")
        renderer = (ROOT / "scripts/render_orbiter_motion.py").read_text(encoding="utf-8")
        self.assertIn("render_orbiter_motion.py", workflow)
        self.assertIn("flash-fallen-orbiter-4k.mp4", workflow)
        self.assertIn("3840", renderer)
        self.assertIn("FRAMES = 144", renderer)
        self.assertIn("libx264", renderer)

    def test_live_language_profile_and_15_minute_refresh_pipeline_are_present(self) -> None:
        workflow = (ROOT / ".github/workflows/profile-3d.yml").read_text(encoding="utf-8")
        self.assertIn('cron: "*/15 * * * *"', workflow)
        self.assertIn("fetch_profile_languages.py", workflow)
        self.assertIn("render_profile_languages.py", workflow)
        self.assertIn("--languages-json data/profile-language-stats.json", workflow)
        renderer = (ROOT / "scripts/render_profile_languages.py").read_text(encoding="utf-8")
        collector = (ROOT / "scripts/fetch_profile_languages.py").read_text(encoding="utf-8")
        self.assertIn("3840", renderer)
        self.assertIn("GitHub REST Languages API", collector)
        self.assertIn("public-owned-non-fork", collector)
        self.assertIn("profile-languages.svg", (ROOT / "scripts/build-site.mjs").read_text(encoding="utf-8"))
        self.assertIn("./profile-3d-contrib/profile-languages.svg", self.html)

    def test_4k_orbiter_video_is_reduced_motion_aware_and_built_with_blender(self) -> None:
        script = (ROOT / "assets/origin-orbiter-video.js").read_text(encoding="utf-8")
        self.assertIn("prefers-reduced-motion: reduce", script)
        self.assertIn("visibilitychange", script)
        self.assertIn("IntersectionObserver", script)
        self.assertIn("video.pause()", script)
        scene = (ROOT / "scripts/render_orbiter_scene.py").read_text(encoding="utf-8")
        workflow = (ROOT / ".github/workflows/orbiter-render.yml").read_text(encoding="utf-8")
        self.assertIn("3840", scene)
        self.assertIn("2160", scene)
        self.assertIn("pixel_aspect_x = 1.0", scene)
        self.assertIn('camera_data.sensor_fit = "HORIZONTAL"', scene)
        self.assertIn("taa_render_samples = 128", scene)
        self.assertIn("scene.frame_end = 144", scene)
        self.assertIn('constant_rate_factor = "HIGH"', scene)
        self.assertIn("video_bitrate = 32000", scene)
        self.assertIn("FFMPEG", scene)
        self.assertIn("blender --background", workflow)
        self.assertIn("flash-fallen-orbiter-4k.mp4", workflow)
        self.assertIn("flash-fallen-orbiter-poster.webp", workflow)
        self.assertIn("crf 16", workflow)
        self.assertIn("setsar=1", workflow)
        self.assertIn("nb_read_frames", workflow)
        self.assertIn('display_aspect_ratio": "16:9"', workflow)

    def test_no_javascript_urls_or_unsafe_inline_dom_injection(self) -> None:
        self.assertNotRegex(self.html.lower(), r"(?:href|src)\s*=\s*['\"]\s*javascript:")
        script = (ROOT / "script.js").read_text(encoding="utf-8")
        self.assertNotIn(".innerHTML", script)
        self.assertIn("textContent", script)
        self.assertIn("https://github.com/", script)
        self.assertNotIn(".style.setProperty", script)
        self.assertIn("classList.add(\"chart-bar-level-\" + heightLevel)", script)

    def test_site_css_is_responsive_and_respects_reduced_motion(self) -> None:
        css = (ROOT / "styles.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width: 980px)", css)
        self.assertIn("@media (max-width: 720px)", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertIn("--onyx: #040914", css)
        theme = (ROOT / "assets/origin-system-theme.css").read_text(encoding="utf-8")
        orbiter = (ROOT / "assets/warframe-orbiter-ui.css").read_text(encoding="utf-8")
        self.assertIn("--void-black:#040914", theme)
        self.assertIn("--wf-energy:#42CFEA", orbiter)
        self.assertIn("--wf-gold:#D5BB7A", orbiter)

    def test_origin_system_motion_is_adaptive_accessible_and_local(self) -> None:
        css = (ROOT / "assets/origin-system-motion.css").read_text(encoding="utf-8")
        script = (ROOT / "assets/origin-system-motion.js").read_text(encoding="utf-8")
        self.assertIn("@keyframes origin-nebula-drift", css)
        self.assertIn("@keyframes origin-hero-float", css)
        self.assertIn("@media (prefers-reduced-motion: reduce)", css)
        self.assertIn("IntersectionObserver", script)
        self.assertIn("visibilitychange", script)
        self.assertIn("deviceMemory", script)
        self.assertIn("saveData", script)
        self.assertIn("requestAnimationFrame", script)
        self.assertNotIn(".innerHTML", script)
        self.assertNotIn(".style.setProperty", script)
        self.assertIn("./assets/origin-system-motion.css", self.html)
        self.assertIn("./assets/origin-system-motion.js", self.html)

    def test_telemetry_snapshot_is_loaded_from_checked_in_public_json(self) -> None:
        script = (ROOT / "script.js").read_text(encoding="utf-8")
        self.assertIn('fetch("./data/live-telemetry.json"', script)
        self.assertIn("pushes_by_day_7d", (ROOT / "data/live-telemetry.json").read_text(encoding="utf-8"))
        self.assertIn("SNAPSHOT DATA", self.html)
        self.assertIn('data-metric="pushes">—</span> <small>push events</small>', self.html)
        self.assertIn('data-metric="events7">—</span> public events', self.html)

    def test_node_toolchain_is_dependency_free_and_in_pages_workflow(self) -> None:
        package = __import__("json").loads((ROOT / "package.json").read_text(encoding="utf-8"))
        self.assertGreaterEqual(int(package["engines"]["node"].replace(">=", "")), 22)
        for command in ("dev", "validate", "test", "build", "check"):
            self.assertIn(command, package["scripts"])
        self.assertEqual(package.get("dependencies", {}), {})
        workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        self.assertIn("actions/setup-node@v6", workflow)
        self.assertIn("npm run validate", workflow)
        self.assertIn("npm test", workflow)
        self.assertIn("npm run build", workflow)
        self.assertIn("node --check scripts/dev-server.mjs", workflow)

    def test_pages_workflow_stages_only_the_static_website(self) -> None:
        workflow = (ROOT / ".github/workflows/pages.yml").read_text(encoding="utf-8")
        self.assertIn("actions/configure-pages@v5", workflow)
        self.assertIn("actions/upload-pages-artifact@v4", workflow)
        self.assertIn("actions/deploy-pages@v4", workflow)
        self.assertIn("path: _site", workflow)
        self.assertIn("worker/.wrangler", (ROOT / "docs/WEBSITE.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
