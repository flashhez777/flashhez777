#!/usr/bin/env python3
"""Regression tests for the credited Discord profile decoration artwork."""
from __future__ import annotations

import base64
import unittest
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

from PIL import Image, ImageStat

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
AVATAR = ASSETS / "rockykln-avatar.webp"
PROFILE_AVATARS = {
    "shadowClip": ASSETS / "shadow-avatar.webp",
    "weptClip": ASSETS / "wept-avatar.webp",
    "rockyClip": AVATAR,
}
SVG_FILES = (
    ASSETS / "flash-badgemaxxer-credits.svg",
    ASSETS / "flash-badgemaxxer-credits-mobile.svg",
)
WEBP_FILES = (
    (ASSETS / "flash-badgemaxxer-credits-animated.webp", (2800, 680)),
    (ASSETS / "flash-badgemaxxer-credits-mobile-animated.webp", (1560, 2100)),
)
README = ROOT / "README.md"
BUILDER = ROOT / "scripts" / "build_discord_profile_decorations.py"
SVG_NS = "{http://www.w3.org/2000/svg}"


def embedded_profile_avatar(svg_path: Path, clip_id: str) -> bytes:
    root = ET.parse(svg_path).getroot()
    images = [
        element for element in root.iter(SVG_NS + "image")
        if element.get("clip-path") == f"url(#{clip_id})"
    ]
    if len(images) != 1:
        raise AssertionError(
            f"{svg_path.name}: expected one {clip_id} portrait, found {len(images)}"
        )
    href = images[0].get("href") or images[0].get("{http://www.w3.org/1999/xlink}href")
    if not href or not href.startswith("data:image/webp;base64,"):
        raise AssertionError(
            f"{svg_path.name}: {clip_id} portrait is not an embedded WebP."
        )
    return base64.b64decode(href.split(",", 1)[1], validate=True)


def embedded_rocky_avatar(svg_path: Path) -> bytes:
    """Retain the original Rocky test helper name."""
    return embedded_profile_avatar(svg_path, "rockyClip")


