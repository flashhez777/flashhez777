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

    def test_installed_theme_color_matches_the_linux_workspace(self) -> None:
        self.assertEqual(self.manifest.get("theme_color"), "#1797d2")
        self.assertEqual(self.manifest.get("background_color"), "#09111a")


if __name__ == "__main__":
    unittest.main()
