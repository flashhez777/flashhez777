#!/usr/bin/env python3
"""FLASH Fallen Silver SVG engine with exact, clickable UTC-day metadata.

The upstream renderer remains the source of the original 3D geometry. This engine
binds each cube to its calendar date, reverses the renderer's logarithmic height
formula to recover the exact integer daily count, and fails closed unless the
cube count, calendar positions, and displayed total agree 1:1.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
from pathlib import Path
from urllib.parse import quote, urlencode
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
Q = lambda name: f"{{{SVG_NS}}}{name}"
ET.register_namespace("", SVG_NS)

ENGINE_MARKER = "FLASH_FALLEN_SILVER_ENGINE_V9"
PERIOD_RE = re.compile(r"(\d{4}-\d{2}-\d{2})\s*/\s*(\d{4}-\d{2}-\d{2})")
TRANSFORM_RE = re.compile(
    r"translate\(\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))\s*[, ]+\s*"
    r"([-+]?(?:\d+(?:\.\d*)?|\.\d+))\s*\)"
)
LEVEL_RE = re.compile(r"(?:^|\s)cont-top-([0-4])(?:\s|$)")
LANGUAGE_TITLE_RE = re.compile(r"^(.+?)\s+([\d,]+)$")
HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
RGB_COLOR_RE = re.compile(
    r"^rgb\(\s*(?:\d{1,3})\s*,\s*(?:\d{1,3})\s*,\s*(?:\d{1,3})\s*\)$",
    re.IGNORECASE,
)

CSS = r"""
/* FLASH language-aware motion layer — engine v9 */
:root {
  --flash-font-scaling: 1.30;
  --flash-font-minimum: 9px;
}
text, tspan {
  font-family: "DejaVu Serif", Georgia, "Times New Roman", serif !important;
  font-style: normal !important;
  font-weight: 700 !important;
}
.flash-readable-text {
  visibility: visible !important;
  fill-opacity: 1 !important;
}
.fill-weak {
  fill: #B0A3B5 !important;
}
.cont-top-0 { fill: #4B4853 !important; stroke: #8C8694 !important; stroke-width: .55px !important; stroke-linejoin: round; }
.cont-left-0 { fill: #3A3741 !important; stroke: #716B79 !important; stroke-width: .35px !important; }
.cont-right-0 { fill: #302D37 !important; stroke: #625C69 !important; stroke-width: .35px !important; }
.cont-top-1 { fill: #5D5966 !important; stroke: #A19AA9 !important; stroke-width: .55px !important; stroke-linejoin: round; }
.cont-left-1 { fill: #4B4754 !important; stroke: #817A89 !important; stroke-width: .35px !important; }
.cont-right-1 { fill: #3D3945 !important; stroke: #6C6573 !important; stroke-width: .35px !important; }
.cont-top-2 { fill: #827D8A !important; stroke: #B5AFBC !important; stroke-width: .55px !important; stroke-linejoin: round; }
.cont-left-2 { fill: #6C6775 !important; stroke: #98919F !important; stroke-width: .35px !important; }
.cont-right-2 { fill: #585361 !important; stroke: #807988 !important; stroke-width: .35px !important; }
.cont-top-3 { fill: #B5AFBC !important; stroke: #D8D1DA !important; stroke-width: .55px !important; stroke-linejoin: round; }
.cont-left-3 { fill: #9993A1 !important; stroke: #C0B9C6 !important; stroke-width: .35px !important; }
.cont-right-3 { fill: #7E7886 !important; stroke: #A69FAC !important; stroke-width: .35px !important; }
.cont-top-4 { fill: #EEE8F0 !important; stroke: #FFFFFF !important; stroke-width: .65px !important; stroke-linejoin: round; }
.cont-left-4 { fill: #D1CBD6 !important; stroke: #F1ECF3 !important; stroke-width: .40px !important; }
.cont-right-4 { fill: #B4AEB9 !important; stroke: #E0DAE5 !important; stroke-width: .40px !important; }
.language-slice {
  stroke-width: 2.4px;
  stroke-opacity: .84;
  stroke-linejoin: round;
  animation: flashLangSlice 5.8s ease-in-out infinite;
}
.language-marker {
  animation: flashLangMarker 5.8s ease-in-out infinite;
  animation-delay: var(--flash-delay, 0s);
}
.language-label {
  font-weight: 650 !important;
  fill-opacity: 1 !important;
  stroke: #07060B;
  stroke-width: .30px;
  paint-order: stroke fill;
  letter-spacing: .2px;
  animation: flashLangLabel 5.8s ease-in-out infinite;
  animation-delay: var(--flash-delay, 0s);
}
.language-orbit {
  fill: none;
  stroke: url(#flash-language-spectrum);
  stroke-width: 1.8px;
  stroke-dasharray: 4 9;
  opacity: .78;
  transform-box: fill-box;
  transform-origin: center;
  animation: flashOrbit 30s linear infinite;
}
.language-orbit-secondary {
  fill: none;
  stroke: #dedbd4;
  stroke-width: .8px;
  stroke-dasharray: 1 11;
  opacity: .34;
  transform-box: fill-box;
  transform-origin: center;
  animation: flashOrbitReverse 42s linear infinite;
}
.language-center-title {
  fill: #EEE8F0 !important;
  text-anchor: middle;
  font-size: 12px !important;
  font-weight: 650 !important;
  letter-spacing: 1px;
  opacity: 1;
}
.language-center-subtitle {
  fill: #B0A3B5 !important;
  text-anchor: middle;
  font-size: 9px !important;
  font-weight: 600 !important;
  letter-spacing: .7px;
  opacity: 1;
}
.flash-day-link {
  cursor: pointer;
  pointer-events: all;
  text-decoration: none;
}
.flash-day-cube {
  opacity: .96;
  /* Keep the SVG translate(x,y) attribute intact; only SMIL moves the cube. */
  animation: flashDayMotion 12s ease-in-out infinite;
  animation-delay: var(--flash-delay, 0s);
}
.flash-day-link:hover .cont-top-0,
.flash-day-link:hover .cont-top-1,
.flash-day-link:hover .cont-top-2,
.flash-day-link:hover .cont-top-3,
.flash-day-link:hover .cont-top-4 {
  filter: brightness(1.24);
  stroke: #fff;
  stroke-width: 1px;
}
.flash-day-link:focus .cont-top-0,
.flash-day-link:focus .cont-top-1,
.flash-day-link:focus .cont-top-2,
.flash-day-link:focus .cont-top-3,
.flash-day-link:focus .cont-top-4 {
  stroke: #fff;
  stroke-width: 1.6px;
}
.radar {
  animation: flashRadarBreath 8s ease-in-out infinite;
}
@keyframes flashLangSlice {
  0%, 100% { opacity: .91; stroke-width: 2.2px; }
  50% { opacity: 1; stroke-width: 3.8px; }
}
@keyframes flashLangMarker {
  0%, 100% { opacity: .78; }
  50% { opacity: 1; }
}
@keyframes flashLangLabel {
  0%, 100% { opacity: .82; }
  50% { opacity: 1; }
}
@keyframes flashOrbit {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}
@keyframes flashOrbitReverse {
  from { transform: rotate(360deg); }
  to { transform: rotate(0deg); }
}
@keyframes flashDayMotion {
  0%, 100% { opacity: .88; }
  50% { opacity: 1; }
}
@keyframes flashRadarBreath {
  0%, 100% { fill-opacity: .42; }
  50% { fill-opacity: .62; }
}
@media (prefers-reduced-motion: reduce) {
  .flash-day-cube,
  .language-slice,
  .language-marker,
  .language-label,
  .language-orbit,
  .language-orbit-secondary,
  .radar {
    animation: none !important;
  }
  animate,
  animateTransform {
    display: none !important;
  }
}
"""


def _valid_color(value: object) -> bool:
    if not isinstance(value, str):
        return False
    color = value.strip()
    return bool(HEX_COLOR_RE.fullmatch(color) or RGB_COLOR_RE.fullmatch(color))


def load_palette(path: Path | None) -> dict[str, str]:
    if path is None or not path.is_file():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Language palette must be a JSON object.")
    palette: dict[str, str] = {}
    for name, value in raw.items():
        if isinstance(name, str) and _valid_color(value):
            palette[name.casefold()] = value.strip()
    return palette


def _classes(element: ET.Element) -> set[str]:
    return set(element.get("class", "").split())


def _set_class(element: ET.Element, token: str, *, remove: bool = False) -> None:
    values = _classes(element)
    if remove:
        values.discard(token)
    else:
        values.add(token)
    if values:
        element.set("class", " ".join(sorted(values)))
    else:
        element.attrib.pop("class", None)


def _set_style(element: ET.Element, name: str, value: str) -> None:
    declarations: dict[str, str] = {}
    for part in element.get("style", "").split(";"):
        if ":" in part:
            key, current = part.split(":", 1)
            declarations[key.strip()] = current.strip()
    declarations[name] = value
    element.set(
        "style",
        "; ".join(f"{key}: {current}" for key, current in declarations.items()) + ";",
    )


def _style_map(value: str) -> dict[str, str]:
    declarations: dict[str, str] = {}
    for part in value.split(";"):
        if ":" in part:
            key, current = part.split(":", 1)
            declarations[key.strip()] = current.strip()
    return declarations

FONT_SCALING = 1.30
FONT_MINIMUM_PX = 9.0
FONT_MAXIMUM_PX = 54.0
FONT_SIZE_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)(px)?\s*$", re.IGNORECASE)


def _scaled_font_size(raw: str) -> str | None:
    match = FONT_SIZE_RE.fullmatch(raw)
    if not match:
        return None
    original = float(match.group(1))
    scaled = max(FONT_MINIMUM_PX, min(FONT_MAXIMUM_PX, original * FONT_SCALING))
    return f"{scaled:.2f}".rstrip("0").rstrip(".") + "px"


def _scale_svg_typography(root: ET.Element) -> None:
    """Scale SVG text once, raise contrast, and make labels visible by default."""
    for node in root.iter():
        if node.tag not in (Q("text"), Q("tspan")):
            continue

        declarations = _style_map(node.get("style", ""))
        base_size = node.get("data-flash-base-font-size")
        if base_size is None:
            base_size = declarations.get("font-size") or node.get("font-size")
            if base_size:
                node.set("data-flash-base-font-size", base_size)

        if base_size:
            scaled_size = _scaled_font_size(base_size)
            if scaled_size:
                if "font-size" in declarations:
                    declarations["font-size"] = scaled_size
                    node.set(
                        "style",
                        "; ".join(f"{key}: {value}" for key, value in declarations.items()) + ";",
                    )
                else:
                    node.set("font-size", scaled_size)

        _set_class(node, "flash-readable-text")
        node.set("font-family", "'DejaVu Serif',Georgia,'Times New Roman',serif")
        node.set("font-weight", "600")
        node.set("font-style", "normal")
        node.set("visibility", "visible")
        node.set("fill-opacity", "1")

        # Language labels previously began at fill-opacity=0, making their names disappear.
        for child in list(node):
            if child.tag == Q("animate") and child.get("attributeName") == "fill-opacity":
                node.remove(child)



def _extract_period(root: ET.Element) -> tuple[dt.date, dt.date]:
    for node in root.iter(Q("text")):
        text = "".join(node.itertext()).strip()
        match = PERIOD_RE.search(text)
        if match:
            start = dt.date.fromisoformat(match.group(1))
            end = dt.date.fromisoformat(match.group(2))
            if end < start:
                raise ValueError("SVG contribution date range ends before it starts.")
            return start, end
    raise ValueError("Could not find the SVG's ISO contribution date range.")


def _viewbox_size(root: ET.Element) -> tuple[float, float]:
    raw = root.get("viewBox", "")
    values = raw.replace(",", " ").split()
    if len(values) == 4:
        try:
            return float(values[2]), float(values[3])
        except ValueError:
            pass
    width = re.match(r"^\s*([\d.]+)", root.get("width", ""))
    height = re.match(r"^\s*([\d.]+)", root.get("height", ""))
    if not width or not height:
        raise ValueError("SVG must provide a numeric viewBox or width and height.")
    return float(width.group(1)), float(height.group(1))


def _calendar_cubes(root: ET.Element) -> list[tuple[ET.Element, ET.Element, int]]:
    found: list[tuple[ET.Element, ET.Element, int]] = []
    for group in root.iter(Q("g")):
        top_faces = []
        for child in list(group):
            if child.tag != Q("rect"):
                continue
            match = LEVEL_RE.search(child.get("class", ""))
            if match:
                top_faces.append((child, int(match.group(1))))
        if len(top_faces) == 1:
            found.append((group, top_faces[0][0], top_faces[0][1]))
    return found


def _extract_displayed_total(root: ET.Element) -> int | None:
    for parent in root.iter():
        children = list(parent)
        for index in range(len(children) - 1):
            current, following = children[index], children[index + 1]
            if current.tag != Q("text") or following.tag != Q("text"):
                continue
            number_text = "".join(current.itertext()).strip()
            label_text = "".join(following.itertext()).strip().casefold()
            if "contribution" not in label_text or not re.fullmatch(r"[\d, ]+", number_text):
                continue
            return int(re.sub(r"\D", "", number_text))
    return None


def _parse_translation(group: ET.Element) -> tuple[float, float]:
    match = TRANSFORM_RE.search(group.get("transform", ""))
    if not match:
        raise ValueError("A contribution cube is missing its translate(x y) transform.")
    return float(match.group(1)), float(match.group(2))


def load_calendar_data(path: Path | None) -> dict[str, object] | None:
    """Load exact daily counts from the GitHub GraphQL ContributionCalendar."""
    if path is None:
        return None
    if not path.is_file():
        raise FileNotFoundError(f"Contribution calendar JSON not found: {path}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Contribution calendar JSON must be an object.")
    days = raw.get("days")
    total = raw.get("totalContributions")
    username = raw.get("username")
    if not isinstance(days, list) or type(total) is not int or total < 0:
        raise ValueError("Contribution calendar JSON has an invalid days array or total.")
    if not isinstance(username, str) or not re.fullmatch(r"[A-Za-z0-9-]+", username):
        raise ValueError("Contribution calendar JSON has an invalid username.")
    levels = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    by_date: dict[str, dict[str, object]] = {}
    for item in days:
        if not isinstance(item, dict):
            raise ValueError("Contribution calendar day must be an object.")
        date_value = item.get("date")
        count = item.get("contributionCount")
        level_name = item.get("contributionLevel")
        if not isinstance(date_value, str):
            raise ValueError("Contribution calendar day is missing its ISO date.")
        day = dt.date.fromisoformat(date_value[:10])
        iso_date = day.isoformat()
        if iso_date in by_date:
            raise ValueError(f"Duplicate contribution calendar date: {iso_date}")
        if type(count) is not int or count < 0:
            raise ValueError(f"Invalid daily contribution count for {iso_date}.")
        if level_name not in levels:
            raise ValueError(f"Invalid contribution level for {iso_date}: {level_name!r}")
        by_date[iso_date] = {
            "contributionCount": count,
            "contributionLevel": levels[level_name],
        }
    if sum(int(item["contributionCount"]) for item in by_date.values()) != total:
        raise ValueError("Contribution calendar source total does not equal the sum of its daily counts.")
    ordered_dates = list(by_date)
    if ordered_dates != sorted(ordered_dates):
        raise ValueError("Contribution calendar dates are not in chronological order.")
    return {
        "username": username,
        "totalContributions": total,
        "daysByDate": by_date,
        "source": raw.get("source", "GitHub GraphQL ContributionCalendar"),
    }


def _recover_daily_counts(
    root: ET.Element,
    start: dt.date,
    end: dt.date,
    cubes: list[tuple[ET.Element, ET.Element, int]],
    calendar_data: dict[str, object] | None = None,
) -> list[dict[str, object]]:
    expected_days = (end - start).days + 1
    if len(cubes) != expected_days:
        raise ValueError(
            f"Calendar sync mismatch: {len(cubes)} cubes for {expected_days} UTC dates."
        )

    width, height = _viewbox_size(root)
    dx = width / 64.0
    dy = dx * math.tan(math.radians(30.0))
    first_dow = (start.weekday() + 1) % 7  # GitHub calendar: Sunday = 0.
    week_count = math.ceil((expected_days + first_dow) / 7.0)
    offset_x = dx * 7.0
    offset_y = height - (week_count + 7) * dy

    source_days = calendar_data.get("daysByDate") if calendar_data is not None else None
    if calendar_data is not None and not isinstance(source_days, dict):
        raise ValueError("Exact contribution calendar is missing its date-indexed day map.")
    if source_days is not None:
        expected_dates = {
            (start + dt.timedelta(days=index)).isoformat()
            for index in range(expected_days)
        }
        if set(source_days) != expected_dates:
            raise ValueError(
                "GraphQL/SVG calendar date sets do not match exactly; refusing a partial or shifted sync."
            )

    daily: list[dict[str, object]] = []
    for index, (group, _top_face, level) in enumerate(cubes):
        day = start + dt.timedelta(days=index)
        week = (index + first_dow) // 7
        day_of_week = (first_dow + index) % 7
        expected_x = round(offset_x + (week - day_of_week) * dx, 2)
        base_y = offset_y + (week + day_of_week) * dy
        actual_x, actual_y = _parse_translation(group)

        if abs(actual_x - expected_x) > 0.06:
            raise ValueError(
                f"Calendar order/geometry mismatch at {day.isoformat()}: "
                f"expected x={expected_x:.2f}, found x={actual_x:.2f}."
            )

        encoded_height = base_y - actual_y
        if encoded_height < 2.90:
            raise ValueError(
                f"Invalid contribution height for {day.isoformat()}: {encoded_height:.3f}."
            )
        if source_days is not None:
            source_day = source_days.get(day.isoformat())
            if not isinstance(source_day, dict):
                raise ValueError(f"Exact GraphQL calendar is missing {day.isoformat()}.")
            count = source_day.get("contributionCount")
            source_level = source_day.get("contributionLevel")
            if type(count) is not int or count < 0:
                raise ValueError(f"Invalid exact GraphQL contribution count for {day.isoformat()}.")
            if type(source_level) is not int or source_level not in range(5):
                raise ValueError(f"Invalid exact GraphQL contribution level for {day.isoformat()}.")
            if source_level != level:
                raise ValueError(
                    f"Contribution level mismatch for {day.isoformat()}: "
                    f"GraphQL {source_level}, SVG {level}."
                )
            expected_height = math.log10(count / 20.0 + 1.0) * 144.0 + 3.0
            expected_y = round(base_y - expected_height, 2)
            if abs(actual_y - expected_y) > 0.021:
                raise ValueError(
                    f"Contribution geometry/count mismatch for {day.isoformat()}: "
                    f"GraphQL count {count} expects y={expected_y:.2f}, found y={actual_y:.2f}."
                )
        else:
            raw_count = 20.0 * (10.0 ** ((encoded_height - 3.0) / 144.0) - 1.0)
            if raw_count < -0.5 or raw_count > 100_000_000:
                raise ValueError(f"Unrecoverable contribution count for {day.isoformat()}.")
            count = max(0, int(round(raw_count)))

        if (level == 0 and count != 0) or (level > 0 and count == 0):
            raise ValueError(
                f"Contribution level/count mismatch for {day.isoformat()}: "
                f"level {level}, reconstructed count {count}."
            )

        daily.append(
            {
                "date": day,
                "count": count,
                "level": level,
                "weekday": day.strftime("%A"),
                "month": day.strftime("%B"),
            }
        )

    displayed_total = _extract_displayed_total(root)
    reconstructed_total = sum(int(item["count"]) for item in daily)
    if displayed_total is None:
        raise ValueError("Could not locate the displayed contribution total for 1:1 validation.")
    if reconstructed_total != displayed_total:
        raise ValueError(
            "Contribution total mismatch: recovered daily counts sum to "
            f"{reconstructed_total}, while the SVG displays {displayed_total}."
        )
    if calendar_data is not None:
        source_total = calendar_data.get("totalContributions")
        if source_total != reconstructed_total:
            raise ValueError(
                f"GraphQL/SVG total mismatch: GraphQL reports {source_total}, "
                f"but the SVG displays {reconstructed_total}."
            )
    return daily


def _ensure_root_text(root: ET.Element, tag: str, content: str) -> None:
    node = root.find(Q(tag))
    if node is None:
        node = ET.Element(Q(tag))
        style = root.find(Q("style"))
        index = list(root).index(style) if style is not None else len(root)
        root.insert(index, node)
    node.text = content


def _ensure_gradient(root: ET.Element) -> None:
    if any(
        node.tag == Q("linearGradient") and node.get("id") == "flash-language-spectrum"
        for node in root.iter()
    ):
        return
    defs = root.find(Q("defs"))
    if defs is None:
        defs = ET.Element(Q("defs"))
        root.insert(0, defs)
    gradient = ET.SubElement(
        defs,
        Q("linearGradient"),
        {"id": "flash-language-spectrum", "x1": "0%", "y1": "0%", "x2": "100%", "y2": "100%"},
    )
    for offset, color in [
        ("0%", "#f1e05a"),
        ("22%", "#3178c6"),
        ("43%", "#00add8"),
        ("64%", "#f34b7d"),
        ("82%", "#a97bff"),
        ("100%", "#e34c26"),
    ]:
        ET.SubElement(gradient, Q("stop"), {"offset": offset, "stop-color": color})


def _enhance_languages(root: ET.Element, palette: dict[str, str]) -> int:
    records: list[dict[str, object]] = []
    for path in root.iter(Q("path")):
        title_node = next((child for child in list(path) if child.tag == Q("title")), None)
        if title_node is None or not title_node.text:
            continue
        match = LANGUAGE_TITLE_RE.fullmatch(title_node.text.strip())
        if not match:
            continue
        name = match.group(1).strip()
        declarations = _style_map(path.get("style", ""))
        original_color = declarations.get("fill") or path.get("fill") or "#dedbd4"
        color = palette.get(name.casefold(), original_color)
        if not _valid_color(color):
            color = "#dedbd4"
        declarations["fill"] = color
        declarations["stroke"] = color
        declarations["stroke-linejoin"] = "round"
        path.set(
            "style",
            "; ".join(f"{key}: {value}" for key, value in declarations.items()) + ";",
        )
        path.set("data-language", name)
        _set_class(path, "language-slice")
        records.append({"name": name, "color": color})

    if not records:
        return 0

    legend_candidates: list[tuple[int, list[ET.Element], list[ET.Element]]] = []
    names = {str(record["name"]) for record in records}
    for group in root.iter(Q("g")):
        direct = list(group)
        markers = [
            child for child in direct
            if child.tag == Q("rect") and "stroke-bg" in _classes(child)
        ]
        labels = [
            child for child in direct
            if child.tag == Q("text") and (child.text or "").strip()
        ]
        overlap = sum(1 for label in labels if (label.text or "").strip() in names)
        if markers and overlap:
            legend_candidates.append((overlap, markers, labels))

    legend = max(legend_candidates, key=lambda item: item[0]) if legend_candidates else None
    markers = legend[1] if legend else []
    labels = legend[2] if legend else []

    for index, record in enumerate(records):
        name = str(record["name"])
        color = str(record["color"])
        delay = (index * 0.42) % 3.0

        marker = next(
            (item for item in markers if item.get("data-language") == name),
            markers[index] if index < len(markers) else None,
        )
        if marker is not None:
            marker.set("fill", color)
            marker.set("data-language", name)
            _set_class(marker, "language-marker")
            _set_style(marker, "--flash-delay", f"-{delay:.2f}s")

        label = next(
            (
                item for item in labels
                if item.get("data-language") == name or (item.text or "").strip() == name
            ),
            None,
        )
        if label is not None:
            label.set("data-language", name)
            label.set("fill", color)
            _set_class(label, "language-label")
            _set_style(label, "--flash-delay", f"-{delay:.2f}s")

    _ensure_gradient(root)
    center_group = None
    for group in root.iter(Q("g")):
        translation = TRANSFORM_RE.search(group.get("transform", ""))
        if not translation:
            continue
        if abs(float(translation.group(1)) - 130.0) > 0.05:
            continue
        if abs(float(translation.group(2)) - 130.0) > 0.05:
            continue
        if any(
            child.tag == Q("path") and "language-slice" in _classes(child)
            for child in list(group)
        ):
            center_group = group
            break

    if center_group is not None:
        for child in list(center_group):
            if _classes(child) & {
                "language-orbit",
                "language-orbit-secondary",
                "language-center-title",
                "language-center-subtitle",
            }:
                center_group.remove(child)

        center_group.insert(
            0,
            ET.Element(
                Q("circle"),
                {"cx": "0", "cy": "0", "r": "126", "class": "language-orbit-secondary"},
            ),
        )
        center_group.insert(
            0,
            ET.Element(
                Q("circle"),
                {"cx": "0", "cy": "0", "r": "122.5", "class": "language-orbit"},
            ),
        )

        center_title = ET.SubElement(
            center_group,
            Q("text"),
            {"x": "0", "y": "-4", "class": "language-center-title"},
        )
        center_title.text = "LANGUAGE"
        center_subtitle = ET.SubElement(
            center_group,
            Q("text"),
            {"x": "0", "y": "9", "class": "language-center-subtitle"},
        )
        center_subtitle.text = "STACK / ACTIVE"

    return len(records)





def _validate_language_data(data: dict[str, object], username: str) -> list[dict[str, object]]:
    if data.get("schemaVersion") != 1 or data.get("username") != username:
        raise ValueError("Language statistics schema or owner does not match the requested profile.")
    records = data.get("languages")
    total = data.get("totalBytes")
    if not isinstance(records, list) or type(total) is not int or total <= 0:
        raise ValueError("Language statistics contain an invalid language list or total.")
    clean: list[dict[str, object]] = []
    seen: set[str] = set()
    summed = 0
    for item in records:
        if not isinstance(item, dict):
            raise ValueError("Language statistics contain a malformed language entry.")
        name, byte_count = item.get("name"), item.get("bytes")
        if not isinstance(name, str) or not name.strip() or name.casefold() in seen:
            raise ValueError("Language statistics contain an empty or duplicate language name.")
        if type(byte_count) is not int or byte_count <= 0:
            raise ValueError(f"Invalid source byte count for language {name}.")
        seen.add(name.casefold())
        summed += byte_count
        clean.append({"name": name, "bytes": byte_count})
    if summed != total:
        raise ValueError("Language statistics byte counts do not sum to totalBytes.")
    if data.get("languageCount") != len(clean):
        raise ValueError("Language statistics languageCount does not match the list.")
    return clean


def _language_sector_path(cx: float, cy: float, outer: float, inner: float,
                          start: float, end: float) -> str:
    def polar(radius: float, angle: float) -> tuple[float, float]:
        return cx + radius * math.cos(angle), cy + radius * math.sin(angle)
    if end - start >= 2.0 * math.pi - 1e-5:
        middle = start + math.pi
        a = polar(outer, start)
        b = polar(outer, middle)
        c = polar(inner, middle)
        d = polar(inner, start)
        return (
            f"M {a[0]:.3f} {a[1]:.3f} A {outer} {outer} 0 1 1 {b[0]:.3f} {b[1]:.3f} "
            f"A {outer} {outer} 0 1 1 {a[0]:.3f} {a[1]:.3f} "
            f"L {d[0]:.3f} {d[1]:.3f} A {inner} {inner} 0 1 0 {c[0]:.3f} {c[1]:.3f} "
            f"A {inner} {inner} 0 1 0 {d[0]:.3f} {d[1]:.3f} Z"
        )
    large = 1 if end - start > math.pi else 0
    a, b = polar(outer, start), polar(outer, end)
    c, d = polar(inner, end), polar(inner, start)
    return (
        f"M {a[0]:.3f} {a[1]:.3f} A {outer} {outer} 0 {large} 1 {b[0]:.3f} {b[1]:.3f} "
        f"L {c[0]:.3f} {c[1]:.3f} A {inner} {inner} 0 {large} 0 {d[0]:.3f} {d[1]:.3f} Z"
    )


def _language_color(name: str, palette: dict[str, str], index: int) -> str:
    known = palette.get(name.casefold())
    if known and _valid_color(known):
        return known
    accents = ("#42CFEA", "#9285FF", "#D5BB7A", "#7A8FFF", "#8CC84B", "#58B5D9", "#A7C6D9", "#9A83C7")
    return accents[sum(ord(char) for char in name.casefold()) % len(accents)]


def _pretty_language_bytes(value: int) -> str:
    number = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if number < 1024.0 or unit == "TB":
            return f"{int(number)} B" if unit == "B" else f"{number:.1f} {unit}"
        number /= 1024.0
    return f"{value} B"


def _apply_live_language_panel(
    root: ET.Element,
    language_data: dict[str, object],
    palette: dict[str, str],
    username: str,
) -> int:
    records = _validate_language_data(language_data, username)
    total_bytes = int(language_data["totalBytes"])
    parents = {child: parent for parent in root.iter() for child in list(parent)}
    for group in list(root.iter(Q("g"))):
        has_markers = any(
            node.tag == Q("rect") and "language-marker" in _classes(node)
            for node in group.iter()
        )
        has_slices = any(
            node.tag == Q("path") and "language-slice" in _classes(node)
            for node in group.iter()
        )
        if has_markers and has_slices:
            parent = parents.get(group)
            if parent is not None:
                parent.remove(group)

    shown = records[:7]
    if len(records) > 7:
        remainder = records[7:]
        shown.append({
            "name": "Other languages",
            "bytes": sum(int(item["bytes"]) for item in remainder),
        })

    panel = ET.Element(Q("g"), {
        "id": "flash-live-language-panel-v1",
        "data-flash-language-generated": "true",
        "pointer-events": "none",
    })
    cx, cy = 944.0, 664.0
    outer, inner = 103.0, 66.0
    angle = -math.pi / 2.0
    for index, item in enumerate(shown):
        name = str(item["name"])
        count = int(item["bytes"])
        fraction = count / total_bytes
        next_angle = angle + math.tau * fraction
        color = _language_color(name, palette, index)
        path = ET.SubElement(panel, Q("path"), {
            "d": _language_sector_path(cx, cy, outer, inner, angle, next_angle),
            "fill": color,
            "stroke": "#0A101A",
            "stroke-width": "2",
            "class": "language-slice",
            "data-language": name,
        })
        ET.SubElement(path, Q("title")).text = (
            f"{name}: {_pretty_language_bytes(count)} ({fraction * 100:.2f}%)"
        )
        angle = next_angle

    _dashboard_text(panel, str(len(records)), cx, cy - 3, 29, "fill-strong", .4)
    _dashboard_text(panel, "LANGUAGES", cx, cy + 22, 9, "fill-weak", 1.0)
    _dashboard_text(panel, _pretty_language_bytes(total_bytes), cx, cy + 42, 9, "fill-fg", .3)

    x, y = 1062.0, 553.0
    for index, item in enumerate(shown):
        name = str(item["name"])
        count = int(item["bytes"])
        share = count / total_bytes * 100.0
        color = _language_color(name, palette, index)
        row_y = y + index * 29.0
        ET.SubElement(panel, Q("rect"), {
            "x": f"{x:g}", "y": f"{row_y - 10:g}", "width": "9", "height": "20",
            "rx": "2", "fill": color,
        })
        label = name if len(name) <= 19 else name[:17] + "…"
        label_node = _dashboard_text(panel, label, x + 20, row_y + 5, 12, "fill-fg", .1)
        label_node.set("data-language", name)
        _dashboard_text(panel, f"{share:.1f}%", 1390, row_y + 5, 11, "fill-weak", .1)
        _dashboard_text(panel, _pretty_language_bytes(count), 1450, row_y + 5, 10, "fill-weak", .0)

    root.append(panel)
    return len(records)


def load_language_data(path: Path | None, username: str) -> dict[str, object] | None:
    if path is None:
        return None
    if not path.is_file():
        raise FileNotFoundError(f"Language statistics JSON not found: {path}")
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Language statistics JSON must be an object.")
    _validate_language_data(raw, username)
    return raw


def _set_layout_attribute(node: ET.Element, attribute: str, value: str) -> None:
    marker = f"data-flash-original-{attribute}"
    if marker not in node.attrib:
        node.set(marker, node.get(attribute, ""))
    node.set(attribute, value)


def _dashboard_text(parent: ET.Element, content: str, x: float, y: float,
                    size: float, color_class: str = "fill-fg",
                    letter_spacing: float = 1.0) -> ET.Element:
    node = ET.SubElement(parent, Q("text"), {
        "x": f"{x:g}",
        "y": f"{y:g}",
        "font-size": f"{size:g}px",
        "font-weight": "650",
        "letter-spacing": f"{letter_spacing:g}px",
        "class": color_class,
    })
    node.text = content
    return node


def _apply_dashboard_layout(root: ET.Element,
                            cubes: list[tuple[ET.Element, ET.Element, int]]) -> None:
    """Compose the original isometric calendar into a readable 16:9 profile dashboard."""
    raw_viewbox = root.get("viewBox", "0 0 1280 850")
    parts = raw_viewbox.replace(",", " ").split()
    if len(parts) != 4:
        raise ValueError("The source SVG has an invalid viewBox for dashboard layout.")
    try:
        vb_x, vb_y, _vb_width, vb_height = (float(value) for value in parts)
    except ValueError as exc:
        raise ValueError("The source SVG viewBox contains non-numeric dimensions.") from exc
    if vb_height <= 0:
        raise ValueError("The source SVG viewBox height must be positive.")

    target_width = vb_height * (16.0 / 9.0)
    target_viewbox = f"{vb_x:g} {vb_y:g} {target_width:.6f} {vb_height:g}"
    root.set("data-flash-original-viewbox", raw_viewbox)
    root.set("viewBox", target_viewbox)
    root.set("data-flash-layout-profile", "fallen-silver-widescreen-dashboard-v8")
    root.set("data-flash-animation-transform-safe", "true")

    # Extend the background to the complete 16:9 viewport.
    background = next(
        (node for node in list(root)
         if node.tag == Q("rect") and "fill-bg" in _classes(node)),
        None,
    )
    if background is not None:
        _set_layout_attribute(background, "width", f"{target_width:.6f}")

    # The 365 linked cubes share one parent. Move and scale that parent only;
    # every day's original translate(x,y), cube faces, and date link stay intact.
    parent_map = {
        child: parent
        for parent in root.iter()
        for child in list(parent)
    }
    calendar_parents = set()
    for group, _top, _level in cubes:
        anchor = parent_map.get(group)
        parent = parent_map.get(anchor) if anchor is not None else None
        if parent is None:
            raise ValueError("A dated contribution cube is missing its calendar parent.")
        calendar_parents.add(parent)
    if len(calendar_parents) != 1:
        raise ValueError("Dated contribution cubes do not share one calendar container.")
    calendar_parent = next(iter(calendar_parents))
    _set_layout_attribute(calendar_parent, "transform", "translate(30 78) scale(0.60)")

    # Relocate the repository radar into the upper-right information panel.
    for group in root.iter(Q("g")):
        if any(
            child.tag == Q("polygon") and "radar" in _classes(child)
            for child in list(group)
        ):
            _set_layout_attribute(group, "transform", "translate(1135 305)")
            break

    # Place the language donut and legend together in the lower-right panel.
    for group in root.iter(Q("g")):
        has_marker = any(
            node.tag == Q("rect") and "language-marker" in _classes(node)
            for node in group.iter()
        )
        has_slice = any(
            node.tag == Q("path") and "language-slice" in _classes(node)
            for node in group.iter()
        )
        if has_marker and has_slice:
            _set_layout_attribute(group, "transform", "translate(945 520)")
            break

    # Reflow the existing profile total, star, fork, and date-range values.
    for parent in root.iter(Q("g")):
        children = list(parent)
        label_index = next((
            index for index, node in enumerate(children)
            if node.tag == Q("text") and (node.text or "").strip().casefold() == "contributions"
        ), None)
        if label_index is None or label_index == 0:
            continue
        total_node = children[label_index - 1]
        if total_node.tag == Q("text"):
            _set_layout_attribute(total_node, "x", "200")
            _set_layout_attribute(total_node, "y", "790")
            _set_layout_attribute(children[label_index], "x", "210")
            _set_layout_attribute(children[label_index], "y", "790")

        icons = [
            (index, node) for index, node in enumerate(children[label_index + 1:], label_index + 1)
            if node.tag == Q("g") and "scale(2)" in node.get("transform", "")
        ]
        for icon_index, (child_index, icon) in enumerate(icons[:2]):
            x = "420" if icon_index == 0 else "540"
            _set_layout_attribute(icon, "transform", f"translate({x}, 762), scale(2)")
            value_node = next(
                (node for node in children[child_index + 1:] if node.tag == Q("text")),
                None,
            )
            if value_node is not None:
                _set_layout_attribute(value_node, "x", "456" if icon_index == 0 else "576")
                _set_layout_attribute(value_node, "y", "790")
        break

    for node in root.iter(Q("text")):
        value = "".join(node.itertext()).strip()
        if PERIOD_RE.search(value):
            _set_layout_attribute(node, "x", f"{target_width - 30:g}")
            _set_layout_attribute(node, "y", "48")
            break

    # A single generated layer holds card surfaces and section labels. It is
    # removed/rebuilt on every engine run, keeping the SVG byte-stable.
    dashboard = ET.Element(Q("g"), {
        "id": "flash-dashboard-layout-v8",
        "data-flash-dashboard-generated": "true",
        "pointer-events": "none",
    })
    cards = (
        (20, 135, 740, 490),
        (20, 665, 740, 160),
        (790, 76, 690, 395),
        (790, 486, 690, 315),
    )
    for x, y, width, height in cards:
        ET.SubElement(dashboard, Q("rect"), {
            "x": str(x), "y": str(y), "width": str(width), "height": str(height),
            "rx": "18", "fill": "#100D14", "fill-opacity": ".96",
            "stroke": "#302A38", "stroke-width": "1.5",
        })

    # Subtle card accents and a quiet header divider.
    for x, y, height in ((800, 102, 340), (800, 512, 250)):
        ET.SubElement(dashboard, Q("rect"), {
            "x": str(x), "y": str(y), "width": "2.5", "height": str(height),
            "rx": "1.25", "fill": "#796D80", "fill-opacity": ".72",
        })
    ET.SubElement(dashboard, Q("line"), {
        "x1": "42", "y1": "118", "x2": "745", "y2": "118",
        "stroke": "#403847", "stroke-width": "1.2",
    })

    _dashboard_text(dashboard, "FALLEN SILVER", 42, 68, 28, "fill-strong", 2.0)
    _dashboard_text(dashboard, "DEVELOPMENT ACTIVITY / LAST 365 UTC DAYS",
                    44, 96, 12, "fill-weak", 1.35)
    _dashboard_text(dashboard, "CONTRIBUTION FIELD", 42, 160, 14, "fill-fg", 1.25)
    _dashboard_text(dashboard, "REPOSITORY SIGNAL", 820, 111, 14, "fill-fg", 1.25)
    _dashboard_text(dashboard, "LANGUAGE PROFILE", 820, 518, 14, "fill-fg", 1.25)
    _dashboard_text(dashboard, "PROFILE TOTALS", 42, 702, 14, "fill-fg", 1.25)

    background_index = list(root).index(background) if background is not None else -1
    root.insert(background_index + 1, dashboard)


def _profile_day_url(username: str, day: dt.date) -> str:
    query = urlencode(
        {"tab": "overview", "from": day.isoformat(), "to": day.isoformat()}
    )
    return f"https://github.com/{quote(username, safe='-')}?{query}"


def _decorate_daily_cubes(
    root: ET.Element,
    cubes: list[tuple[ET.Element, ET.Element, int]],
    daily: list[dict[str, object]],
    username: str,
) -> None:
    parent_map = {
        child: parent
        for parent in root.iter()
        for child in list(parent)
    }

    for index, ((group, _top_face, _level), item) in enumerate(zip(cubes, daily)):
        day = item["date"]
        if not isinstance(day, dt.date):
            raise TypeError("Daily date metadata is not a date.")
        count = int(item["count"])
        level = int(item["level"])
        weekday = str(item["weekday"])
        month = str(item["month"])
        iso_date = day.isoformat()
        date_label = day.strftime("%A, %B %d, %Y")
        time_label = (
            "UTC day window: 00:00–23:59. GitHub's contribution calendar "
            "does not expose individual event clock times."
        )
        details = (
            f"{date_label} | Year {day.year} | {count} contributions | "
            f"Level {level} | {time_label}"
        )
        url = _profile_day_url(username, day)

        group.set("data-date", iso_date)
        group.set("data-year", str(day.year))
        group.set("data-month", month)
        group.set("data-weekday", weekday)
        group.set("data-contributions", str(count))
        group.set("data-contribution-level", str(level))
        group.set("data-timezone", "UTC")
        group.set("data-time-precision", "date-only")
        group.set("data-time-window", "00:00-23:59 UTC")
        group.set("data-day-url", url)

        _set_class(group, "flash-contrib-pulse", remove=True)
        _set_class(group, "flash-day-cube")
        _set_style(group, "--flash-delay", f"-{(index * 0.037) % 12.0:.3f}s")

        # Staggered additive float; preserve the upstream translate(x y).
        ET.SubElement(group, Q("animateTransform"), {
            "id": f"flash-day-float-{index}",
            "attributeName": "transform",
            "type": "translate",
            "values": "0 0;0 -2.4;0 0;0 2.4;0 0",
            "dur": "8s",
            "begin": f"-{((index * 37) % 8000) / 1000:.3f}s",
            "repeatCount": "indefinite",
            "additive": "sum",
            "calcMode": "spline",
            "keyTimes": "0;.25;.5;.75;1",
            "keySplines": "0.42 0 0.58 1;0.42 0 0.58 1;0.42 0 0.58 1;0.42 0 0.58 1",
        })

        parent = parent_map.get(group)
        if parent is None:
            raise ValueError(f"Calendar cube {iso_date} has no SVG parent.")
        position = list(parent).index(group)
        parent.remove(group)

        anchor = ET.Element(
            Q("a"),
            {
                "href": url,
                "target": "_blank",
                "rel": "noopener noreferrer",
                "class": "flash-day-link",
                "role": "link",
                "tabindex": "0",
                "aria-label": details,
                "data-date": iso_date,
                "data-year": str(day.year),
            },
        )
        title = ET.SubElement(anchor, Q("title"))
        title.text = details
        description = ET.SubElement(anchor, Q("desc"))
        description.text = (
            "Open this UTC day on the GitHub contribution profile. "
            "The contribution calendar contains daily totals, not per-event timestamps."
        )
        anchor.append(group)
        parent.insert(position, anchor)



def _strip_previous_engine_layer(root: ET.Element) -> None:
    """Remove engine-generated presentation and restore upstream geometry for a fresh pass."""
    original_viewbox = root.attrib.pop("data-flash-original-viewbox", None)
    if original_viewbox:
        root.set("viewBox", original_viewbox)

    for child in list(root):
        if child.get("data-flash-dashboard-generated") == "true" or child.get("id") == "flash-live-language-panel-v1":
            root.remove(child)

    # Restore every attribute changed by the dashboard layout before validating
    # source geometry. This also makes repeated enhancement strictly idempotent.
    for element in root.iter():
        for attribute in ("transform", "x", "y", "width"):
            marker = f"data-flash-original-{attribute}"
            if marker in element.attrib:
                original = element.attrib.pop(marker)
                if original:
                    element.set(attribute, original)
                else:
                    element.attrib.pop(attribute, None)

    for attribute in (
        "data-flash-layout-profile",
        "data-flash-animation-transform-safe",
    ):
        root.attrib.pop(attribute, None)

    parent_map = {
        child: parent
        for parent in root.iter()
        for child in list(parent)
    }

    for anchor in [
        node for node in root.iter(Q("a"))
        if "flash-day-link" in _classes(node)
    ]:
        cube = next(
            (
                child for child in list(anchor)
                if child.tag == Q("g") and "flash-day-cube" in _classes(child)
            ),
            None,
        )
        parent = parent_map.get(anchor)
        if cube is None or parent is None:
            raise ValueError("A previous day link is missing its original contribution cube.")
        position = list(parent).index(anchor)
        anchor.remove(cube)
        parent.remove(anchor)
        parent.insert(position, cube)

    generated_data = {
        "data-date",
        "data-year",
        "data-month",
        "data-weekday",
        "data-contributions",
        "data-contribution-level",
        "data-timezone",
        "data-time-precision",
        "data-time-window",
        "data-day-url",
    }
    overlay_classes = {
        "language-orbit",
        "language-orbit-secondary",
        "language-center-title",
        "language-center-subtitle",
    }
    for group in root.iter(Q("g")):
        for child in list(group):
            if _classes(child) & overlay_classes:
                group.remove(child)
            elif child.tag == Q("animateTransform") and child.get("id", "").startswith("flash-day-float-"):
                group.remove(child)

    generated_classes = {
        "flash-day-cube",
        "flash-contrib-pulse",
        "language-slice",
        "language-marker",
        "language-label",
        "language-orbit",
        "language-orbit-secondary",
        "language-center-title",
        "language-center-subtitle",
    }

    for element in root.iter():
        classes = _classes(element) if isinstance(element.tag, str) else set()
        for token in generated_classes & classes:
            _set_class(element, token, remove=True)

        if element.get("data-language") is not None:
            element.attrib.pop("data-language", None)
        for attribute in generated_data:
            element.attrib.pop(attribute, None)

        if element.tag == Q("g") and "flash-day-cube" not in _classes(element):
            style = _style_map(element.get("style", ""))
            if "--flash-delay" in style:
                style.pop("--flash-delay", None)
                if style:
                    element.set(
                        "style",
                        "; ".join(f"{key}: {value}" for key, value in style.items()) + ";",
                    )
                else:
                    element.attrib.pop("style", None)

    style = root.find(Q("style"))
    if style is not None and style.text:
        style_text = style.text
        for marker in (
            "/* FLASH language-aware motion layer — engine v2 */",
            "/* FLASH language-aware motion layer — engine v3 */",
            "/* FLASH language-aware motion layer — engine v4 */",
            "/* FLASH language-aware motion layer — engine v5 */",
            "/* FLASH language-aware motion layer — engine v6 */",
            "/* FLASH language-aware motion layer — engine v7 */",
            "/* FLASH language-aware motion layer — engine v8 */",
            "/* FLASH language-aware motion layer — engine v9 */",
        ):
            if marker in style_text:
                style_text = style_text.split(marker, 1)[0]
        style.text = style_text.rstrip()

    for child in list(root):
        if child.tag == Q("metadata") and child.get("id") == "flash-contribution-metadata":
            root.remove(child)
        elif child.tag == Q("title") and child.get("id") == "flash-svg-title":
            root.remove(child)
        elif child.tag == Q("desc") and child.get("id") == "flash-svg-description":
            root.remove(child)
        elif not isinstance(child.tag, str) and any(
            marker in (child.text or "")
            for marker in (
                ENGINE_MARKER,
                "FLASH_FALLEN_SILVER_ENGINE_V8",
                "FLASH_FALLEN_SILVER_ENGINE_V7",
                "FLASH_FALLEN_SILVER_ENGINE_V6",
                "FLASH_FALLEN_SILVER_ENGINE_V5",
                "FLASH_FALLEN_SILVER_ENGINE_V4",
                "FLASH_FALLEN_SILVER_ENGINE_V3",
                "FLASH_FALLEN_SILVER_ENGINE_V2",
            )
        ):
            root.remove(child)

    root.attrib.pop("aria-labelledby", None)
    if root.get("role") == "group":
        root.attrib.pop("role", None)

def enhance_svg(
    source: str,
    palette: dict[str, str] | None = None,
    username: str = "flashhez777",
    calendar_data: dict[str, object] | None = None,
    language_data: dict[str, object] | None = None,
) -> str:
    if not source.lstrip().startswith("<svg"):
        raise ValueError("Input is not an SVG document.")
    if not re.fullmatch(r"[A-Za-z0-9-]+", username):
        raise ValueError("GitHub username contains unsupported characters.")

    parser = ET.XMLParser(target=ET.TreeBuilder(insert_comments=True))
    root = ET.fromstring(source, parser=parser)
    if root.tag != Q("svg"):
        raise ValueError("Input SVG uses an unexpected root namespace.")

    _strip_previous_engine_layer(root)
    style = root.find(Q("style"))
    if style is None:
        raise ValueError("Generated SVG has no style element.")
    style_text = style.text or ""
    old_css_marker = "/* FLASH language-aware motion layer"
    if old_css_marker in style_text:
        style_text = style_text.split(old_css_marker, 1)[0]
    style.text = style_text.rstrip() + "\n" + CSS

    palette = {
        key.casefold(): value
        for key, value in (palette or {}).items()
        if isinstance(key, str) and _valid_color(value)
    }

    start, end = _extract_period(root)
    cubes = _calendar_cubes(root)
    if calendar_data is not None and calendar_data.get("username") != username:
        raise ValueError(
            "Exact GraphQL contribution calendar owner does not match the requested SVG owner."
        )
    if language_data is not None:
        _validate_language_data(language_data, username)
    daily = _recover_daily_counts(root, start, end, cubes, calendar_data)
    language_count = _enhance_languages(root, palette)
    _decorate_daily_cubes(root, cubes, daily, username)
    _apply_dashboard_layout(root, cubes)
    if language_data is not None:
        language_count = _apply_live_language_panel(root, language_data, palette, username)
    _scale_svg_typography(root)

    count_description = (
        "the exact daily contribution count from GitHub GraphQL"
        if calendar_data is not None
        else "the compatibility-mode daily count reconstructed from the original 3D cube geometry"
    )
    language_description = (
        f" Language statistics are aggregated from {language_data.get('repositoriesScanned', 0)} "
        "public non-fork repositories using the GitHub REST Languages API."
        if language_data is not None else ""
    )
    description = (
        "Original 3D contribution cube geometry is preserved in a 16:9 dashboard. "
        "Every cube remains individually linked to its matching GitHub UTC date and "
        f"exposes {count_description}, contribution level, month, weekday, and year. "
        "GitHub's contribution calendar is day-granular and does not provide exact event clock times."
        + language_description
    )
    _ensure_root_text(root, "title", "FLASH Fallen Silver — interactive dated contribution profile")
    _ensure_root_text(root, "desc", description)

    metadata = root.find(Q("metadata"))
    if metadata is None:
        metadata = ET.Element(Q("metadata"), {"id": "flash-contribution-metadata"})
        style_position = list(root).index(style)
        root.insert(style_position, metadata)
    metadata.set("id", "flash-contribution-metadata")
    metadata.text = json.dumps(
        {
            "engine": ENGINE_MARKER,
            "username": username,
            "source": (
                "GitHub GraphQL ContributionCalendar"
                if calendar_data is not None
                else "Original 3D cube geometry compatibility mode"
            ),
            "dateStart": start.isoformat(),
            "dateEnd": end.isoformat(),
            "days": len(daily),
            "totalContributions": sum(int(item["count"]) for item in daily),
            "languageSlices": language_count,
            "languageProfile": (
                {
                    "source": language_data.get("source"),
                    "updatedAt": language_data.get("updatedAt"),
                    "repositoriesScanned": language_data.get("repositoriesScanned"),
                    "repositoriesDiscovered": language_data.get("repositoriesDiscovered"),
                    "languageCount": language_data.get("languageCount"),
                    "totalBytes": language_data.get("totalBytes"),
                }
                if language_data is not None else None
            ),
            "countSource": "github-graphql" if calendar_data is not None else "svg-height-compatibility",
            "timezone": "UTC",
            "timePrecision": "date-only",
            "typography": {
                "font_family": "DejaVu Serif, Georgia, Times New Roman, serif",
                "font_scaling": FONT_SCALING,
                "font_minimum_px": FONT_MINIMUM_PX,
                "font_showing": "high-contrast; visible-by-default",
            },
            "contribution_palette": {
                "zero_activity": "#4B4853",
                "level_1": "#5D5966",
                "level_2": "#827D8A",
                "level_3": "#B5AFBC",
                "level_4": "#EEE8F0",
                "zero_activity_faces": "outlined and visible against #080808",
            },
            "dashboardLayout": {
                "profile": "16:9 widescreen dashboard",
                "viewBox": root.get("viewBox"),
                "calendar": "translate(30 78) scale(0.60)",
                "radar": "upper-right card",
                "languages": "lower-right card",
                "footer": "profile totals card",
                "animationTransformSafe": True,
            },
            "renderProfile": {"format": "SVG", "profile": "4K UHD", "width": 3840, "height": 2160, "vector": True, "animation": "additive SVG motion and CSS opacity pulse", "preserveAspectRatio": "xMidYMid meet", "viewBox": root.get("viewBox")},
        },
        separators=(",", ":"),
    )

    root.insert(0, ET.Comment(f" {ENGINE_MARKER} "))
    # Keep descendant SVG links exposed to assistive technology; role="img"
    # would flatten interactive cube anchors in many accessibility trees.
    root.set("role", "group")
    root.set("aria-labelledby", "flash-svg-title flash-svg-description")
    root.set("width", "3840")
    root.set("height", "2160")
    root.set("preserveAspectRatio", "xMidYMid meet")
    root.set("data-flash-render-profile", "4k-uhd-animated-vector")
    root.set("data-flash-font-scaling", f"{FONT_SCALING:.2f}")
    root.set("data-flash-font-showing", "high-contrast-visible")
    root.set("data-flash-cube-visibility", "all-levels-visible")
    root.set("data-flash-layout-profile", "fallen-silver-widescreen-dashboard-v8")
    root.set("data-flash-animation-transform-safe", "true")
    root.set("style", "font-family:'DejaVu Serif',Georgia,'Times New Roman',serif;font-style:normal;")
    root_title = root.find(Q("title"))
    root_desc = root.find(Q("desc"))
    if root_title is not None:
        root_title.set("id", "flash-svg-title")
    if root_desc is not None:
        root_desc.set("id", "flash-svg-description")

    return ET.tostring(root, encoding="unicode", short_empty_elements=False)



def validate_svg_output(
    root: ET.Element,
    username: str,
    calendar_data: dict[str, object] | None = None,
    language_data: dict[str, object] | None = None,
) -> dict[str, object]:
    """Verify every rendered day cube has exactly one matching, dated link."""
    start, end = _extract_period(root)
    expected_days = (end - start).days + 1
    cubes = _calendar_cubes(root)
    links = [
        node for node in root.iter(Q("a"))
        if "flash-day-link" in _classes(node)
    ]
    if len(cubes) != expected_days or len(links) != expected_days:
        raise ValueError(
            f"Rendered day/link count mismatch: {len(cubes)} cubes and "
            f"{len(links)} links for {expected_days} dates."
        )

    source_days = calendar_data.get("daysByDate") if calendar_data is not None else None
    if calendar_data is not None:
        if calendar_data.get("username") != username:
            raise ValueError("Validation calendar owner does not match the SVG owner.")
        if not isinstance(source_days, dict):
            raise ValueError("Validation calendar is missing its date-indexed day map.")
        expected_date_set = {
            (start + dt.timedelta(days=index)).isoformat()
            for index in range(expected_days)
        }
        if set(source_days) != expected_date_set:
            raise ValueError("Validation calendar dates do not match the SVG period 1:1.")

    total = 0
    seen: set[str] = set()
    for index, (anchor, (group, _top_face, level)) in enumerate(zip(links, cubes)):
        day = start + dt.timedelta(days=index)
        iso_date = day.isoformat()
        if iso_date in seen:
            raise ValueError(f"Duplicate rendered contribution date: {iso_date}.")
        seen.add(iso_date)

        if anchor.find(Q("g")) is not group:
            raise ValueError(f"Contribution cube {iso_date} is not inside its own day link.")
        if anchor.get("href") != _profile_day_url(username, day):
            raise ValueError(f"Contribution cube {iso_date} links to the wrong GitHub day.")
        if anchor.get("target") != "_blank" or anchor.get("rel") != "noopener noreferrer":
            raise ValueError(f"Contribution cube {iso_date} has unsafe or missing link attributes.")

        try:
            count = int(group.get("data-contributions", ""))
            group_level = int(group.get("data-contribution-level", ""))
        except ValueError as exc:
            raise ValueError(f"Contribution cube {iso_date} has invalid numeric metadata.") from exc

        if (
            group.get("data-date") != iso_date
            or group.get("data-year") != str(day.year)
            or group.get("data-timezone") != "UTC"
            or group.get("data-time-precision") != "date-only"
            or group.get("data-time-window") != "00:00-23:59 UTC"
            or anchor.get("data-date") != iso_date
            or anchor.get("data-year") != str(day.year)
        ):
            raise ValueError(f"Contribution cube {iso_date} has incomplete date/time metadata.")
        title = anchor.find(Q("title"))
        if title is None or not title.text:
            raise ValueError(f"Contribution cube {iso_date} has no hover detail.")
        if (
            day.strftime("%A, %B %d, %Y") not in title.text
            or f"Year {day.year}" not in title.text
            or f"{count} contributions" not in title.text
            or "UTC day window: 00:00–23:59" not in title.text
            or "does not expose individual event clock times" not in title.text
        ):
            raise ValueError(f"Contribution cube {iso_date} has incomplete hover detail.")

        if group_level != level:
            raise ValueError(f"Contribution cube {iso_date} level metadata does not match its color.")
        if (level == 0 and count != 0) or (level > 0 and count == 0):
            raise ValueError(f"Contribution cube {iso_date} has an inconsistent level/count pair.")

        if source_days is not None:
            source_day = source_days.get(iso_date)
            if not isinstance(source_day, dict):
                raise ValueError(f"Validation calendar is missing {iso_date}.")
            if (
                source_day.get("contributionCount") != count
                or source_day.get("contributionLevel") != level
            ):
                raise ValueError(f"Contribution cube {iso_date} differs from GraphQL source data.")
        total += count

    displayed_total = _extract_displayed_total(root)
    if displayed_total != total:
        raise ValueError(
            f"Validated contribution total {total} does not match displayed total {displayed_total}."
        )

    metadata = root.find(Q("metadata"))
    if metadata is None or metadata.get("id") != "flash-contribution-metadata" or not metadata.text:
        raise ValueError("SVG is missing engine synchronization metadata.")
    try:
        metadata_data = json.loads(metadata.text)
    except json.JSONDecodeError as exc:
        raise ValueError("SVG engine synchronization metadata is not valid JSON.") from exc

    expected_source = "github-graphql" if calendar_data is not None else "svg-height-compatibility"
    if (
        metadata_data.get("engine") != ENGINE_MARKER
        or metadata_data.get("username") != username
        or metadata_data.get("dateStart") != start.isoformat()
        or metadata_data.get("dateEnd") != end.isoformat()
        or metadata_data.get("days") != expected_days
        or metadata_data.get("totalContributions") != total
        or metadata_data.get("countSource") != expected_source
        or metadata_data.get("timezone") != "UTC"
        or metadata_data.get("timePrecision") != "date-only"
    ):
        raise ValueError("SVG engine metadata does not match the rendered contribution calendar.")
    if language_data is not None:
        _validate_language_data(language_data, username)
        language_metadata = metadata_data.get("languageProfile")
        if not isinstance(language_metadata, dict):
            raise ValueError("SVG is missing live language-profile metadata.")
        if (
            language_metadata.get("updatedAt") != language_data.get("updatedAt")
            or language_metadata.get("languageCount") != language_data.get("languageCount")
            or language_metadata.get("totalBytes") != language_data.get("totalBytes")
        ):
            raise ValueError("SVG language metadata does not match the live GitHub language data.")
        panel = next((node for node in root.iter(Q("g")) if node.get("id") == "flash-live-language-panel-v1"), None)
        if panel is None:
            raise ValueError("SVG is missing the generated live language panel.")
        if len([node for node in panel.iter(Q("path")) if "language-slice" in _classes(node)]) < 1:
            raise ValueError("SVG live language panel has no language slices.")

    return {
        "days": expected_days,
        "totalContributions": total,
        "dateStart": start.isoformat(),
        "dateEnd": end.isoformat(),
        "links": len(links),
    }

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Preserve and enhance the FLASH Fallen Silver 3D contribution SVG."
    )
    parser.add_argument(
        "svg",
        nargs="?",
        type=Path,
        default=Path("profile-3d-contrib/profile-fallen-silver.svg"),
    )
    parser.add_argument(
        "--colors",
        type=Path,
        default=Path("profile-language-colors.json"),
    )
    parser.add_argument(
        "--username",
        default=os.environ.get("GITHUB_REPOSITORY_OWNER") or "flashhez777",
        help="GitHub profile owner used for per-day links.",
    )
    parser.add_argument(
        "--calendar-json",
        type=Path,
        default=None,
        help="Exact per-day counts exported from GitHub GraphQL ContributionCalendar.",
    )
    parser.add_argument(
        "--languages-json",
        type=Path,
        default=None,
        help="Aggregated public repository language byte totals from the GitHub Languages API.",
    )
    args = parser.parse_args()
    if not args.svg.is_file():
        parser.error(f"SVG file not found: {args.svg}")

    palette = load_palette(args.colors)
    calendar_data = load_calendar_data(args.calendar_json)
    language_data = load_language_data(args.languages_json, args.username)
    source = args.svg.read_text(encoding="utf-8")
    enhanced = enhance_svg(source, palette, args.username, calendar_data, language_data)
    root = ET.fromstring(enhanced)
    summary = validate_svg_output(root, args.username, calendar_data, language_data)
    args.svg.write_text(enhanced, encoding="utf-8")

    print(
        f"FLASH SVG engine v9: {summary['links']} verified clickable daily cubes, "
        f"{summary['totalContributions']} contributions, "
        f"{summary['dateStart']} through {summary['dateEnd']}, "
        f"{len(palette)} palette colors; date/count/link sync is 1:1; "
        f"{language_data['languageCount'] if language_data else 0} live languages."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
