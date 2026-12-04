import datetime as dt
import json
import math
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import parse_qs, urlparse

import profile_svg_engine as engine


SVG_NS = "http://www.w3.org/2000/svg"
Q = lambda name: f"{{{SVG_NS}}}{name}"
LEVEL_NAMES = {
    0: "NONE",
    1: "FIRST_QUARTILE",
    2: "SECOND_QUARTILE",
    3: "THIRD_QUARTILE",
    4: "FOURTH_QUARTILE",
}


def make_calendar(counts=(0, 12, 4), start=dt.date(2025, 11, 30)):
    days = []
    for index, count in enumerate(counts):
        level = 0 if count == 0 else min(4, max(1, index))
        days.append({
            "date": (start + dt.timedelta(days=index)).isoformat(),
            "contributionCount": count,
            "contributionLevel": LEVEL_NAMES[level],
        })
    payload = {
        "username": "flashhez777",
        "totalContributions": sum(counts),
        "days": days,
    }
    with TemporaryDirectory() as directory:
        path = Path(directory) / "calendar.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        calendar = engine.load_calendar_data(path)
    return payload, calendar


def make_svg(counts=(0, 12, 4), start=dt.date(2025, 11, 30)):
    width, height = 1280, 850
    dx = width / 64.0
    dy = dx * math.tan(math.radians(30.0))
    first_dow = (start.weekday() + 1) % 7
    week_count = math.ceil((len(counts) + first_dow) / 7.0)
    offset_x = dx * 7.0
    offset_y = height - (week_count + 7) * dy

    cubes = []
    for index, count in enumerate(counts):
        day = start + dt.timedelta(days=index)
        week = (index + first_dow) // 7
        weekday = (first_dow + index) % 7
        base_x = offset_x + (week - weekday) * dx
        base_y = offset_y + (week + weekday) * dy
        cube_height = math.log10(count / 20.0 + 1.0) * 144.0 + 3.0
        level = 0 if count == 0 else min(4, max(1, index))
        cubes.append(
            f'<g transform="translate({base_x:.2f} {base_y - cube_height:.2f})">'
            f'<rect x="0" y="0" width="18" height="18" class="cont-top-{level}"/>'
            '<rect x="0" y="0" width="18" height="2.6" class="cont-left-0"/>'
            '<rect x="0" y="0" width="18" height="2.6" class="cont-right-0"/>'
            '</g>'
        )

    end = start + dt.timedelta(days=len(counts) - 1)
    return (
        f'<svg xmlns="{SVG_NS[1:-1]}" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        '<style>.fill-fg{fill:#dedbd4}</style>'
        '<g id="contribution-cubes">' + "".join(cubes) + '</g>'
        '<g transform="translate(130, 130)">'
        '<path d="M0,-100A100,100,0,1,1,-1,-100Z" '
        'style="fill:#abc123;stroke:#abc123"><title>JavaScript 42</title></path>'
        '</g>'
        '<g transform="translate(273, 0)">'
        '<rect x="0" y="10" width="20" height="20" fill="#abc123" class="stroke-bg"/>'
        '<text x="26" y="20" class="fill-fg">JavaScript</text>'
        '</g>'
        '<g><text>16</text><text>contributions</text></g>'
        f'<text>{start.isoformat()} / {end.isoformat()}</text>'
        '</svg>'
    )


class ProfileSvgEngineTests(unittest.TestCase):
    def setUp(self):
        self.payload, self.calendar = make_calendar()
        self.source = make_svg()
        self.palette = {"javascript": "#f1e05a"}

    def render(self, source=None, calendar=None):
        return engine.enhance_svg(
            source if source is not None else self.source,
            self.palette,
            "flashhez777",
            calendar if calendar is not None else self.calendar,
        )

    def test_every_cube_has_exact_date_year_count_and_utc_day_window(self):
        output = self.render()
        root = ET.fromstring(output)
        anchors = [
            node for node in root.iter(Q("a"))
            if "flash-day-link" in node.get("class", "").split()
        ]
        self.assertEqual(len(anchors), len(self.payload["days"]))

        for index, (anchor, day) in enumerate(zip(anchors, self.payload["days"])):
            date = dt.date.fromisoformat(day["date"])
            expected_label = (
                f"{date.strftime('%A, %B %d, %Y')} | Year {date.year} | "
                f"{day['contributionCount']} contributions | "
            )
            self.assertEqual(anchor.get("data-date"), day["date"])
            self.assertEqual(anchor.get("data-year"), str(date.year))
            self.assertIn(expected_label, anchor.get("aria-label", ""))
            self.assertIn("UTC day window: 00:00–23:59", anchor.get("aria-label", ""))
            self.assertIn("does not expose individual event clock times", anchor.get("aria-label", ""))

            title = anchor.find(Q("title"))
            self.assertIsNotNone(title)
            self.assertEqual(title.text, anchor.get("aria-label"))
            description = anchor.find(Q("desc"))
            self.assertIsNotNone(description)

            cube = next(child for child in list(anchor) if child.tag == Q("g"))
            self.assertEqual(cube.get("data-date"), day["date"])
            self.assertEqual(cube.get("data-year"), str(date.year))
            self.assertEqual(cube.get("data-contributions"), str(day["contributionCount"]))
            self.assertEqual(cube.get("data-contribution-level"), str(index if index else 0))
            self.assertEqual(cube.get("data-timezone"), "UTC")
            self.assertEqual(cube.get("data-time-precision"), "date-only")
            self.assertEqual(cube.get("data-time-window"), "00:00-23:59 UTC")

    def test_each_day_link_targets_exact_github_profile_date_filter(self):
        root = ET.fromstring(self.render())
        anchors = [
            node for node in root.iter(Q("a"))
            if "flash-day-link" in node.get("class", "").split()
        ]
        for anchor, day in zip(anchors, self.payload["days"]):
            parsed = urlparse(anchor.get("href", ""))
            query = parse_qs(parsed.query)
            self.assertEqual(parsed.scheme, "https")
            self.assertEqual(parsed.netloc, "github.com")
            self.assertEqual(parsed.path, "/flashhez777")
            self.assertEqual(query.get("tab"), ["overview"])
            self.assertEqual(query.get("from"), [day["date"]])
            self.assertEqual(query.get("to"), [day["date"]])
            self.assertEqual(anchor.get("target"), "_blank")
            self.assertEqual(anchor.get("rel"), "noopener noreferrer")

    def test_graphql_calendar_and_svg_are_synchronized_one_to_one(self):
        root = ET.fromstring(self.render())
        metadata = root.find(Q("metadata"))
        self.assertIsNotNone(metadata)
        data = json.loads(metadata.text)
        self.assertEqual(data["engine"], engine.ENGINE_MARKER)
        self.assertEqual(data["source"], "GitHub GraphQL ContributionCalendar")
        self.assertEqual(data["countSource"], "github-graphql")
        self.assertEqual(data["days"], len(self.payload["days"]))
        self.assertEqual(data["totalContributions"], self.payload["totalContributions"])
        self.assertEqual(data["dateStart"], self.payload["days"][0]["date"])
        self.assertEqual(data["dateEnd"], self.payload["days"][-1]["date"])
        self.assertEqual(data["timezone"], "UTC")
        self.assertEqual(data["timePrecision"], "date-only")

        cubes = engine._calendar_cubes(root)
        self.assertEqual(len(cubes), len(self.payload["days"]))
        self.assertEqual(
            sum(int(group.get("data-contributions", "0")) for group in root.iter(Q("g"))),
            self.payload["totalContributions"],
        )

    def test_language_palette_and_center_geometry_remain_present(self):
        root = ET.fromstring(self.render())
        path = next(
            node for node in root.iter(Q("path"))
            if node.find(Q("title")) is not None
            and node.find(Q("title")).text == "JavaScript 42"
        )
        self.assertEqual(engine._style_map(path.get("style", "")).get("fill"), "#f1e05a")
        self.assertIn("language-slice", path.get("class", "").split())

        center = next(
            node for node in root.iter(Q("g"))
            if node.get("transform") == "translate(130, 130)"
        )
        orbit = center.find(Q("circle"))
        self.assertIsNotNone(orbit)
        self.assertEqual(orbit.get("cx"), "0")
        self.assertEqual(orbit.get("cy"), "0")
        self.assertTrue(any(
            node.tag == Q("text") and node.text == "LANGUAGE"
            for node in list(center)
        ))

    def test_live_language_data_replaces_upstream_chart_and_is_source_verified(self):
        language_data = {
            "schemaVersion": 1,
            "source": "GitHub REST Languages API",
            "username": "flashhez777",
            "updatedAt": "2026-12-04T10:00:00Z",
            "repositoryPolicy": "public-owned-non-fork",
            "repositoriesDiscovered": 2,
            "repositoriesScanned": 2,
            "repositoriesMissingDuringScan": 0,
            "totalBytes": 4000,
            "languageCount": 2,
            "languages": [
                {"name": "Python", "bytes": 3000, "sharePercent": 75.0},
                {"name": "JavaScript", "bytes": 1000, "sharePercent": 25.0},
            ],
        }
        output = engine.enhance_svg(
            self.source, self.palette, "flashhez777", self.calendar, language_data
        )
        root = ET.fromstring(output)
        panel = next(
            node for node in root.iter(Q("g"))
            if node.get("id") == "flash-live-language-panel-v1"
        )
        names = {
            node.get("data-language")
            for node in panel.iter()
            if node.get("data-language")
        }
        self.assertIn("Python", names)
        self.assertIn("JavaScript", names)
        metadata = json.loads(root.find(Q("metadata")).text)
        self.assertEqual(metadata["languageSlices"], 2)
        self.assertEqual(metadata["languageProfile"]["updatedAt"], language_data["updatedAt"])
        self.assertEqual(metadata["languageProfile"]["totalBytes"], 4000)
        summary = engine.validate_svg_output(
            root, "flashhez777", self.calendar, language_data
        )
        self.assertEqual(summary["totalContributions"], self.payload["totalContributions"])

    def test_live_language_data_fails_closed_on_percentage_mismatch(self):
        language_data = {
            "schemaVersion": 1,
            "source": "GitHub REST Languages API",
            "username": "flashhez777",
            "updatedAt": "2026-12-04T10:00:00Z",
            "repositoryPolicy": "public-owned-non-fork",
            "repositoriesDiscovered": 1,
            "repositoriesScanned": 1,
            "repositoriesMissingDuringScan": 0,
            "totalBytes": 100,
            "languageCount": 1,
            "languages": [{"name": "Python", "bytes": 100, "sharePercent": 10.0}],
        }
        with self.assertRaisesRegex(ValueError, "percentage does not reconcile"):
            engine.enhance_svg(
                self.source, self.palette, "flashhez777", self.calendar, language_data
            )

    def test_engine_is_idempotent_and_does_not_create_nested_links(self):
        once = self.render()
        twice = self.render(source=once)
        root = ET.fromstring(twice)
        links = [
            node for node in root.iter(Q("a"))
            if "flash-day-link" in node.get("class", "").split()
        ]
        self.assertEqual(len(links), len(self.payload["days"]))
        for link in links:
            self.assertFalse(any(desc.tag == Q("a") for desc in link.iter()))
        self.assertEqual(twice.count(engine.ENGINE_MARKER), 2)  # root comment + metadata

    def test_validator_verifies_every_cube_link_and_source_day(self):
        root = ET.fromstring(self.render())
        summary = engine.validate_svg_output(root, "flashhez777", self.calendar)
        self.assertEqual(summary["days"], len(self.payload["days"]))
        self.assertEqual(summary["links"], len(self.payload["days"]))
        self.assertEqual(summary["totalContributions"], self.payload["totalContributions"])

    def test_validator_rejects_a_cube_linked_to_the_wrong_day(self):
        root = ET.fromstring(self.render())
        anchor = next(
            node for node in root.iter(Q("a"))
            if "flash-day-link" in node.get("class", "").split()
        )
        anchor.set("href", "https://github.com/another-user")
        with self.assertRaisesRegex(ValueError, "links to the wrong GitHub day"):
            engine.validate_svg_output(root, "flashhez777", self.calendar)

    def test_validator_rejects_a_missing_cube_link(self):
        root = ET.fromstring(self.render())
        anchor = next(
            node for node in root.iter(Q("a"))
            if "flash-day-link" in node.get("class", "").split()
        )
        parent = next(parent for parent in root.iter() if anchor in list(parent))
        parent.remove(anchor)
        with self.assertRaisesRegex(ValueError, "count mismatch"):
            engine.validate_svg_output(root, "flashhez777", self.calendar)

    def test_engine_migrates_legacy_v2_svg_without_duplicate_layers(self):
        legacy = self.render()
        legacy = legacy.replace(
            "FLASH_FALLEN_SILVER_ENGINE_V3",
            "FLASH_FALLEN_SILVER_ENGINE_V2",
        ).replace(
            "FLASH language-aware motion layer — engine v3",
            "FLASH language-aware motion layer — engine v2",
        )
        migrated = self.render(source=legacy)
        root = ET.fromstring(migrated)
        anchors = [
            node for node in root.iter(Q("a"))
            if "flash-day-link" in node.get("class", "").split()
        ]
        self.assertEqual(len(anchors), len(self.payload["days"]))
        self.assertEqual(
            len([node for node in root.iter(Q("circle")) if "language-orbit" in node.get("class", "")]),
            2,
        )
        self.assertEqual(migrated.count("FLASH_FALLEN_SILVER_ENGINE_V2"), 0)
        self.assertEqual(migrated.count(engine.ENGINE_MARKER), 2)

    def test_calendar_date_set_mismatch_fails_closed(self):
        changed = dict(self.calendar)
        changed["daysByDate"] = dict(self.calendar["daysByDate"])
        changed["daysByDate"].pop(self.payload["days"][-1]["date"])
        with self.assertRaisesRegex(ValueError, "date sets do not match exactly"):
            self.render(calendar=changed)

    def test_calendar_level_mismatch_fails_closed(self):
        changed = dict(self.calendar)
        changed["daysByDate"] = {
            key: dict(value) for key, value in self.calendar["daysByDate"].items()
        }
        changed["daysByDate"][self.payload["days"][1]["date"]]["contributionLevel"] = 4
        with self.assertRaisesRegex(ValueError, "Contribution level mismatch"):
            self.render(calendar=changed)

    def test_calendar_count_and_geometry_mismatch_fails_closed(self):
        changed = dict(self.calendar)
        changed["daysByDate"] = {
            key: dict(value) for key, value in self.calendar["daysByDate"].items()
        }
        changed["daysByDate"][self.payload["days"][1]["date"]]["contributionCount"] = 13
        with self.assertRaisesRegex(ValueError, "geometry/count mismatch"):
            self.render(calendar=changed)

    def test_displayed_total_mismatch_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "Contribution total mismatch"):
            self.render(source=self.source.replace("<text>16</text>", "<text>17</text>"))

    def test_owner_mismatch_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "owner does not match"):
            engine.enhance_svg(self.source, self.palette, "another-user", self.calendar)

    def test_compatibility_mode_labels_reconstructed_counts_honestly(self):
        output = engine.enhance_svg(self.source, self.palette, "flashhez777", None)
        root = ET.fromstring(output)
        description = root.find(Q("desc"))
        metadata = root.find(Q("metadata"))
        self.assertIsNotNone(description)
        self.assertIn("compatibility-mode daily count reconstructed", description.text)
        compatibility_metadata = json.loads(metadata.text)
        self.assertEqual(compatibility_metadata["countSource"], "svg-height-compatibility")
        self.assertEqual(
            compatibility_metadata["source"],
            "Original 3D cube geometry compatibility mode",
        )
        summary = engine.validate_svg_output(root, "flashhez777", None)
        self.assertEqual(summary["days"], len(self.payload["days"]))

    def test_time_claim_is_explicitly_day_granular_not_a_fabricated_event_time(self):
        output = self.render()
        self.assertIn("GitHub's contribution calendar is day-granular", output)
        self.assertIn("timePrecision", output)
        self.assertIn("date-only", output)
        self.assertNotIn("T12:00:00", output)


if __name__ == "__main__":
    unittest.main()
