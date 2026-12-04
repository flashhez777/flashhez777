#!/usr/bin/env python3
"""Render a 4K animated SVG language dashboard from verified GitHub language byte totals."""
from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

from fetch_profile_languages import validate_language_stats

SVG_NS = "http://www.w3.org/2000/svg"
Q = lambda name: f"{{{SVG_NS}}}{name}"
ET.register_namespace("", SVG_NS)
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
FALLBACK_COLORS = (
    "#42CFEA", "#9285FF", "#D5BB7A", "#7A8FFF",
    "#8CC84B", "#58B5D9", "#A7C6D9", "#9A83C7",
)


def load_palette(path: Path) -> dict[str, str]:
    if not path.is_file():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Language palette must be a JSON object.")
    palette: dict[str, str] = {}
    for name, value in raw.items():
        if isinstance(name, str) and isinstance(value, str) and HEX_RE.fullmatch(value.strip()):
            palette[name.casefold()] = value.strip()
    return palette


def language_color(name: str, palette: dict[str, str], index: int) -> str:
    known = palette.get(name.casefold())
    if known and HEX_RE.fullmatch(known):
        return known
    return FALLBACK_COLORS[sum(ord(char) for char in name.casefold()) % len(FALLBACK_COLORS)]


def pretty_bytes(value: int) -> str:
    number = float(value)
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if number < 1024.0 or unit == "TB":
            return f"{int(number)} B" if unit == "B" else f"{number:.1f} {unit}"
        number /= 1024.0
    return f"{value} B"


def svg_text(parent: ET.Element, label: str, x: float, y: float, size: float,
             fill: str = "#E8F4FF", weight: int = 600, spacing: float = 0.0) -> ET.Element:
    node = ET.SubElement(parent, Q("text"), {
        "x": f"{x:g}", "y": f"{y:g}", "font-size": f"{size:g}",
        "font-weight": str(weight), "letter-spacing": f"{spacing:g}", "fill": fill,
    })
    node.text = label
    return node


def polar(cx: float, cy: float, radius: float, angle: float) -> tuple[float, float]:
    return cx + radius * math.cos(angle), cy + radius * math.sin(angle)


def donut_path(cx: float, cy: float, outer: float, inner: float,
               start: float, end: float) -> str:
    if end - start >= 2.0 * math.pi - 1e-5:
        middle = start + math.pi
        a, b = polar(cx, cy, outer, start), polar(cx, cy, outer, middle)
        c, d = polar(cx, cy, inner, middle), polar(cx, cy, inner, start)
        return (
            f"M {a[0]:.3f} {a[1]:.3f} A {outer} {outer} 0 1 1 {b[0]:.3f} {b[1]:.3f} "
            f"A {outer} {outer} 0 1 1 {a[0]:.3f} {a[1]:.3f} "
            f"L {d[0]:.3f} {d[1]:.3f} A {inner} {inner} 0 1 0 {c[0]:.3f} {c[1]:.3f} "
            f"A {inner} {inner} 0 1 0 {d[0]:.3f} {d[1]:.3f} Z"
        )
    large = 1 if end - start > math.pi else 0
    a, b = polar(cx, cy, outer, start), polar(cx, cy, outer, end)
    c, d = polar(cx, cy, inner, end), polar(cx, cy, inner, start)
    return (
        f"M {a[0]:.3f} {a[1]:.3f} A {outer} {outer} 0 {large} 1 {b[0]:.3f} {b[1]:.3f} "
        f"L {c[0]:.3f} {c[1]:.3f} A {inner} {inner} 0 {large} 0 {d[0]:.3f} {d[1]:.3f} Z"
    )


