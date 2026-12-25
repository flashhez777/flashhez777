from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


class Windows10PortfolioTests(unittest.TestCase):
    def test_homepage_has_one_complete_windows_desktop_shell(self):
        html = read("index.html")
        for marker in (
            'class="site-page site-home windows10-desktop kali-windows-desktop"',
            'class="portfolio-window" id="portfolio-window"',
            'id="window-titlebar"',
            'id="win-start-button"',
            'id="win-start-menu"',
            'id="win-action-center"',
            'id="win-window-launcher"',
            'id="win-boot-screen"',
        ):
            self.assertIn(marker, html)
        self.assertEqual(html.count('id="portfolio-window"'), 1)
        self.assertEqual(html.count('id="window-titlebar"'), 1)
        self.assertEqual(html.count('id="win-boot-screen"'), 1)
        self.assertEqual(html.count('class="win-wallpaper"'), 1)
        self.assertEqual(html.count('class="desktop-shortcuts"'), 1)
        self.assertIn('assets/windows10.css', html)
        self.assertIn('assets/windows10-ui.js', html)
        self.assertNotIn('mr-robot-kali-theme', html)
        self.assertNotIn('root@kali', html.lower())
        self.assertNotIn('fsociety', html.lower())

    def test_homepage_community_uses_github_profile_page_screenshots(self):
        html = read("index.html")
        start = html.index('id="community"')
        end = html.index("</section>", start)
        community = html[start:end]
        for username in ("wingednasa", "ItzMeShadow999", "Rockykln", "flashhez777"):
            screenshot = (
                "https://pageshot.site/v1/screenshot?url=https%3A%2F%2Fgithub.com%2F"
                f"{username}&amp;full_page=true&amp;dark_mode=true&amp;width=1440&amp;delay=2000&amp;format=png"
            )
            self.assertIn(screenshot, community)
            self.assertIn(f'href="https://github.com/{username}"', community)
        self.assertEqual(community.count('class="person-profile-shot"'), 4)
        self.assertEqual(community.count('class="person-profile-shot-frame"'), 4)
        self.assertNotIn("https://github.com/wingednasa.png?size=256", community)
        self.assertIn("full-page screenshots of the public GitHub profiles", community)

    def test_badgemaxxer_contributors_and_official_discord_are_linked(self):
        html = read("index.html")
        start = html.index('id="community"')
        end = html.index("</section>", start)
        community = html[start:end]

        self.assertIn("https://github.com/ItzMeShadow999/BadgeMaxxer", community)
        self.assertIn("https://github.com/ItzMeShadow999/BadgeMaxxer/graphs/contributors", community)
        for username, commits in (
            ("ItzMeShadow999", 141),
            ("Rockykln", 115),
            ("wingednasa", 8),
        ):
            self.assertIn(f'href="https://github.com/{username}"', community)
            self.assertIn(f'data-badgemaxxer-commits="{commits}"', community)
            self.assertIn(f"{commits} COMMITS", community)

        self.assertIn("BADGEMAXXER CONTRIBUTORS", community)
        self.assertIn("https://discord.gg/badgemaxxer", community)
        self.assertIn("BadgeMaxxer Inc.", community)
        self.assertIn("The official server for BadgeMaxxer", community)
        self.assertNotIn("discord.gg/DTEBqvv9fb", community)

    def test_profile_readme_uses_github_profile_page_screenshots(self):
        readme = read("README.md")
        start = readme.index("## / COMMUNITY")
        end = readme.index("## / LIVE PUBLIC REPOSITORY INDEX", start)
        community = readme[start:end]
        for username in ("wingednasa", "ItzMeShadow999", "Rockykln", "flashhez777"):
            screenshot = (
                "https://pageshot.site/v1/screenshot?url=https%3A%2F%2Fgithub.com%2F"
                f"{username}&amp;full_page=true&amp;dark_mode=true&amp;width=1440&amp;delay=2000&amp;format=png"
            )
            self.assertIn(screenshot, community)
        self.assertEqual(community.count("https://pageshot.site/v1/screenshot?"), 4)
        self.assertIn("full_page=true", community)
        self.assertIn("dark_mode=true", community)
        self.assertIn("PageShot", community)
        self.assertNotIn("github.com/wingednasa.png?size=160", community)

    def test_readme_has_120_chapters_and_preserves_generated_region(self):
        readme = read("README.md")
        chapters = re.findall(r"^## Chapter (\d{3}) —", readme, re.MULTILINE)
        self.assertEqual(len(chapters), 120)
        self.assertEqual(chapters, [f"{number:03d}" for number in range(1, 121)])
        self.assertEqual(readme.count("<!-- FLASH_PROFILE_AUTO_START -->"), 1)
        self.assertEqual(readme.count("<!-- FLASH_PROFILE_AUTO_END -->"), 1)
        self.assertIn("XI — Platform engineering in practice", readme)
        self.assertIn("XII — Products, community and long-term direction", readme)
        self.assertIn("/main/assets/windows10-profile-banner.svg", readme)

    def test_codex_has_twelve_volumes_and_120_chapters(self):
        codex = read("dossier/index.html")
        chapters = re.findall(r'id="book-(\d{3})"', codex)
        volumes = re.findall(r'id="volume-(\d{2})"', codex)
        self.assertEqual(chapters, [f"{number:03d}" for number in range(1, 121)])
        self.assertEqual(volumes, [f"{number:02d}" for number in range(1, 13)])
        self.assertIn("120<span>CHAPTERS</span>", codex)
        self.assertIn("<strong>12</strong><span>VOLUMES</span>", codex)
        self.assertIn('class="site-page site-codex windows10-desktop kali-windows-desktop"', codex)
        self.assertIn("../assets/windows10.css", codex)
        self.assertIn("../assets/windows10-ui.js", codex)
        self.assertNotIn("mr-robot-kali-theme", codex)
        self.assertNotIn("ROOT@KALI", codex)
        self.assertNotIn("angelcore-mark.svg", codex)
        self.assertNotIn("angelcore-banner.svg", codex)


    def test_404_route_uses_the_same_recoverable_windows_desktop(self):
        page = read("404.html")
        self.assertIn('class="site-page site-not-found windows10-desktop kali-windows-desktop"', page)
        self.assertIn('id="portfolio-window"', page)
        self.assertIn('id="window-titlebar"', page)
        self.assertIn('id="win-window-launcher"', page)
        self.assertIn('id="win-start-menu"', page)
        self.assertIn('assets/windows10.css', page)
        self.assertIn('assets/windows10-ui.js', page)
        self.assertIn('id="codex"', page) if 'id="codex"' in page else self.assertIn('/flashhez777/dossier/', page)
        self.assertNotIn('root@kali', page.lower())
        self.assertNotIn('angelcore', page.lower())

    def test_windows_assets_include_motion_controls_and_reduced_motion_support(self):
        css = read("assets/windows10.css")
        ui = read("assets/windows10-ui.js")
        self.assertIn("@media(prefers-reduced-motion:reduce)", css)
        self.assertIn("win-reduce-motion", css)
        self.assertIn("win-high-contrast", css)
        self.assertIn("data-window-control", ui)
        self.assertIn("data-window-target", ui)
        self.assertIn("win-start-search", ui)
        self.assertIn("taskbar-clock", ui)
        self.assertIn("pointermove", ui)
        self.assertTrue((ROOT / "assets/windows10-wallpaper.svg").is_file())
        self.assertTrue((ROOT / "assets/windows10-mark.svg").is_file())
        self.assertTrue((ROOT / "assets/windows10-profile-banner.svg").is_file())


if __name__ == "__main__":
    unittest.main()
