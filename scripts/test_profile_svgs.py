#!/usr/bin/env python3
"""Repository-wide SVG structural, accessibility, reference, and motion checks."""
from __future__ import annotations

import re
import unittest
import urllib.parse
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SVG_NS = "http://www.w3.org/2000/svg"
Q = lambda name: f"{{{SVG_NS}}}{name}"

SVG_FILES = (
    "assets/flash-3d-badges.svg",
    "assets/flash-badgemaxxer-credits-mobile.svg",
    "assets/flash-badgemaxxer-credits.svg",
    "assets/flash-fallen-footer.svg",
    "assets/flash-fallen-hero.svg",
    "assets/flash-live-telemetry.svg",
    "assets/flash-silver-divider.svg",
    "assets/flash-skill-insignia.svg",
    "profile-3d-contrib/profile-fallen-silver.svg",
)

URL_REF_RE = re.compile(r"url\(\s*#([^)\s]+)\s*\)")
NUMBER_RE = re.compile(r"^\s*([0-9]+(?:\.[0-9]+)?)")


def dimension(value: str | None) -> float:
    if not value:
        raise ValueError("SVG dimension is missing.")
    match = NUMBER_RE.match(value)
    if not match:
        raise ValueError(f"SVG dimension is not numeric: {value!r}")
    parsed = float(match.group(1))
    if parsed <= 0:
        raise ValueError(f"SVG dimension must be positive: {value!r}")
    return parsed


