from __future__ import annotations

import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class KaliWindowsHybridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.home = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.codex = (ROOT / "dossier" / "index.html").read_text(encoding="utf-8")
        cls.not_found = (ROOT / "404.html").read_text(encoding="utf-8")
        cls.theme = (ROOT / "assets" / "kali-windows.css").read_text(encoding="utf-8")
        cls.deploy = (ROOT / ".github" / "workflows" / "deploy-portfolio.yml").read_text(encoding="utf-8")
        cls.manifest = json.loads((ROOT / "site.webmanifest").read_text(encoding="utf-8"))

    def test_all_pages_load_the_hybrid_theme(self) -> None:
        for name, page in (("home", self.home), ("Codex", self.codex), ("404", self.not_found)):
            self.assertIn("kali-windows.css", page, name)
            self.assertIn("kali-windows-desktop", page, name)
            self.assertIn("Kali Linux × Windows 10", page, name)

    def test_kali_layer_retains_windows_shell_but_adds_linux_visual_language(self) -> None:
        self.assertIn("--kali-blue:#367bf5", self.theme)
        self.assertIn("--kali-cyan:#20c5ef", self.theme)
        self.assertIn(".kali-windows-desktop .mr-desktop-panel", self.theme)
        self.assertIn(".kali-windows-desktop .portfolio-window", self.theme)
        self.assertIn("XFCE", self.home)
        self.assertIn("File Explorer", self.home)
        self.assertIn("Start menu", self.home)

    def test_terminal_is_a_kali_style_browser_simulation_not_a_host_shell(self) -> None:
        self.assertIn("flash@kali:~$", self.home)
        self.assertIn("Browser simulation", self.home)
        self.assertIn("LOCAL COMMANDS ONLY", self.home)
        self.assertNotIn("eval(", (ROOT / "assets" / "site.js").read_text(encoding="utf-8"))
        self.assertNotIn("new Function", (ROOT / "assets" / "site.js").read_text(encoding="utf-8"))

    def test_pages_deployment_copies_the_complete_assets_directory(self) -> None:
        self.assertIn("cp -R assets/. _site/assets/", self.deploy)

    def test_installed_theme_color_matches_the_hybrid_desktop(self) -> None:
        self.assertEqual(self.manifest.get("theme_color"), "#367bf5")


if __name__ == "__main__":
    unittest.main()