class ProfileDecorationTests(unittest.TestCase):
    def test_source_avatar_is_full_resolution_blue_webp(self) -> None:
        self.assertTrue(AVATAR.is_file(), "Rocky source avatar is missing.")
        with Image.open(AVATAR) as avatar:
            self.assertEqual(avatar.format, "WEBP")
            self.assertGreaterEqual(avatar.width, 256)
            self.assertGreaterEqual(avatar.height, 256)
            red, _green, blue = ImageStat.Stat(avatar.convert("RGB")).mean
            self.assertGreater(blue, red, "The original blue profile-picture palette was lost.")

    def test_both_svgs_embed_the_exact_source_avatar(self) -> None:
        source_bytes = AVATAR.read_bytes()
        for svg_path in SVG_FILES:
            with self.subTest(svg=svg_path.name):
                self.assertEqual(embedded_rocky_avatar(svg_path), source_bytes)

    def test_both_svgs_restore_blue_overlay_and_card_accents(self) -> None:
        for svg_path in SVG_FILES:
            with self.subTest(svg=svg_path.name):
                root = ET.parse(svg_path).getroot()
                gradient_ids = {node.get("id") for node in root.iter() if node.get("id")}
                self.assertIn("rockyBlue", gradient_ids)
                self.assertIn("rockyBlueOverlay", gradient_ids)
                overlays = [
                    node for node in root.iter(SVG_NS + "circle")
                    if node.get("clip-path") == "url(#rockyClip)"
                    and node.get("fill") == "url(#rockyBlueOverlay)"
                ]
                self.assertEqual(len(overlays), 1)
                text = svg_path.read_text(encoding="utf-8")
                self.assertNotIn("rockyAsh", text)
                self.assertIn('stroke="url(#rockyBlue)"', text)

    def test_shadow_and_wept_source_avatars_are_valid_and_match_both_svgs(self) -> None:
        for clip_id, avatar_path in (
            ("shadowClip", PROFILE_AVATARS["shadowClip"]),
            ("weptClip", PROFILE_AVATARS["weptClip"]),
        ):
            with self.subTest(profile=clip_id):
                with Image.open(avatar_path) as avatar:
                    self.assertEqual(avatar.format, "WEBP")
                    self.assertGreaterEqual(avatar.width, 64)
                    self.assertGreaterEqual(avatar.height, 64)
                    self.assertNotEqual(avatar.convert("RGBA").getchannel("A").getextrema(), (0, 0))
                source_bytes = avatar_path.read_bytes()
                for svg_path in SVG_FILES:
                    with self.subTest(svg=svg_path.name):
                        self.assertEqual(
                            embedded_profile_avatar(svg_path, clip_id),
                            source_bytes,
                        )

    def test_shadow_has_garnet_portrait_overlay_and_gradient_typography(self) -> None:
        for svg_path in SVG_FILES:
            with self.subTest(svg=svg_path.name):
                root = ET.parse(svg_path).getroot()
                ids = {node.get("id") for node in root.iter() if node.get("id")}
                self.assertIn("shadowAccent", ids)
                self.assertIn("shadowFont", ids)
                self.assertIn("shadowCardOverlay", ids)
                self.assertIn("shadowPortraitOverlay", ids)
                source = svg_path.read_text(encoding="utf-8")
                self.assertIn('fill="url(#shadowPortraitOverlay)"', source)
                self.assertEqual(source.count('fill="url(#shadowFont)"'), 1)
                self.assertIn('fill="#FFD4DC"', source)
                self.assertIn("#E53B56", source)
                self.assertIn("github.com/ItzMeShadow999", source)

    def test_wept_has_white_portrait_frame_and_white_typography(self) -> None:
        for svg_path in SVG_FILES:
            with self.subTest(svg=svg_path.name):
                root = ET.parse(svg_path).getroot()
                ids = {node.get("id") for node in root.iter() if node.get("id")}
                self.assertIn("weptAccent", ids)
                self.assertIn("weptFont", ids)
                self.assertIn("weptCardOverlay", ids)
                self.assertIn("weptPortraitOverlay", ids)
                source = svg_path.read_text(encoding="utf-8")
                self.assertIn('fill="url(#weptPortraitOverlay)"', source)
                self.assertEqual(source.count('fill="url(#weptFont)"'), 1)
                self.assertIn("#FFFFFF", source)
                self.assertIn("#EAF4FF", source)
                self.assertNotIn("#D5B8DE", source)
                self.assertNotIn("#B892C9", source)
                self.assertNotIn("#806C98", source)

    def test_original_shadow_and_wept_collectible_decorations_are_kept_in_the_build_pipeline(self) -> None:
        builder_source = BUILDER.read_text(encoding="utf-8")
        workflow_source = (ROOT / ".github" / "workflows" / "fetch-shadow-discord-decoration.yml").read_text(encoding="utf-8")
        for profile in ("Shadow", "wept", "rockykln"):
            self.assertIn(f'"{profile}"', builder_source)
        self.assertIn("[1:v]", builder_source)
        self.assertIn("[2:v]", builder_source)
        self.assertIn("[3:v]", builder_source)
        self.assertIn("collectibles-shop/1144058844004233369/animated", workflow_source)
        self.assertIn("collectibles-shop/1538991362601656420/animated", workflow_source)
        self.assertIn("collectibles-shop/1207047808838799410/animated", workflow_source)

    def test_svg_ids_are_unique(self) -> None:
        for svg_path in SVG_FILES:
            with self.subTest(svg=svg_path.name):
                root = ET.parse(svg_path).getroot()
                ids = [node.get("id") for node in root.iter() if node.get("id")]
                duplicates = [value for value, count in Counter(ids).items() if count > 1]
                self.assertEqual(duplicates, [], f"Duplicate IDs: {duplicates}")

    def test_animation_builder_never_desaturates_rocky(self) -> None:
        source = BUILDER.read_text(encoding="utf-8")
        self.assertNotIn("ImageOps", source)
        self.assertNotIn("hue=s=0", source)
        self.assertNotIn("desaturate_rocky_portrait", source)
        self.assertIn("validate_rocky_avatar_asset", source)
        self.assertIn("validate_embedded_rocky_avatar", source)
        self.assertIn("validate_embedded_profile_avatar", source)

    def test_card_source_retains_rocky_blue_text_and_palette(self) -> None:
        for svg_path in SVG_FILES:
            with self.subTest(svg=svg_path.name):
                source = svg_path.read_text(encoding="utf-8")
                self.assertIn('id="rockyBlueFont"', source)
                self.assertEqual(source.count('fill="url(#rockyBlueFont)"'), 1)
                self.assertIn('fill="#B8E5FF"', source)
                self.assertIn("#55B9FF", source)
                self.assertIn("github.com/Rockykln", source)


    def test_text_geometry_uses_readable_font_metrics(self) -> None:
        expected = {
            "flash-badgemaxxer-credits.svg": {
                "Shadow": (52.8, 0.25),
                "wept": (52.8, 0.30),
                "rockykln": (50.6, 0.20),
                "github.com/ItzMeShadow999": (16.0, 0.15),
                "github.com/Rockykln": (16.0, 0.10),
            },
            "flash-badgemaxxer-credits-mobile.svg": {
                "Shadow": (61.6, 0.25),
                "wept": (61.6, 0.30),
                "rockykln": (59.4, 0.20),
                "github.com/ItzMeShadow999": (17.6, 0.20),
                "github.com/Rockykln": (17.6, 0.20),
            },
        }
        for svg_path in SVG_FILES:
            with self.subTest(svg=svg_path.name):
                root = ET.parse(svg_path).getroot()
                nodes = {
                    "".join(node.itertext()).strip(): node
                    for node in root.iter(SVG_NS + "text")
                    if "".join(node.itertext()).strip() != "DEV"
                }
                for label, (size, spacing) in expected[svg_path.name].items():
                    node = nodes[label]
                    self.assertAlmostEqual(float(node.get("font-size")), size)
                    self.assertAlmostEqual(float(node.get("letter-spacing")), spacing)
                    self.assertEqual(node.get("font-weight"), "700")
                    self.assertIsNone(node.get("text-rendering"), "Avoid CairoSVG geometricPrecision glyph corruption.")
                    self.assertIn("Arial", node.get("font-family", ""))
                for label in ("github.com/ItzMeShadow999", "github.com/Rockykln"):
                    self.assertNotIn("url(#", nodes[label].get("fill", ""))


    def test_desktop_and_mobile_animated_webp_assets_are_valid(self) -> None:
        for path, expected_size in WEBP_FILES:
            with self.subTest(asset=path.name):
                self.assertTrue(path.is_file(), f"Animated WebP is missing: {path.name}")
                self.assertLess(path.stat().st_size, 8 * 1024 * 1024)
                with Image.open(path) as image:
                    self.assertEqual(image.format, "WEBP")
                    self.assertEqual(image.size, expected_size)
                    self.assertEqual(image.n_frames, 180)
                    self.assertEqual(image.info.get("loop"), 0)

        builder_source = BUILDER.read_text(encoding="utf-8")
        self.assertIn("WEBP_FPS = 12", builder_source)
        self.assertIn("WEBP_QUALITY = 72", builder_source)
        self.assertIn("RENDER_SCALE = 2", builder_source)
        self.assertIn("libwebp_anim", builder_source)
        self.assertIn("inspect_animated_webp", builder_source)

    def test_readme_uses_corrected_animated_webp_assets(self) -> None:
        source = README.read_text(encoding="utf-8")
        self.assertIn('src="./assets/flash-badgemaxxer-credits-animated.webp"', source)
        self.assertIn('srcset="./assets/flash-badgemaxxer-credits-mobile-animated.webp"', source)
        self.assertNotIn('src="./assets/flash-badgemaxxer-credits-animated.png"', source)



if __name__ == "__main__":
    unittest.main(verbosity=2)
