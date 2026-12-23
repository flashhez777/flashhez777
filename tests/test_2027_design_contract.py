from __future__ import annotations

import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class IdCollector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.ids: list[str] = []
        self.targets: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        if values.get("id"):
            self.ids.append(values["id"])
        if tag == "a" and values.get("href", "").startswith("#"):
            self.targets.append(values["href"][1:])


class ModernDesignContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.home = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.codex = (ROOT / "dossier" / "index.html").read_text(encoding="utf-8")
        cls.css = (ROOT / "assets" / "site.css").read_text(encoding="utf-8")
        cls.js = (ROOT / "assets" / "site.js").read_text(encoding="utf-8")
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_homepage_uses_editorial_hero_and_compact_primary_navigation(self) -> None:
        self.assertIn('class="hero-layout"', self.home)
        self.assertIn('class="hero-identity-card"', self.home)
        self.assertIn('FIELD NOTES / 2027', self.home)
        nav = self.home.split('<nav class="primary-nav"', 1)[1].split("</nav>", 1)[0]
        self.assertLessEqual(nav.count("<a "), 7)

    def test_home_and_codex_share_the_modern_type_and_design_system(self) -> None:
        self.assertIn("family=Space+Grotesk", self.home)
        self.assertIn("family=Space+Grotesk", self.codex)
        self.assertIn("--font-display:", self.css)
        self.assertIn("--gutter:", self.css)
        self.assertIn("@container", self.css)
        self.assertIn(".site-codex", self.css)

    def test_mobile_navigation_is_keyboard_dismissible(self) -> None:
        self.assertIn("event.key === 'Escape'", self.js)
        self.assertIn("aria-expanded", self.js)
        self.assertIn("prefers-reduced-motion", self.css)

    def test_ambient_animation_is_throttled_and_pauses_when_not_visible(self) -> None:
        self.assertIn("frameInterval = 1000 / 30", self.js)
        self.assertIn("document.hidden", self.js)
        self.assertIn("visibilitychange", self.js)


    def test_entire_site_uses_a_light_only_theme(self) -> None:
        for name, source in (("home", self.home), ("codex", self.codex)):
            self.assertIn('<meta name="color-scheme" content="light">', source, name)
            self.assertIn('<meta name="theme-color" content="#f7f7f5">', source, name)
            self.assertNotIn('<meta name="color-scheme" content="dark">', source, name)
        self.assertIn("color-scheme:light;", self.css)
        self.assertIn("--void:#f7f7f5;", self.css)
        manifest = (ROOT / "site.webmanifest").read_text(encoding="utf-8")
        self.assertIn('"background_color": "#f7f7f5"', manifest)

    def test_motion_system_is_layered_and_respects_accessibility(self) -> None:
        for animation in ("porcelainDrift", "heroLight", "featherFloat", "cardFloat", "feedArrival"):
            self.assertIn(f"@keyframes {animation}", self.css)
        self.assertIn("ambientRegion", self.js)
        self.assertIn("prefers-reduced-motion", self.css)
        self.assertIn("frameInterval = 1000 / 30", self.js)

    def test_touch_controls_have_comfortable_minimum_size(self) -> None:
        self.assertIn("min-height:44px", self.css)
        self.assertIn("@media(hover:hover)", self.css)

    def test_both_documents_keep_valid_local_fragment_targets(self) -> None:
        for name, source in (("home", self.home), ("codex", self.codex)):
            parser = IdCollector()
            parser.feed(source)
            self.assertEqual(len(parser.ids), len(set(parser.ids)), f"{name} has duplicate IDs")
            missing = sorted(set(parser.targets) - set(parser.ids))
            self.assertEqual(missing, [], f"{name} has missing fragment targets")

    def test_profile_readme_links_to_the_redesigned_site_and_preserves_100_chapters(self) -> None:
        self.assertIn("https://flashhez777.github.io/flashhez777/", self.readme)
        self.assertIn("## Chapter 100", self.readme)
        self.assertIn("https://flashhez777.github.io/flashhez777/#activity", self.readme)
        self.assertIn("PORCELAIN / PAPER / SILVER / GRAPHITE / INK / WHITE", self.readme)


if __name__ == "__main__":
    unittest.main()
