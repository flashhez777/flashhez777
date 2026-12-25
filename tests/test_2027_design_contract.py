from __future__ import annotations

import re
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
        cls.windows_css = (ROOT / "assets" / "windows10.css").read_text(encoding="utf-8")
        cls.js = (ROOT / "assets" / "site.js").read_text(encoding="utf-8")
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")

    def test_homepage_uses_the_windows_desktop_shell_and_compact_navigation(self) -> None:
        self.assertRegex(self.home, r'<body class="[^"]*\bwindows10-desktop\b[^"]*">')
        self.assertIn('class="hero-layout"', self.home)
        self.assertIn('class="portfolio-window" id="portfolio-window"', self.home)
        self.assertIn('id="window-titlebar"', self.home)
        self.assertIn('id="win-start-menu"', self.home)
        self.assertIn('id="win-action-center"', self.home)
        self.assertIn('id="win-window-launcher"', self.home)
        nav = self.home.split('<nav class="primary-nav"', 1)[1].split("</nav>", 1)[0]
        self.assertLessEqual(nav.count("<a "), 10)

    def test_home_and_codex_share_the_windows_design_system(self) -> None:
        for name, source in (("home", self.home), ("Codex", self.codex)):
            self.assertRegex(source, r'<body class="[^"]*\bwindows10-desktop\b[^"]*">', name)
            self.assertIn("windows10.css", source, name)
            self.assertIn("linux-desktop.js", source, name)
        self.assertIn("--win-blue:#0078d7", self.windows_css)
        self.assertIn('"Segoe UI"', self.windows_css)
        self.assertIn(".site-codex.windows10-desktop", self.windows_css)
        self.assertIn(".win-start-menu", self.windows_css)
        self.assertIn(".taskbar-tray", self.windows_css)

    def test_mobile_navigation_is_keyboard_dismissible(self) -> None:
        self.assertIn("event.key === 'Escape'", self.js)
        self.assertIn("aria-expanded", self.js)
        self.assertIn("prefers-reduced-motion", self.css)
        self.assertIn("prefers-reduced-motion", self.windows_css)

    def test_ambient_animation_is_throttled_and_pauses_when_not_visible(self) -> None:
        self.assertIn("frameInterval = 1000 / 30", self.js)
        self.assertIn("document.hidden", self.js)
        self.assertIn("visibilitychange", self.js)

    def test_entire_site_uses_windows_blue_and_dark_desktop_surfaces(self) -> None:
        for name, source in (("home", self.home), ("Codex", self.codex)):
            self.assertIn('<meta name="color-scheme" content="dark">', source, name)
            self.assertIn('<meta name="theme-color" content="#1797d2">', source, name)
            self.assertIn("linux-desktop", source, name)
            self.assertNotIn("mr-robot-kali-theme", source, name)
        self.assertIn("color-scheme:dark;", self.css)
        self.assertIn("--win-blue:#0078d7", self.windows_css)
        manifest = (ROOT / "site.webmanifest").read_text(encoding="utf-8")
        self.assertIn('"background_color": "#09111a"', manifest)
        self.assertIn('"theme_color": "#1797d2"', manifest)

    def test_motion_system_includes_desktop_boot_window_and_accessibility_states(self) -> None:
        for animation in ("win-mark-breathe", "win-boot-load", "win-window-open", "win-panel-open"):
            self.assertIn(f"@keyframes {animation}", self.windows_css)
        self.assertIn("win-reduce-motion", self.windows_css)
        self.assertIn("win-high-contrast", self.windows_css)
        self.assertIn("prefers-reduced-motion", self.windows_css)
        self.assertIn("pointermove", (ROOT / "assets" / "linux-desktop.js").read_text(encoding="utf-8"))

    def test_every_community_profile_uses_exported_github_avatar_assets(self) -> None:
        start = self.home.index('id="community"')
        end = self.home.index("</section>", start)
        community = self.home[start:end]
        for username in ("wingednasa", "ItzMeShadow999", "Rockykln", "flashhez777"):
            asset = f"assets/community/{username}.png"
            self.assertIn(f'src="{asset}"', community)
            self.assertIn(f'href="https://github.com/{username}"', community)
            self.assertTrue((ROOT / asset).is_file(), f"Missing exported avatar: {asset}")
        self.assertEqual(community.count('class="person-avatar"'), 4)
        self.assertNotIn("pageshot.site/v1/screenshot", community)
        self.assertIn("locally stored copies", community)

    def test_terminal_is_a_safe_local_simulation(self) -> None:
        self.assertIn('id="portfolio-terminal-form"', self.home)
        self.assertIn("Object.prototype.hasOwnProperty.call(commands, command)", self.js)
        self.assertIn("LOCAL COMMANDS ONLY", self.home)
        self.assertIn("Linux browser terminal", self.home)
        self.assertNotIn("eval(", self.js)
        self.assertNotIn("new Function", self.js)

    def test_quote_panel_uses_original_engineering_notes_not_episode_attribution(self) -> None:
        self.assertIn('id="mr-quote-text"', self.home)
        self.assertIn("Understand the system before changing it.", self.home)
        self.assertIn("A successful patch is not the same as a verified result.", self.js)
        self.assertIn("data-quote-index", self.home)
        self.assertNotIn("eps1.0_hellofriend.mov", self.js.lower())
        self.assertNotIn("h4ndshake", self.js.lower())

    def test_profile_readme_describes_cross_platform_work_and_windows_visual_identity(self) -> None:
        self.assertIn("Windows 10", self.readme)
        self.assertIn("Linux", self.readme)
        self.assertIn("Android", self.readme)
        self.assertIn("Linux systems and system engineering", self.readme)
        self.assertIn("ARCH / KALI / MINT LINUX DESKTOP", self.readme)
        self.assertIn("THE 120-CHAPTER BOOK", self.readme)
        self.assertNotIn("Kali Linux and Mr. Robot-inspired terminal visual identity", self.readme)

    def test_portfolio_projects_are_real_and_link_to_their_repositories(self) -> None:
        self.assertIn("FLASH Linux Tools", self.home)
        self.assertIn("https://github.com/flashhez777/linux-tools", self.home)
        self.assertIn("ComfyUI Latent Nodes", self.home)
        self.assertIn("https://github.com/flashhez777/comfyui-latent-nodes", self.home)
        self.assertIn("Discord API Trace", self.home)
        self.assertIn("https://github.com/flashhez777/discord-api-trace", self.home)
        self.assertIn("BadgeMaxxer", self.home)
        self.assertIn("https://github.com/flashhez777/BadgeMaxxer", self.home)

    def test_linux_visual_system_uses_arch_kali_mint_palette_and_system_typography(self) -> None:
        self.assertIn("ARCH LINUX × KALI LINUX × MINT / SYSTEMS PORTFOLIO", self.home)
        self.assertIn("ARCH × KALI × MINT / 2026", self.home)
        linux_css = (ROOT / "assets" / "linux-desktop.css").read_text(encoding="utf-8")
        self.assertIn("--linux-arch:#1797d2", linux_css)
        self.assertIn("--linux-kali:#45c8e8", linux_css)
        self.assertIn("--linux-mint:#9bcf55", linux_css)
        self.assertIn(".linux-dock", linux_css)
        self.assertIn('font-family:"Segoe UI Variable","Segoe UI",Arial,sans-serif', self.windows_css)
        self.assertIn(".portfolio-window", self.windows_css)
        self.assertIn(".desktop-shortcuts", self.windows_css)
        self.assertIn(".taskbar-tray", self.windows_css)
        self.assertNotIn("FSOCIETY / KALI DESKTOP PASS", self.windows_css)
        self.assertNotIn("font-family:'Hack',monospace", self.windows_css)

    def test_touch_controls_have_comfortable_minimum_size(self) -> None:
        self.assertIn("min-height:44px", self.css)
        self.assertIn("@media(hover:hover)", self.css)

    def test_both_documents_keep_valid_local_fragment_targets(self) -> None:
        for name, source in (("home", self.home), ("Codex", self.codex)):
            parser = IdCollector()
            parser.feed(source)
            self.assertEqual(len(parser.ids), len(set(parser.ids)), f"{name} has duplicate IDs")
            missing = sorted(set(parser.targets) - set(parser.ids))
            self.assertEqual(missing, [], f"{name} has missing fragment targets")

    def test_profile_readme_links_to_the_redesigned_site_and_has_120_chapters(self) -> None:
        self.assertIn("https://flashhez777.github.io/flashhez777/", self.readme)
        self.assertIn("## Chapter 120", self.readme)
        self.assertIn("https://flashhez777.github.io/flashhez777/#activity", self.readme)
        chapters = re.findall(r"^## Chapter (\d{3}) —", self.readme, re.MULTILINE)
        self.assertEqual(chapters, [f"{number:03d}" for number in range(1, 121)])


if __name__ == "__main__":
    unittest.main()
