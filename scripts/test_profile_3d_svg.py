import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import enhance_profile_3d_svg as enhancer


SAMPLE = """<svg xmlns="http://www.w3.org/2000/svg" width="520" height="260" viewBox="0 0 520 260">
<style>.fill-fg { fill: #dedbd4; }</style>
<rect x="0" y="0" width="520" height="260"/>
<g transform="translate(130, 130)">
<path d="M0,-117A117,117,0,1,1,-97,-65Z" style="fill: #abc123;" class="stroke-bg" stroke-width="2px"><title>JavaScript 42</title></path>
<path d="M0,-117A117,117,0,1,1,-97,-65Z" style="fill: #3572A5;" class="stroke-bg" stroke-width="2px"><title>Python 12</title></path>
</g>
<g transform="translate(273, 0)">
<rect x="0" y="10" width="20" height="20" fill="#abc123" class="stroke-bg"/>
<rect x="0" y="40" width="20" height="20" fill="#3572A5" class="stroke-bg"/>
<text x="26" y="20" class="fill-fg">JavaScript<animate attributeName="fill-opacity" values="0;1" dur="3s"/></text>
<text x="26" y="50" class="fill-fg">Python<animate attributeName="fill-opacity" values="0;1" dur="3s"/></text>
</g>
<g transform="translate(120 200)"><rect x="0" y="0" width="18" height="18" class="cont-top-2"/></g>
<g transform="translate(140 210)"><rect x="0" y="0" width="18" height="18" class="cont-top-4"/></g>
</svg>"""


class FallenSilverEnhancerTests(unittest.TestCase):
    def setUp(self):
        self.palette = {"javascript": "#f1e05a", "python": "#3572A5"}

    def test_language_slices_use_language_palette(self):
        output = enhancer.enhance_svg(SAMPLE, self.palette)
        self.assertIn('data-language="JavaScript"', output)
        self.assertIn('style="fill: #f1e05a; stroke: #f1e05a; stroke-linejoin: round;"', output)
        self.assertIn('data-language="Python"', output)
        self.assertIn('fill: #3572A5', output)

    def test_legend_markers_and_labels_match_slice_colors(self):
        output = enhancer.enhance_svg(SAMPLE, self.palette)
        self.assertIn('fill="#f1e05a" class="stroke-bg language-marker"', output)
        self.assertIn('class="fill-fg language-label" data-language="JavaScript" fill="#f1e05a"', output)

    def test_duplicate_upstream_colors_keep_language_marker_order(self):
        sample = SAMPLE.replace('style="fill: #3572A5;"', 'style="fill: #abc123;"')
        sample = sample.replace('fill="#3572A5"', 'fill="#abc123"')
        output = enhancer.enhance_svg(sample, self.palette)
        markers = re.findall(r'<rect\b[^>]*class="stroke-bg language-marker"[^>]*>', output)
        self.assertEqual(len(markers), 2)
        self.assertIn('fill="#f1e05a"', markers[0])
        self.assertIn('fill="#3572A5"', markers[1])

    def test_language_orbit_and_center_labels_are_added(self):
        output = enhancer.enhance_svg(SAMPLE, self.palette)
        self.assertIn('id="flash-language-spectrum"', output)
        self.assertIn('class="language-orbit"', output)
        self.assertIn('LANGUAGE</text>', output)
        self.assertIn('STACK / ACTIVE</text>', output)

    def test_selected_contribution_cubes_get_staggered_motion(self):
        output = enhancer.enhance_svg(SAMPLE, self.palette)
        self.assertEqual(output.count('class="flash-contrib-pulse"'), 2)
        self.assertIn("@keyframes flashCubePulse", output)

    def test_motion_respects_reduced_motion_preference(self):
        output = enhancer.enhance_svg(SAMPLE, self.palette)
        self.assertIn("@media (prefers-reduced-motion:reduce)", output)
        self.assertIn("animation:none !important", output)

    def test_unmapped_language_keeps_upstream_language_color(self):
        sample = SAMPLE.replace("JavaScript 42", "UnlistedLang 42").replace("#abc123", "#123456")
        output = enhancer.enhance_svg(sample, self.palette)
        self.assertIn('style="fill: #123456; stroke: #123456; stroke-linejoin: round;"', output)

    def test_enhancement_is_idempotent(self):
        once = enhancer.enhance_svg(SAMPLE, self.palette)
        twice = enhancer.enhance_svg(once, self.palette)
        self.assertEqual(once, twice)

    def test_enhanced_svg_remains_well_formed_xml(self):
        output = enhancer.enhance_svg(SAMPLE, self.palette)
        root = ET.fromstring(output)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertIsNotNone(root.find(".//{http://www.w3.org/2000/svg}defs"))

    def test_palette_loader_rejects_non_hex_and_non_rgb_colors(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "colors.json"
            path.write_text(json.dumps({"JavaScript": "#f1e05a", "Bad": "url(javascript:alert(1))"}), encoding="utf-8")
            self.assertEqual(enhancer.load_palette(path), {"javascript": "#f1e05a"})


if __name__ == "__main__":
    unittest.main()
