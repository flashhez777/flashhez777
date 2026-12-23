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
        self.assertIn('class="mr-desktop reveal" id="terminal"', self.home)
        self.assertIn('KALI DESKTOP / 2027', self.home)
        nav = self.home.split('<nav class="primary-nav"', 1)[1].split("</nav>", 1)[0]
        self.assertLessEqual(nav.count("<a "), 9)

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


    def test_entire_site_uses_the_dark_kali_terminal_theme(self) -> None:
        for name, source in (("home", self.home), ("codex", self.codex)):
            self.assertIn('<meta name="color-scheme" content="dark">', source, name)
            self.assertIn('<meta name="theme-color" content="#080b10">', source, name)
            self.assertIn('mr-robot-kali-theme', source, name)
            self.assertNotIn('<meta name="color-scheme" content="light">', source, name)
        self.assertIn("color-scheme:dark;", self.css)
        self.assertIn("--void:#07090d;", self.css)
        manifest = (ROOT / "site.webmanifest").read_text(encoding="utf-8")
        self.assertIn('"background_color": "#080b10"', manifest)

    def test_motion_system_includes_terminal_boot_and_ambient_effects(self) -> None:
        for animation in ("kaliAmbient", "kaliHeroBreath", "terminalBoot", "desktopHover", "scanlineDrift"):
            self.assertIn(f"@keyframes {animation}", self.css)
        self.assertIn("ambientRegion", self.js)
        self.assertIn("prefers-reduced-motion", self.css)
        self.assertIn("frameInterval = 1000 / 30", self.js)

    def test_kali_terminal_is_a_safe_local_simulation(self) -> None:
        self.assertIn('id="portfolio-terminal-form"', self.home)
        self.assertIn("Object.prototype.hasOwnProperty.call(commands, command)", self.js)
        self.assertIn("LOCAL COMMANDS ONLY", self.home)
        self.assertNotIn("eval(", self.js)
        self.assertNotIn("new Function", self.js)

    def test_mr_robot_quotes_have_episode_attribution(self) -> None:
        self.assertIn('id="mr-quote-text"', self.home)
        self.assertIn("eps1.0_hellofriend.mov", self.js.lower())
        self.assertIn("h4ndshake", self.js.lower())
        self.assertIn("data-quote-index", self.home)

    def test_profile_readme_is_kali_linux_focused(self) -> None:
        self.assertIn("Kali Linux", self.readme)
        self.assertIn("LINUX WORKSTATION", self.readme)
        self.assertIn("MIDNIGHT / SLATE / STEEL BLUE / TERMINAL GREY", self.readme)
        self.assertNotRegex(self.readme, r"(?i)windows|powershell|win32|win64|winnt|threadtool|winring0|inpout32|winio|microsoft|batchfile")

    def test_portfolio_projects_are_linux_first_and_link_to_linux_tools(self) -> None:
        self.assertIn("FLASH Linux Tools", self.home)
        self.assertIn("https://github.com/flashhez777/linux-tools", self.home)
        self.assertNotIn("https://github.com/flashhez777/windows-tools", self.home)
        for name, source in (("home", self.home), ("codex", self.codex)):
            self.assertNotRegex(
                source,
                r"(?i)windows|powershell|win32|win64|winnt|winrt|wmi|threadtool|winring0|inpout32|batchfile",
                name,
            )

    def test_kali_visual_pass_uses_workstation_blue_and_hack_terminal_typography(self) -> None:
        self.assertIn("FSOCIETY / KALI DESKTOP PASS", self.css)
        self.assertIn("font-family:'Hack',monospace", self.css)
        self.assertIn(".project-card-linux", self.css)
        self.assertIn("KALI LINUX / SYSTEMS", self.home)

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
        self.assertIn("MIDNIGHT / SLATE / STEEL BLUE / TERMINAL GREY", self.readme)


if __name__ == "__main__":
    unittest.main()
