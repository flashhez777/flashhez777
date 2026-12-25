from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class LinuxDesktopPortfolioTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.home = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.codex = (ROOT / "dossier" / "index.html").read_text(encoding="utf-8")
        cls.not_found = (ROOT / "404.html").read_text(encoding="utf-8")
        cls.theme = (ROOT / "assets" / "linux-desktop.css").read_text(encoding="utf-8")
        cls.ui = (ROOT / "assets" / "linux-desktop.js").read_text(encoding="utf-8")
        cls.site_js = (ROOT / "assets" / "site.js").read_text(encoding="utf-8")
        cls.deploy = (ROOT / ".github" / "workflows" / "deploy-portfolio.yml").read_text(encoding="utf-8")
        cls.manifest = json.loads((ROOT / "site.webmanifest").read_text(encoding="utf-8"))

    def test_all_pages_load_the_linux_desktop_theme(self) -> None:
        for name, page in (("home", self.home), ("Codex", self.codex), ("404", self.not_found)):
            with self.subTest(page=name):
                self.assertIn("linux-desktop.css", page)
                self.assertIn("linux-desktop.js", page)
                self.assertIn("linux-desktop", page)
                self.assertIn("ARCH LINUX × KALI LINUX × MINT", page)

    def test_linux_workspace_combines_arch_kali_and_mint_design_cues(self) -> None:
        self.assertIn("--linux-arch:#1797d2", self.theme)
        self.assertIn("--linux-kali:#45c8e8", self.theme)
        self.assertIn("--linux-mint:#9bcf55", self.theme)
        self.assertIn(".linux-dock", self.theme)
        self.assertIn(".portfolio-window", self.theme)
        self.assertIn("Applications", self.home)
        self.assertIn("Workspace settings", self.home)
        self.assertIn("XFCE", self.home)
        self.assertIn("data-window-target", self.ui)
        self.assertIn("linux-wallpaper.svg", self.theme)

    def test_terminal_is_a_safe_linux_style_browser_simulation(self) -> None:
        self.assertIn("flash@arch:~$", self.home)
        self.assertIn("Browser simulation", self.home)
        self.assertIn("LOCAL COMMANDS ONLY", self.home)
        self.assertIn("neofetch", self.site_js)
        self.assertIn("pacman", self.site_js)
        self.assertNotIn("eval(", self.site_js)
        self.assertNotIn("new Function", self.site_js)

    def test_pages_deployment_copies_the_complete_assets_directory(self) -> None:
        self.assertIn("cp -R assets/. _site/assets/", self.deploy)

    def test_oled_mode_is_persistent_and_uses_true_black_surfaces(self) -> None:
        self.assertIn('data-ui-toggle="oled"', self.home)
        self.assertIn("flash-oled-mode", self.home)
        self.assertIn('localStorage.setItem("flash-oled-mode"', self.ui)
        self.assertIn('kind==="oled"', self.ui)
        self.assertIn("html.oled-dark,html.oled-dark body{background:#000", self.theme)
        self.assertIn('themeMeta?.setAttribute("content",enabled?"#000000":"#1797d2")', self.ui)

    def test_platform_icons_match_their_operating_systems(self) -> None:
        self.assertIn('src="assets/windows10-mark.svg"', self.home)
        self.assertIn('src="assets/linux-mark.svg"', self.home)
        self.assertIn("win-boot-logo-image", self.home)
        self.assertNotIn('<div class="win-boot-logo" aria-hidden="true">', self.home)

    def test_installed_theme_color_matches_the_linux_workspace(self) -> None:
        self.assertEqual(self.manifest.get("theme_color"), "#1797d2")
        self.assertEqual(self.manifest.get("background_color"), "#09111a")


if __name__ == "__main__":
    unittest.main()
