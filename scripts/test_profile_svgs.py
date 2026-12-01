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

    def test_fallen_hero_uses_one_embedded_background_and_no_external_images(self):
        _path, root, _ = self.load("assets/flash-fallen-hero.svg")
        images = [node for node in root.iter(Q("image"))]
        self.assertEqual(len(images), 1)
        href = images[0].get("href")
        self.assertIsNotNone(href)
        self.assertTrue(href.startswith("data:image/webp;base64,"))
        self.assertGreater(len(href), 8000)
        self.assertFalse(href.startswith("./"))
        self.assertFalse(href.startswith("https://"))

    def test_fallen_hero_does_not_draw_a_duplicate_halo_over_the_source_art(self):
        _path, root, source = self.load("assets/flash-fallen-hero.svg")
        self.assertNotIn('class="halo-motion"', source)
        self.assertNotIn('id="floatingFeather"', source)
        self.assertEqual(len(root.findall(f".//{Q('image')}")), 1)

    def test_fallen_hero_animation_preserves_source_art_and_reduced_motion(self):
        _path, root, source = self.load("assets/flash-fallen-hero.svg")
        self.assertIn("flashHeroGrade", source)
        self.assertIn("prefers-reduced-motion: reduce", source)
        self.assertIn("animation: none !important", source)
        self.assertIn("hero-art", source)

    def test_fallen_silver_cube_animation_does_not_override_source_positions(self):
        _path, root, source = self.load("profile-3d-contrib/profile-fallen-silver.svg")
        style = next(node.text or "" for node in root.iter(Q("style")))
        cube_css = style.split(".flash-day-cube {", 1)[1].split("}", 1)[0]
        motion_css = style.split("@keyframes flashDayMotion", 1)[1].split("@keyframes flashRadarBreath", 1)[0]
        self.assertNotIn("transform", cube_css + motion_css)
        self.assertEqual(source.count('class="flash-day-link"'), 365)
        self.assertEqual(len([node for node in root.iter() if node.get("data-date")]), 730)


if __name__ == "__main__":
    unittest.main()
