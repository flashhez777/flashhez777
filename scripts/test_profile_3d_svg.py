import datetime as dt
import json
import math
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import profile_svg_engine as engine

NS = "http://www.w3.org/2000/svg"
Q = lambda name: f"{{{NS}}}{name}"


def build_sample(counts=(0, 11)):
    start = dt.date(2025, 11, 30)
    total_days = len(counts)
    first_dow = (start.weekday() + 1) % 7
    week_count = math.ceil((total_days + first_dow) / 7.0)
    dx = 1280 / 64.0
    dy = dx * math.tan(math.radians(30.0))
    offset_x = dx * 7.0
    offset_y = 850 - (week_count + 7) * dy

    cells = []
    for index, count in enumerate(counts):
        day = start + dt.timedelta(days=index)
        week = (index + first_dow) // 7
        dow = (first_dow + index) % 7
        x = round(offset_x + (week - dow) * dx, 2)
        base_y = offset_y + (week + dow) * dy
        cube_height = math.log10(count / 20.0 + 1.0) * 144.0 + 3.0
        y = round(base_y - cube_height, 2)
        level = 0 if count == 0 else 4
        cells.append(
            f'<g transform="translate({x:g} {y:.2f})">'
            f'<rect x="0" y="0" width="18" height="18" class="cont-top-{level}"/>'
            '<rect x="0" y="0" width="18" height="2.6" class="cont-left-0"/>'
            '<rect x="0" y="0" width="18" height="2.6" class="cont-right-0"/>'
            '</g>'
        )

    end = start + dt.timedelta(days=total_days - 1)
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="1280" height="850" '
        'viewBox="0 0 1280 850">'
        '<title>Original</title><desc>Original description</desc>'
        '<style>.fill-fg { fill: #dedbd4; }</style>'
        '<rect x="0" y="0" width="1280" height="850" class="fill-bg"/>'
        '<g>' + ''.join(cells) + '</g>'
        '<g transform="translate(40, 520)">'
        '<g transform="translate(273, 0)">'
        '<rect x="0" y="10" width="20" height="20" fill="#abc123" class="stroke-bg"/>'
        '<text x="26" y="20" class="fill-fg">JavaScript</text>'
        '</g>'
        '<g transform="translate(130, 130)">'
        '<path d="M0,-117A117,117,0,1,1,-97,-65Z" '
        'style="fill: #abc123; stroke: #abc123;">'
        '<title>JavaScript 10</title></path>'
        '</g></g>'
        '<g><text>' + str(sum(counts)) + '</text><text>contributions</text></g>'
        '<text x="1260" y="20">' + start.isoformat() + ' / ' + end.isoformat() + '</text>'
        '</svg>'
    )