class RepositorySvgTests(unittest.TestCase):
    def load(self, relative_path: str):
        path = ROOT / relative_path
        self.assertTrue(path.is_file(), f"Missing SVG asset: {relative_path}")
        try:
            root = ET.parse(path).getroot()
        except ET.ParseError as exc:
            self.fail(f"{relative_path} is malformed XML: {exc}")
        self.assertEqual(root.tag, Q("svg"), f"{relative_path} is not an SVG root.")
        return path, root, path.read_text(encoding="utf-8")

    def test_all_nine_svg_files_parse_with_valid_canvas_and_accessible_names(self):
        for relative_path in SVG_FILES:
            with self.subTest(path=relative_path):
                _path, root, _ = self.load(relative_path)
                dimension(root.get("width"))
                dimension(root.get("height"))
                viewbox = (root.get("viewBox") or "").replace(",", " ").split()
                self.assertEqual(len(viewbox), 4, "viewBox must have four numbers.")
                values = [float(value) for value in viewbox]
                self.assertTrue(values[2] > 0 and values[3] > 0)
                title = root.find(Q("title"))
                desc = root.find(Q("desc"))
                self.assertIsNotNone(title, "Root title is required.")
                self.assertIsNotNone(desc, "Root description is required.")
                self.assertTrue((title.text or "").strip())
                self.assertTrue((desc.text or "").strip())
                labels = (root.get("aria-labelledby") or "").split()
                if labels:
                    ids = {node.get("id") for node in root.iter() if node.get("id")}
                    self.assertTrue(set(labels).issubset(ids), "aria-labelledby points to missing IDs.")

    def test_all_svg_ids_are_unique_and_all_internal_references_resolve(self):
        for relative_path in SVG_FILES:
            with self.subTest(path=relative_path):
                path, root, source = self.load(relative_path)
                ids = [node.get("id") for node in root.iter() if node.get("id")]
                self.assertEqual(len(ids), len(set(ids)), "Duplicate SVG element IDs.")
                known = set(ids)
                for node in root.iter():
                    for value in node.attrib.values():
                        for ref in URL_REF_RE.findall(value):
                            self.assertIn(ref, known, f"Dangling url(#{ref}) reference.")
                        href = node.get("href") or node.get("{http://www.w3.org/1999/xlink}href")
                        if href and href.startswith("#"):
                            self.assertIn(href[1:], known, f"Dangling href {href}.")
                        elif href and href.startswith(("./", "../")):
                            local = urllib.parse.urlsplit(href).path
                            target = (path.parent / urllib.parse.unquote(local)).resolve()
                            self.assertTrue(target.is_file(), f"Missing local SVG image: {href}")
                for ref in URL_REF_RE.findall(source):
                    self.assertIn(ref, known, f"Dangling CSS url(#{ref}) reference.")

    def test_every_animated_svg_honors_reduced_motion_for_css_and_smil(self):
        for relative_path in SVG_FILES:
            with self.subTest(path=relative_path):
                _path, root, source = self.load(relative_path)
                has_smil = any(
                    node.tag in (Q("animate"), Q("animateTransform"), Q("set"))
                    for node in root.iter()
                )
                has_css_motion = bool(re.search(r"\banimation\s*:", source))
                if not has_smil and not has_css_motion:
                    continue
                self.assertRegex(source, r"prefers-reduced-motion\s*:\s*reduce")
                if has_css_motion:
                    self.assertRegex(source, r"animation\s*:\s*none\s*!important")
                if has_smil:
                    self.assertRegex(
                        source,
                        r"animate\s*,\s*animateTransform\s*\{[^}]*display\s*:\s*none",
                        "SMIL animations must be disabled for reduced-motion users.",
                    )

    def test_fallen_hero_is_a_self_contained_animated_space_scene(self):
        _path, root, source = self.load("assets/flash-fallen-hero.svg")
        self.assertEqual(len(root.findall(f".//{Q('image')}")), 0)
        self.assertEqual(root.get("data-flash-scene"), "animated-space")
        self.assertEqual(root.get("width"), "3840")
        self.assertEqual(root.get("height"), "2160")
        self.assertEqual(root.get("viewBox"), "0 0 3840 2160")
        self.assertEqual(root.get("data-flash-render-profile"), "4k-uhd-animated-vector")
        self.assertIn("biomechanical science-fiction", source)
        self.assertIn("Void Megastructure", source)
        self.assertIn("first-person pilot perspective", source)
        self.assertIn('id="cockpit-glass"', source)
        self.assertIn('id="pilot-controls"', source)
        self.assertIn('id="flight-hud"', source)
        self.assertIn('id="nodejs-runtime"', source)
        self.assertIn("NODE.JS", source)
        self.assertIn('id="planetSurface"', source)
        self.assertIn('id="voidship"', source)
        self.assertIn('class="galaxy-spin"', source)
        self.assertIn('class="comet"', source)
        self.assertIn('class="nebula-a"', source)
        self.assertNotIn("data:image/", source)

    def test_space_scene_has_animated_stars_planet_nebula_and_reduced_motion(self):
        _path, root, source = self.load("assets/flash-fallen-hero.svg")
        for marker in (
            "starTwinkle", "planetShimmer", "nebulaDriftA",
            "galaxyTurn", "cometFlight", "energyPulse", "orbitTurn",
            "prefers-reduced-motion: reduce", "animation: none !important",
        ):
            self.assertIn(marker, source)
        self.assertGreaterEqual(len(root.findall(f".//{Q('circle')}")), 45)

    def test_space_scene_uses_only_valid_internal_references(self):
        _path, root, _ = self.load("assets/flash-fallen-hero.svg")
        ids = {node.get("id") for node in root.iter() if node.get("id")}
        for node in root.iter():
            for value in node.attrib.values():
                for ref in URL_REF_RE.findall(value):
                    self.assertIn(ref, ids)
            href = node.get("href")
            if href and href.startswith("#"):
                self.assertIn(href[1:], ids)

    def test_fallen_silver_cube_animation_does_not_override_source_positions(self):
        _path, root, source = self.load("profile-3d-contrib/profile-fallen-silver.svg")
        style = next(node.text or "" for node in root.iter(Q("style")))
        cube_css = style.split(".flash-day-cube {", 1)[1].split("}", 1)[0]
        motion_css = style.split("@keyframes flashDayMotion", 1)[1].split("@keyframes flashRadarBreath", 1)[0]
        self.assertNotIn("transform", cube_css + motion_css)
        self.assertEqual(source.count('class="flash-day-link"'), 365)
        self.assertEqual(len([node for node in root.iter() if node.get("data-date")]), 730)

    def test_void_hero_is_native_4k_cosmic_vector_art_with_biomechanical_layers(self):
        _path, root, source = self.load("assets/flash-fallen-hero.svg")
        self.assertEqual((root.get("width"), root.get("height")), ("3840", "2160"))
        self.assertIn("ORIGIN SYSTEM", source)
        self.assertIn("Warframe-inspired", source)
        self.assertIn("violet and cyan nebulae", source)
        for marker in ("biomechanical science-fiction", "orbital cathedral", "Void Megastructure",
                       'id="voidMetal"', 'id="energyVoid"', 'id="nebulaViolet"',
                       'id="nebulaIon"', 'id="nebulaAurora"'):
            self.assertIn(marker, source)
        for obsolete in ("STALKER PROTOCOL", "Red Veil", "#790B28", "#D3133F", "#FF3157"):
            self.assertNotIn(obsolete, source)
        self.assertGreaterEqual(len(root.findall(f".//{Q('circle')}")), 100)

    def test_hero_reduced_motion_keeps_glow_and_palette_animation(self):
        _path, _root, source = self.load("assets/flash-fallen-hero.svg")
        reduced = source.split("@media (prefers-reduced-motion: reduce)", 1)[1]
        self.assertIn("flashReducedGlow", reduced)
        self.assertIn("flashCosmicStroke", reduced)
        self.assertIn("animation: none !important", reduced)
        self.assertIn("#phase-wash", reduced)

    def test_hero_palette_uses_three_cosmic_phases(self):
        _path, _root, source = self.load("assets/flash-fallen-hero.svg")
        stylesheet = (ROOT / "assets" / "flash-fallen-hero.css").read_text(encoding="utf-8")
        self.assertIn("@keyframes flashCosmicStroke", stylesheet)
        self.assertIn("flashCosmicStroke 3s linear infinite", stylesheet)
        self.assertIn('data-flash-time-phase="void"', stylesheet)
        self.assertIn('data-flash-time-phase="aurora"', stylesheet)
        self.assertIn('data-flash-time-phase="nova"', stylesheet)
        self.assertNotIn("#790B28", stylesheet)
        for color in ("#7A8FFF", "#42D5E9", "#D5BB7A"):
            self.assertIn(color, stylesheet)

    def test_runtime_controller_syncs_wall_clock_and_adapts_performance(self):
        script = (ROOT / "script.js").read_text(encoding="utf-8")
        for marker in (
            "getSeconds()", "1000 - (Date.now() % 1000)",
            "prefers-reduced-motion: reduce", "hardwareConcurrency",
            "deviceMemory", "requestAnimationFrame", "visibilitychange",
            '"balanced"', '"reduced"', '"paused"', "DOMParser",
        ):
            self.assertIn(marker, script)

    def test_inlined_hero_has_no_csp_blocked_style_attributes(self):
        _path, _root, source = self.load("assets/flash-fallen-hero.svg")
        self.assertNotIn(' style="', source)
        self.assertIn("star-delay-190", source)
        stylesheet = (ROOT / "assets" / "flash-fallen-hero.css").read_text(encoding="utf-8")
        self.assertIn(".hero-inline-art .star-delay-190", stylesheet)
        self.assertIn("mix-blend-mode: soft-light", stylesheet)

    def test_reduced_motion_preserves_staggered_star_delays(self):
        _path, _root, source = self.load("assets/flash-fallen-hero.svg")
        reduced = source.split("@media (prefers-reduced-motion: reduce)", 1)[1]
        self.assertIn("animation-name: starTwinkle", reduced)
        self.assertIn("star-delay-190", source)
        stylesheet = (ROOT / "assets" / "flash-fallen-hero.css").read_text(encoding="utf-8")
        self.assertIn("html[data-flash-motion-mode=\"reduced\"] .hero-inline-art .star-a", stylesheet)
        self.assertIn("animation-delay: -0.92s !important", stylesheet)

    def test_origin_system_theme_is_linked_and_covers_all_site_surfaces(self):
        theme = (ROOT / "assets" / "origin-system-theme.css").read_text(encoding="utf-8")
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        for marker in (
            "--void-black:#040914", "--ion:#42CFEA", "--violet:#9285FF",
            ".primary-navigation a[aria-current=\"location\"]",
            ".telemetry-panel", ".project-card", ".visual-card",
            ".terminal-card", ".connect-section", ".site-footer",
        ):
            self.assertIn(marker, theme)
        self.assertIn("origin-system-theme.css", page)
        self.assertIn("FLASH — Origin System / Void", page)
        self.assertIn("VOID / DEEP SPACE", page)
        self.assertNotIn("VEIL / BLOOD", page)
        self.assertIn('content="#040914"', page)
        self.assertNotIn("#FF3157", theme)

    def test_origin_system_hero_uses_only_cosmic_phase_accents(self):
        _path, _root, source = self.load("assets/flash-fallen-hero.svg")
        stylesheet = (ROOT / "assets" / "flash-fallen-hero.css").read_text(encoding="utf-8")
        script = (ROOT / "script.js").read_text(encoding="utf-8")
        for obsolete in ("#790B28", "#D3133F", "#FF3157", "STALKER PROTOCOL", "Red Veil"):
            self.assertNotIn(obsolete, source + stylesheet)
        for marker in ('data-flash-time-phase="void"', 'data-flash-time-phase="aurora"',
                       'data-flash-time-phase="nova"', "VOID / DEEP SPACE",
                       "VOID / AURORA", "VOID / NOVA"):
            self.assertIn(marker, stylesheet + script)

    def test_origin_system_favicon_and_pwa_manifest_use_cosmic_theme(self):
        favicon = (ROOT / "favicon.svg").read_text(encoding="utf-8")
        manifest = (ROOT / "site.webmanifest").read_text(encoding="utf-8")
        self.assertIn("#142A49", favicon)
        self.assertIn("#42CFEA", favicon)
        self.assertIn('"background_color": "#040914"', manifest)
        self.assertIn('"theme_color": "#0B1930"', manifest)
        self.assertIn("Origin System / Void", manifest)

    def test_orbiter_hud_design_is_applied_across_the_whole_website(self):
        page = (ROOT / "index.html").read_text(encoding="utf-8")
        ui = (ROOT / "assets" / "warframe-orbiter-ui.css").read_text(encoding="utf-8")
        script = (ROOT / "script.js").read_text(encoding="utf-8")
        for marker in (
            "orbiter-statusline", "flash-local-clock", "orbiter-quicknav",
            'data-ui-screen="tactical"', 'data-ui-screen="arsenal"',
            'data-ui-screen="codex"', 'data-ui-screen="foundry"',
            "VOID SIGNAL", "ARSENAL", "CODEX", "FOUNDRY",
        ):
            self.assertIn(marker, page + ui)
        for marker in (
            ".primary-navigation a[aria-current=\"location\"]",
            ".orbiter-quicknav", ".telemetry-panel", ".project-card",
            ".visual-card", ".terminal-card", ".connect-section",
            "clip-path:", "--wf-energy-hot",
        ):
            self.assertIn(marker, ui)
        self.assertIn("flash-local-clock", script)
        self.assertIn("IntersectionObserver", script)

    def test_origin_system_ui_palette_has_no_red_on_gunmetal_accents(self):
        ui = (ROOT / "assets" / "warframe-orbiter-ui.css").read_text(encoding="utf-8")
        theme = (ROOT / "assets" / "origin-system-theme.css").read_text(encoding="utf-8")
        for marker in ("--wf-energy:#42CFEA", "--wf-energy-hot:#7CE8FF",
                       "--wf-violet:#9285FF", "--wf-gold:#D5BB7A"):
            self.assertIn(marker, ui)
        for obsolete in ("--wf-red", "#FF3157", "#C4163D", "#E51A45", "#F32650", "hue-rotate(320deg)", "hue-rotate(325deg)", "sepia(1)"):
            self.assertNotIn(obsolete, ui + theme)
        base = (ROOT / "styles.css").read_text(encoding="utf-8")
        self.assertIn("--ion: #42CFEA", base)
        self.assertNotIn("--garnet-bright", base)

    def test_orbiter_ui_has_mobile_navigation_and_reduced_motion_support(self):
        ui = (ROOT / "assets" / "warframe-orbiter-ui.css").read_text(encoding="utf-8")
        self.assertIn("@media (max-width:720px)", ui)
        self.assertIn(".primary-navigation.is-open", ui)
        self.assertIn("@media (prefers-reduced-motion:reduce)", ui)
        self.assertIn("transition-duration:.72s !important", ui)

    def test_orbiter_navigation_uses_one_scroll_observer(self):
        script = (ROOT / "script.js").read_text(encoding="utf-8")
        self.assertEqual(script.count("new IntersectionObserver"), 1)
        self.assertIn('setAttribute("aria-current", "location")', script)
        self.assertIn('getAttribute("href")', script)


    def test_site_art_palette_has_no_garnet_or_red_tint_leftovers(self):
        paths = (
            "styles.css",
            "assets/origin-system-theme.css",
            "assets/warframe-orbiter-ui.css",
            "assets/flash-3d-badges.svg",
            "assets/flash-skill-insignia.svg",
            "assets/flash-live-telemetry.svg",
            "assets/flash-silver-divider.svg",
        )
        source = "\\n".join((ROOT / path).read_text(encoding="utf-8") for path in paths)
        for obsolete in ("#5D2037", "#78505D", "#673149", "#8D718C",
                         "hue-rotate(320deg)", "hue-rotate(325deg)", "sepia(1)",
                         "Stalker red family", "--garnet-bright",
                         "rgba(26,32,34,.78)", "rgba(19,24,25,.96)"):
            self.assertNotIn(obsolete, source)

    def test_visual_only_readme_keeps_the_requested_dashboard_windows(self):
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for marker in (
            "./assets/flash-fallen-hero.svg",
            "./assets/flash-live-telemetry.svg",
            "./profile-3d-contrib/profile-fallen-silver.svg",
            "./assets/flash-badgemaxxer-credits.svg",
            "./assets/flash-badgemaxxer-credits-mobile.svg",
            "./assets/flash-3d-badges.svg",
            "./assets/flash-skill-insignia.svg",
            "./assets/flash-fallen-footer.svg",
        ):
            self.assertIn(marker, readme)
        for obsolete in ("OPERATOR BRIEFING", "SECURITY // DATA BOUNDARIES",
                         "RIGHTS // OWNERSHIP PROTOCOL", "The repository is public.",
                         "The Fallen Silver profile is composed"):
            self.assertNotIn(obsolete, readme)


if __name__ == "__main__":
    unittest.main()