def build_svg(stats: dict[str, Any], palette: dict[str, str] | None = None) -> str:
    validate_language_stats(stats)
    palette = palette or {}
    languages = stats["languages"]
    total = int(stats["totalBytes"])
    if not languages or total <= 0:
        raise ValueError("Cannot render a language profile without measured source bytes.")

    chart = languages[:8]
    if len(languages) > 8:
        chart = chart + [{
            "name": "Other languages",
            "bytes": sum(int(item["bytes"]) for item in languages[8:]),
        }]

    root = ET.Element(Q("svg"), {
        "width": "3840", "height": "2160", "viewBox": "0 0 1920 1080",
        "preserveAspectRatio": "xMidYMid meet", "role": "img",
        "aria-labelledby": "language-title language-description",
        "data-flash-profile": "live-language-profile-v1",
        "data-flash-render-profile": "4k-uhd-vector",
    })
    ET.SubElement(root, Q("title"), {"id": "language-title"}).text = (
        f"{stats['username']} — live repository language profile"
    )
    ET.SubElement(root, Q("desc"), {"id": "language-description"}).text = (
        f"Language byte distribution across {stats['repositoriesScanned']} public non-fork repositories, "
        f"with {stats['languageCount']} detected languages and {total} source bytes. "
        "Percentages are calculated from GitHub's repository Languages API."
    )
    defs = ET.SubElement(root, Q("defs"))
    gradient = ET.SubElement(defs, Q("linearGradient"), {
        "id": "language-energy", "x1": "0", "y1": "0", "x2": "1", "y2": "1",
    })
    for offset, color in (("0%", "#42CFEA"), ("46%", "#9285FF"), ("100%", "#D5BB7A")):
        ET.SubElement(gradient, Q("stop"), {"offset": offset, "stop-color": color})
    blur = ET.SubElement(defs, Q("filter"), {
        "id": "language-glow", "x": "-50%", "y": "-50%", "width": "200%", "height": "200%",
    })
    ET.SubElement(blur, Q("feGaussianBlur"), {"stdDeviation": "10", "result": "b"})
    merge = ET.SubElement(blur, Q("feMerge"))
    ET.SubElement(merge, Q("feMergeNode"), {"in": "b"})
    ET.SubElement(merge, Q("feMergeNode"), {"in": "SourceGraphic"})

    style = ET.SubElement(root, Q("style"))
    style.text = """
@keyframes language-orbit{to{transform:rotate(360deg)}}
@keyframes language-pulse{0%,100%{opacity:.55}50%{opacity:1}}
@keyframes language-scan{0%{transform:translateX(-700px);opacity:0}16%{opacity:.48}100%{transform:translateX(900px);opacity:0}}
.language-ring{transform-origin:420px 568px;animation:language-orbit 110s linear infinite}
.language-arc{stroke-dasharray:6 13;animation:language-pulse 8s ease-in-out infinite}
.language-row{animation:language-pulse 7s ease-in-out infinite}
.language-row:nth-child(even){animation-delay:-3.5s}
.language-scan{animation:language-scan 23s ease-in-out infinite}
@media (prefers-reduced-motion:reduce){.language-ring,.language-arc,.language-row,.language-scan{animation:none!important}}
"""
    ET.SubElement(root, Q("rect"), {"width": "1920", "height": "1080", "fill": "#050A13"})
    ET.SubElement(root, Q("ellipse"), {
        "cx": "410", "cy": "570", "rx": "520", "ry": "470",
        "fill": "#173A5C", "opacity": ".18", "filter": "url(#language-glow)",
    })
    ET.SubElement(root, Q("path"), {
        "d": "M0 160H1920M0 1020H1920", "stroke": "#27475C", "stroke-width": "2", "opacity": ".7",
    })
    svg_text(root, "FLASH / LANGUAGE ARCHIVE", 64, 82, 22, "#7CE8FF", 700, 4)
    svg_text(root, "REPOSITORY LANGUAGE PROFILE", 64, 150, 48, "#EDF6FF", 750, 2)
    svg_text(root, f"{stats['username']}  /  PUBLIC NON-FORK REPOSITORIES",
             66, 192, 19, "#8FA8BC", 500, 2)
    svg_text(root, f"UPDATED {stats['updatedAt']}  ·  GITHUB REST LANGUAGES API",
             1850, 82, 16, "#9CB1C2", 500, 1)

    for x, y, width, height in ((40, 230, 690, 710), (760, 230, 1120, 710)):
        ET.SubElement(root, Q("rect"), {
            "x": str(x), "y": str(y), "width": str(width), "height": str(height),
            "rx": "24", "fill": "#0B1725", "fill-opacity": ".96",
            "stroke": "#254663", "stroke-width": "2",
        })
    svg_text(root, "LANGUAGE DISTRIBUTION", 82, 290, 19, "#B8D9EC", 700, 2)
    svg_text(root, "TOP LANGUAGES BY SOURCE BYTES", 804, 290, 19, "#B8D9EC", 700, 2)

    cx, cy, outer, inner = 405.0, 580.0, 218.0, 132.0
    angle = -math.pi / 2.0
    donut = ET.SubElement(root, Q("g"), {"class": "language-ring"})
    for index, item in enumerate(chart):
        byte_count = int(item["bytes"])
        fraction = byte_count / total
        next_angle = angle + math.tau * fraction
        name = str(item["name"])
        color = language_color(name, palette, index)
        path = ET.SubElement(donut, Q("path"), {
            "d": donut_path(cx, cy, outer, inner, angle, next_angle),
            "fill": color, "stroke": "#07101B", "stroke-width": "4",
            "data-language": name,
        })
        ET.SubElement(path, Q("title")).text = (
            f"{name}: {pretty_bytes(byte_count)} ({fraction * 100:.2f}%)"
        )
        angle = next_angle
    svg_text(root, str(stats["languageCount"]), cx, cy - 4, 56, "#F3F8FF", 750)
    svg_text(root, "LANGUAGES", cx, cy + 40, 17, "#7FA6C4", 700, 3)
    svg_text(root, pretty_bytes(total), cx, cy + 78, 17, "#A7C3D7", 600, 1)
    svg_text(root, f"{stats['repositoriesScanned']} REPOSITORIES", cx, 850, 17, "#8DAABD", 650, 2)

    visible = languages[:18]
    columns = (810, 1350)
    row_y = 380
    row_step = 60
    maximum = max(int(item["bytes"]) for item in visible)
    for index, item in enumerate(visible):
        column = index // 9
        row = index % 9
        x = columns[column]
        y = row_y + row * row_step
        name = str(item["name"])
        byte_count = int(item["bytes"])
        share = byte_count / total * 100.0
        color = language_color(name, palette, index)
        group = ET.SubElement(root, Q("g"), {
            "class": "language-row", "data-language": name,
        })
        ET.SubElement(group, Q("title")).text = (
            f"{name}: {byte_count} bytes, {share:.4f}% of measured source bytes"
        )
        ET.SubElement(group, Q("rect"), {
            "x": str(x), "y": str(y - 20), "width": "8", "height": "36",
            "rx": "4", "fill": color,
        })
        shown_name = name if len(name) <= 23 else name[:21] + "…"
        label = svg_text(group, shown_name, x + 24, y, 20, "#E4F0F9", 650, .1)
        label.set("data-language", name)
        svg_text(group, f"{share:.2f}%", x + 300, y, 16, "#9CC7DD", 650)
        svg_text(group, pretty_bytes(byte_count), x + 390, y, 15, "#7896AA", 500, .2)
        ET.SubElement(group, Q("rect"), {
            "x": str(x + 24), "y": str(y + 17), "width": "430", "height": "4",
            "rx": "2", "fill": "#1B3348",
        })
        ET.SubElement(group, Q("rect"), {
            "x": str(x + 24), "y": str(y + 17),
            "width": f"{430 * byte_count / maximum:.2f}", "height": "4",
            "rx": "2", "fill": color,
        })

    svg_text(root,
             f"SCANNED {stats['repositoriesScanned']} / {stats['repositoriesDiscovered']} PUBLIC NON-FORK REPOSITORIES",
             64, 1002, 16, "#7895A9", 550, 1.2)
    svg_text(root, "LANGUAGE BYTES SUM TO 100%  ·  REFRESHED BY GITHUB ACTIONS",
             1850, 1002, 16, "#7895A9", 550, 1.2)
    ET.SubElement(root, Q("path"), {
        "class": "language-scan", "d": "M80 960H1840",
        "stroke": "url(#language-energy)", "stroke-width": "3", "opacity": ".7",
    })

    metadata = ET.SubElement(root, Q("metadata"), {"id": "flash-language-metadata"})
    metadata.text = json.dumps({
        "engine": "FLASH_REPOSITORY_LANGUAGE_PROFILE_V1",
        "source": stats["source"],
        "username": stats["username"],
        "updatedAt": stats["updatedAt"],
        "repositoryPolicy": stats["repositoryPolicy"],
        "repositoriesDiscovered": stats["repositoriesDiscovered"],
        "repositoriesScanned": stats["repositoriesScanned"],
        "repositoriesMissingDuringScan": stats["repositoriesMissingDuringScan"],
        "languageCount": stats["languageCount"],
        "totalBytes": total,
        "languages": languages,
        "renderProfile": {"width": 3840, "height": 2160, "viewBox": "0 0 1920 1080"},
    }, ensure_ascii=False, separators=(",", ":"))
    return ET.tostring(root, encoding="unicode", short_empty_elements=False)


def write_svg_atomic(path: Path, contents: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(contents)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def main() -> int:
    parser = argparse.ArgumentParser(description="Render the live repository language profile as an animated 4K SVG.")
    parser.add_argument("--stats", type=Path, default=Path("data/profile-language-stats.json"))
    parser.add_argument("--colors", type=Path, default=Path("profile-language-colors.json"))
    parser.add_argument("--output", type=Path, default=Path("profile-3d-contrib/profile-languages.svg"))
    args = parser.parse_args()
    try:
        stats = json.loads(args.stats.read_text(encoding="utf-8"))
        palette = load_palette(args.colors)
        validate_language_stats(stats)
        output = build_svg(stats, palette)
        ET.fromstring(output)
        write_svg_atomic(args.output, output)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"Language SVG rendering failed: {exc}", file=sys.stderr)
        return 1
    print(
        f"Rendered a 3840x2160 language profile with {stats['languageCount']} languages "
        f"from {stats['repositoriesScanned']} public repositories to {args.output}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