class FallenSilverEngineTests(unittest.TestCase):
    def setUp(self):
        self.palette = {"javascript": "#f1e05a"}

    def test_every_cube_is_linked_to_its_exact_utc_date(self):
        output = engine.enhance_svg(build_sample(), self.palette, "flashhez777")
        root = ET.fromstring(output)
        anchors = list(root.iter(Q("a")))
        self.assertEqual(len(anchors), 2)
        self.assertEqual(anchors[0].get("data-date"), "2025-11-30")
        self.assertEqual(anchors[0].get("data-year"), "2025")
        self.assertEqual(anchors[1].get("data-date"), "2025-12-01")
        self.assertIn("from=2025-11-30", anchors[0].get("href"))
        self.assertIn("to=2025-11-30", anchors[0].get("href"))
        self.assertEqual(anchors[0].get("target"), "_blank")
        self.assertEqual(anchors[0].get("rel"), "noopener noreferrer")

    def test_count_is_reconstructed_exactly_from_original_cube_height(self):
        output = engine.enhance_svg(build_sample((0, 11)), self.palette)
        root = ET.fromstring(output)
        cubes = [node for node in root.iter(Q("g")) if node.get("data-date")]
        self.assertEqual([node.get("data-contributions") for node in cubes], ["0", "11"])
        self.assertEqual([node.get("data-contribution-level") for node in cubes], ["0", "4"])
        metadata = root.find(Q("metadata"))
        info = json.loads(metadata.text)
        self.assertEqual(info["totalContributions"], 11)
        self.assertEqual(info["days"], 2)

    def test_tooltip_exposes_year_utc_day_and_time_precision_without_faking_clock_time(self):
        output = engine.enhance_svg(build_sample(), self.palette)
        root = ET.fromstring(output)
        anchor = next(root.iter(Q("a")))
        title = anchor.find(Q("title")).text
        self.assertIn("Year 2025", title)
        self.assertIn("UTC day window", title)
        self.assertIn("does not expose individual event clock times", title)
        self.assertEqual(anchor.find(Q("g")).get("data-time-precision"), "date-only")
        self.assertEqual(anchor.find(Q("g")).get("data-timezone"), "UTC")

    def test_language_slice_legend_and_center_use_palette_and_correct_origin(self):
        output = engine.enhance_svg(build_sample(), self.palette)
        root = ET.fromstring(output)
        path = next(node for node in root.iter(Q("path")) if node.find(Q("title")) is not None)
        self.assertIn("fill: #f1e05a", path.get("style"))
        marker = next(node for node in root.iter(Q("rect")) if "language-marker" in node.get("class", ""))
        self.assertEqual(marker.get("fill"), "#f1e05a")
        center = next(
            node for node in root.iter(Q("g"))
            if node.get("transform") == "translate(130, 130)"
        )
        orbit = next(node for node in center if node.get("class") == "language-orbit")
        self.assertEqual((orbit.get("cx"), orbit.get("cy")), ("0", "0"))
        center_title = next(node for node in center if "language-center-title" in node.get("class", ""))
        self.assertEqual(center_title.get("x"), "0")

    def test_reduced_motion_disables_css_and_smil_animations(self):
        output = engine.enhance_svg(build_sample(), self.palette)
        self.assertIn("@media (prefers-reduced-motion: reduce)", output)
        self.assertIn("animation: none !important", output)
        self.assertIn("animateTransform", output)

    def test_svg_is_well_formed_and_keeps_original_geometry(self):
        source = build_sample()
        output = engine.enhance_svg(source, self.palette)
        root = ET.fromstring(output)
        original_cube_groups = len(engine._calendar_cubes(ET.fromstring(source)))
        new_cube_groups = len(engine._calendar_cubes(root))
        self.assertEqual(original_cube_groups, new_cube_groups)
        self.assertEqual(root.get("viewBox"), "0 0 1511.111111 850")
        self.assertEqual(root.get("data-flash-original-viewbox"), "0 0 1280 850")
        calendar_parent = next(
            node for node in root.iter(Q("g"))
            if any(child.tag == Q("a") and "flash-day-link" in child.get("class", "") for child in list(node))
        )
        self.assertEqual(calendar_parent.get("transform"), "translate(30 78) scale(0.60)")

    def test_calendar_and_total_must_match_one_to_one(self):
        source = build_sample((0, 11)).replace("2025-12-01", "2025-12-02")
        with self.assertRaisesRegex(ValueError, "cubes for"):
            engine.enhance_svg(source, self.palette)

    def test_bad_geometry_fails_closed(self):
        source = build_sample((0, 11)).replace("translate(120 ", "translate(999 ", 1)
        with self.assertRaisesRegex(ValueError, "geometry mismatch"):
            engine.enhance_svg(source, self.palette)

    def test_engine_is_idempotent(self):
        once = engine.enhance_svg(build_sample(), self.palette)
        twice = engine.enhance_svg(once, self.palette)
        self.assertEqual(once, twice)

    def test_exact_graphql_calendar_keeps_large_daily_counts(self):
        calendar = {
            "username": "flashhez777",
            "totalContributions": 100000,
            "daysByDate": {
                "2025-11-30": {"contributionCount": 0, "contributionLevel": 0},
                "2025-12-01": {"contributionCount": 100000, "contributionLevel": 4},
            },
            "source": "GitHub GraphQL ContributionCalendar",
        }
        output = engine.enhance_svg(
            build_sample((0, 100000)), self.palette, "flashhez777", calendar
        )
        root = ET.fromstring(output)
        cubes = [node for node in root.iter(Q("g")) if node.get("data-date")]
        self.assertEqual([node.get("data-contributions") for node in cubes], ["0", "100000"])
        metadata = json.loads(root.find(Q("metadata")).text)
        self.assertEqual(metadata["countSource"], "github-graphql")

    def test_graphql_level_and_geometry_are_checked_against_each_cube(self):
        calendar = {
            "username": "flashhez777",
            "totalContributions": 11,
            "daysByDate": {
                "2025-11-30": {"contributionCount": 0, "contributionLevel": 0},
                "2025-12-01": {"contributionCount": 11, "contributionLevel": 3},
            },
        }
        with self.assertRaisesRegex(ValueError, "level mismatch"):
            engine.enhance_svg(build_sample((0, 11)), self.palette, "flashhez777", calendar)

    def test_graphql_owner_must_match_profile_owner(self):
        calendar = {
            "username": "someone-else",
            "totalContributions": 11,
            "daysByDate": {
                "2025-11-30": {"contributionCount": 0, "contributionLevel": 0},
                "2025-12-01": {"contributionCount": 11, "contributionLevel": 4},
            },
        }
        with self.assertRaisesRegex(ValueError, "owner does not match"):
            engine.enhance_svg(build_sample((0, 11)), self.palette, "flashhez777", calendar)

    def test_root_role_keeps_clickable_cubes_accessible(self):
        root = ET.fromstring(engine.enhance_svg(build_sample(), self.palette))
        self.assertEqual(root.get("role"), "group")
        self.assertTrue(root.get("aria-labelledby"))
        self.assertEqual(len(list(root.iter(Q("a")))), 2)

    def test_palette_loader_rejects_unsafe_colors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "colors.json"
            path.write_text(
                json.dumps(
                    {
                        "JavaScript": "#f1e05a",
                        "Unsafe": "url(javascript:alert(1))",
                        "Python": "rgb(53, 114, 165)",
                    }
                ),
                encoding="utf-8",
            )
            self.assertEqual(
                engine.load_palette(path),
                {"javascript": "#f1e05a", "python": "rgb(53, 114, 165)"},
            )

    def test_4k_uhd_canvas_preserves_original_isometric_viewbox(self):
        root = ET.fromstring(engine.enhance_svg(build_sample(), self.palette))
        self.assertEqual(root.get("width"), "3840")
        self.assertEqual(root.get("height"), "2160")
        self.assertEqual(root.get("viewBox"), "0 0 1511.111111 850")
        self.assertEqual(root.get("data-flash-original-viewbox"), "0 0 1280 850")
        self.assertEqual(root.get("preserveAspectRatio"), "xMidYMid meet")
        self.assertEqual(root.get("data-flash-layout-profile"), "fallen-silver-widescreen-dashboard-v8")
        self.assertEqual(root.get("data-flash-animation-transform-safe"), "true")
        self.assertEqual(root.get("data-flash-render-profile"), "4k-uhd-animated-vector")
        metadata = json.loads(root.find(Q("metadata")).text)
        self.assertEqual(metadata["renderProfile"]["width"], 3840)
        self.assertEqual(metadata["renderProfile"]["height"], 2160)
        self.assertEqual(metadata["renderProfile"]["viewBox"], "0 0 1511.111111 850")
        self.assertEqual(metadata["dashboardLayout"]["profile"], "16:9 widescreen dashboard")
        self.assertTrue(metadata["dashboardLayout"]["animationTransformSafe"])

    def test_each_day_cube_has_staggered_indefinite_float_animation(self):
        root = ET.fromstring(engine.enhance_svg(build_sample((0, 11)), self.palette))
        cubes = [node for node in root.iter(Q("g")) if node.get("data-date")]
        self.assertEqual(len(cubes), 2)
        animations = [
            next(child for child in cube if child.tag == Q("animateTransform"))
            for cube in cubes
        ]
        self.assertEqual(len({animation.get("id") for animation in animations}), 2)
        self.assertTrue(all(animation.get("repeatCount") == "indefinite" for animation in animations))
        self.assertTrue(all(animation.get("additive") == "sum" for animation in animations))
        self.assertNotEqual(animations[0].get("begin"), animations[1].get("begin"))
        self.assertTrue(all(animation.get("type") == "translate" for animation in animations))


    def test_output_is_4k_animated_and_uses_discord_default_font_stack(self):
        output = engine.enhance_svg(build_sample(), self.palette, "flashhez777")
        root = ET.fromstring(output)
        self.assertEqual(root.get("width"), "3840")
        self.assertEqual(root.get("height"), "2160")
        self.assertIn("gg sans", root.get("style", ""))
        style = root.find(Q("style")).text
        self.assertIn("@keyframes flashDayMotion", style)
        self.assertIn("animation: flashDayMotion 12s ease-in-out infinite", style)
        cube_css = style.split(".flash-day-cube {", 1)[1].split("}", 1)[0]
        motion_css = style.split("@keyframes flashDayMotion", 1)[1].split("@keyframes flashRadarBreath", 1)[0]
        self.assertNotIn("transform", cube_css + motion_css)
        self.assertIn("opacity: 1", motion_css)
        self.assertIn("prefers-reduced-motion: reduce", style)

    def test_font_scaling_and_visibility_are_high_contrast_and_idempotent(self):
        source = build_sample().replace(
            "</svg>",
            '<text id="font-probe" x="30" y="40" font-size="6px" '
            'class="fill-weak">Readable</text></svg>',
        )
        once = engine.enhance_svg(source, self.palette)
        root = ET.fromstring(once)
        probe = next(node for node in root.iter(Q("text")) if node.get("id") == "font-probe")
        self.assertEqual(probe.get("data-flash-base-font-size"), "6px")
        self.assertEqual(probe.get("font-size"), "8px")
        self.assertEqual(probe.get("font-family"), "'gg sans','Helvetica Neue',Helvetica,Arial,sans-serif")
        self.assertEqual(probe.get("font-weight"), "600")
        self.assertEqual(probe.get("font-style"), "normal")
        self.assertEqual(probe.get("visibility"), "visible")
        self.assertEqual(probe.get("fill-opacity"), "1")
        self.assertIn("flash-readable-text", probe.get("class", ""))
        self.assertFalse(any(
            child.tag == Q("animate") and child.get("attributeName") == "fill-opacity"
            for child in probe
        ))
        self.assertEqual(root.get("data-flash-font-scaling"), "1.20")
        self.assertEqual(root.get("data-flash-font-showing"), "high-contrast-visible")
        self.assertEqual(root.get("data-flash-cube-visibility"), "all-levels-visible")
        metadata = json.loads(root.find(Q("metadata")).text)
        self.assertEqual(metadata["typography"]["font_scaling"], 1.2)
        self.assertEqual(metadata["typography"]["font_minimum_px"], 8.0)
        self.assertIn("high-contrast", metadata["typography"]["font_showing"])
        style = root.find(Q("style")).text
        self.assertIn(".fill-weak {", style)
        self.assertIn("fill: #B0A3B5 !important", style)
        self.assertIn("fill: #4B4853 !important", style)
        self.assertEqual(once, engine.enhance_svg(once, self.palette))


    def test_all_five_contribution_levels_have_visible_face_colors_and_outlines(self):
        root = ET.fromstring(engine.enhance_svg(build_sample((0, 11)), self.palette))
        style = root.find(Q("style")).text
        palette = ("#4B4853", "#5D5966", "#827D8A", "#B5AFBC", "#EEE8F0")
        for level, color in enumerate(palette):
            self.assertIn(f".cont-top-{level} {{ fill: {color} !important;", style)
            self.assertIn(f".cont-left-{level} {{", style)
            self.assertIn(f".cont-right-{level} {{", style)
        self.assertIn("stroke: #8C8694 !important", style)
        self.assertEqual(root.get("data-flash-cube-visibility"), "all-levels-visible")
        metadata = json.loads(root.find(Q("metadata")).text)
        self.assertEqual(metadata["contribution_palette"]["zero_activity"], "#4B4853")
        self.assertIn("outlined", metadata["contribution_palette"]["zero_activity_faces"])


    def test_css_float_never_overrides_each_svg_cube_translate(self):
        output = engine.enhance_svg(build_sample((0, 11)), self.palette)
        root = ET.fromstring(output)
        day_group = next(node for node in root.iter(Q("g")) if node.get("data-date") == "2025-11-30")
        self.assertEqual(day_group.get("transform"), "translate(140 154.18)")
        animation = next(child for child in day_group if child.tag == Q("animateTransform"))
        self.assertEqual(animation.get("additive"), "sum")
        style = root.find(Q("style")).text
        cube_css = style.split(".flash-day-cube {", 1)[1].split("}", 1)[0]
        motion_css = style.split("@keyframes flashDayMotion", 1)[1].split("@keyframes flashRadarBreath", 1)[0]
        self.assertNotIn("transform", cube_css + motion_css)
        self.assertEqual(root.get("data-flash-animation-transform-safe"), "true")

    def test_dashboard_panels_are_present_and_layout_is_idempotent(self):
        once = engine.enhance_svg(build_sample(), self.palette)
        root = ET.fromstring(once)
        layout = next(
            node for node in root.iter(Q("g"))
            if node.get("id") == "flash-dashboard-layout-v8"
        )
        labels = [node.text for node in layout.iter(Q("text"))]
        self.assertIn("CONTRIBUTION FIELD", labels)
        self.assertIn("REPOSITORY SIGNAL", labels)
        self.assertIn("LANGUAGE PROFILE", labels)
        self.assertIn("PROFILE TOTALS", labels)
        self.assertEqual(once, engine.enhance_svg(once, self.palette))

if __name__ == "__main__":
    unittest.main()
