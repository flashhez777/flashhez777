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
            'class="site-page site-home windows10-desktop linux-desktop kali-arch-mint"',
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
        self.assertEqual(html.count('class="linux-wallpaper"'), 1)
        self.assertEqual(html.count('class="desktop-shortcuts"'), 1)
        self.assertIn('assets/windows10.css', html)
        self.assertIn('assets/linux-desktop.css', html)
        self.assertIn('assets/linux-desktop.js', html)
        self.assertNotIn('mr-robot-kali-theme', html)
        self.assertNotIn('root@kali', html.lower())
        self.assertNotIn('fsociety', html.lower())

    def test_homepage_community_uses_exported_github_avatar_images(self):
        html = read("index.html")
        start = html.index('id="community"')
        end = html.index("</section>", start)
        community = html[start:end]
        for username in ("wingednasa", "ItzMeShadow999", "Rockykln", "flashhez777"):
            asset = f"assets/community/{username}.png"
            self.assertIn(f'src="{asset}"', community)
            self.assertIn(f'href="https://github.com/{username}"', community)
            image_path = ROOT / asset
            self.assertTrue(image_path.is_file(), f"Missing exported avatar: {asset}")
            self.assertGreater(image_path.stat().st_size, 1024, f"Avatar is unexpectedly small: {asset}")
        self.assertEqual(community.count('class="person-avatar"'), 4)
        self.assertNotIn("pageshot.site/v1/screenshot", community)
        self.assertNotIn("person-profile-shot", community)
        self.assertIn("locally stored copies", community)
        self.assertIn('</div>\n      <div class="badgemaxxer-discord-card">', community)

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

    def test_profile_readme_uses_the_same_exported_github_avatar_images(self):
        readme = read("README.md")
        start = readme.index("## / COMMUNITY")
        end = readme.index("## / LIVE PUBLIC REPOSITORY INDEX", start)
        community = readme[start:end]
        for username in ("wingednasa", "ItzMeShadow999", "Rockykln", "flashhez777"):
            asset = f"assets/community/{username}.png"
            self.assertIn(f'src="{asset}"', community)
            self.assertIn(f'href="https://github.com/{username}"', community)
        self.assertEqual(community.count('src="assets/community/'), 4)
        self.assertIn("https://discord.gg/badgemaxxer", community)
        self.assertIn("CONTRIBUTOR GRAPH", community)
        self.assertNotIn("pageshot.site/v1/screenshot", community)

    def test_readme_has_120_chapters_and_preserves_generated_region(self):
        readme = read("README.md")
        chapters = re.findall(r"^## Chapter (\d{3}) —", readme, re.MULTILINE)
        self.assertEqual(len(chapters), 120)
        self.assertEqual(chapters, [f"{number:03d}" for number in range(1, 121)])
        self.assertEqual(readme.count("<!-- FLASH_PROFILE_AUTO_START -->"), 1)
        self.assertEqual(readme.count("<!-- FLASH_PROFILE_AUTO_END -->"), 1)
        self.assertIn("XI — Platform engineering in practice", readme)
        self.assertIn("XII — Products, community and long-term direction", readme)
        self.assertIn("/main/assets/flash-profile-banner.svg", readme)

    def test_codex_has_twelve_volumes_and_120_chapters(self):
        codex = read("dossier/index.html")
        chapters = re.findall(r'id="book-(\d{3})"', codex)
        volumes = re.findall(r'id="volume-(\d{2})"', codex)
        self.assertEqual(chapters, [f"{number:03d}" for number in range(1, 121)])
        self.assertEqual(volumes, [f"{number:02d}" for number in range(1, 13)])
        self.assertIn("120<span>CHAPTERS</span>", codex)
        self.assertIn("<strong>12</strong><span>VOLUMES</span>", codex)
        self.assertIn('class="site-page site-codex windows10-desktop linux-desktop kali-arch-mint"', codex)
        self.assertIn("../assets/windows10.css", codex)
        self.assertIn("../assets/linux-desktop.css", codex)
        self.assertIn("../assets/linux-desktop.js", codex)
        self.assertNotIn("mr-robot-kali-theme", codex)
        self.assertNotIn("ROOT@KALI", codex)
        self.assertNotIn("angelcore-mark.svg", codex)
        self.assertNotIn("angelcore-banner.svg", codex)


    def test_404_route_uses_the_same_recoverable_windows_desktop(self):
        page = read("404.html")
        self.assertIn('class="site-page site-not-found windows10-desktop linux-desktop kali-arch-mint"', page)
        self.assertIn('id="portfolio-window"', page)
        self.assertIn('id="window-titlebar"', page)
        self.assertIn('id="win-window-launcher"', page)
        self.assertIn('id="win-start-menu"', page)
        self.assertIn('assets/windows10.css', page)
        self.assertIn('assets/linux-desktop.css', page)
        self.assertIn('assets/linux-desktop.js', page)
        self.assertIn('id="codex"', page) if 'id="codex"' in page else self.assertIn('/flashhez777/dossier/', page)
        self.assertNotIn('root@kali', page.lower())
        self.assertNotIn('angelcore', page.lower())

    def test_windows_assets_include_motion_controls_and_reduced_motion_support(self):
        css = read("assets/windows10.css")
        ui = read("assets/linux-desktop.js")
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
        linux_css = read("assets/linux-desktop.css")
        linux_ui = read("assets/linux-desktop.js")
        self.assertIn("--linux-arch:#1797d2", linux_css)
        self.assertIn("--linux-kali:#45c8e8", linux_css)
        self.assertIn("--linux-mint:#9bcf55", linux_css)
        self.assertIn(".linux-dock", linux_css)
        self.assertIn("data-window-target", linux_ui)


    def test_live_profile_views_are_shared_between_readme_and_portfolio(self):
        html = read("index.html")
        readme = read("README.md")
        counter = "https://visitor-badge.laobi.icu/badge?page_id=flashhez777.profile-and-portfolio&left_color=%230b1324&right_color=%23367bf5&left_text=PROFILE+VIEWS"
        self.assertIn(counter, html)
        self.assertIn(counter, readme)
        self.assertEqual(html.count(counter), 1)
        self.assertEqual(readme.count(counter), 1)
        self.assertIn('class="profile-view-counter"', html)
        self.assertIn("SHARED PROFILE + PORTFOLIO VIEWS", html)

    def test_homepage_loads_the_modern_visual_layer(self):
        html = read("index.html")
        css = read("assets/modern-portfolio.css")
        self.assertIn('assets/modern-portfolio.css', html)
        self.assertIn(".modern-glass-surface", css)
        self.assertIn("backdrop-filter:", css)
        self.assertIn("prefers-reduced-motion:reduce", css)
        self.assertIn(".people-grid", css)
        self.assertIn(".profile-view-counter", css)

    def test_profile_readme_uses_the_new_visual_identity_and_stack_badges(self):
        readme = read("README.md")
        banner = "https://raw.githubusercontent.com/flashhez777/flashhez777/main/assets/flash-profile-banner.svg"
        self.assertIn(banner, readme)
        self.assertIn("SYSTEMS ENGINEERING", readme)
        self.assertIn("TECH STACK", readme)
        self.assertIn("img.shields.io/badge/PYTHON", readme)
        self.assertIn("img.shields.io/badge/LINUX", readme)
        self.assertIn("img.shields.io/badge/WINDOWS", readme)
        self.assertNotIn("github-readme-stats.vercel.app", readme)
        self.assertTrue((ROOT / "assets" / "flash-profile-banner.svg").is_file())

    def test_primary_navigation_uses_modern_tabs_not_plain_links(self):
        html = read("index.html")
        css = read("assets/modern-portfolio.css")
        nav = html.split('<nav class="primary-nav"', 1)[1].split("</nav>", 1)[0]
        self.assertIn('class="nav-tab"', nav)
        self.assertIn(".primary-nav .nav-tab", css)
        self.assertIn("aria-current", css)
        self.assertIn("backdrop-filter:", css)

    def test_reference_links_use_modern_resource_tabs(self):
        html = read("index.html")
        css = read("assets/modern-portfolio.css")
        self.assertIn('class="shelf-links"', html)
        self.assertGreaterEqual(html.count('class="resource-tab"'), 12)
        self.assertIn(".shelf-links .resource-tab", css)
        self.assertIn("resource-tab-icon", html)

    def test_readme_navigation_and_quick_links_are_badge_tabs(self):
        readme = read("README.md")
        self.assertNotIn('<a href="#what-i-code">WHAT I BUILD</a>', readme)
        self.assertIn("NAVIGATION TABS", readme)
        self.assertIn("shields.io/badge/01", readme)
        self.assertIn("PROJECT TABS", readme)
        self.assertIn("REFERENCE TABS", readme)
        self.assertIn("FILE TABS", readme)
        self.assertNotIn("- **Homepage:** [index.html](index.html)", readme)
        self.assertIn("shields.io/badge/OPEN", readme)
        self.assertIn("profile-navigation-tabs", readme)

if __name__ == "__main__":
    unittest.main()
