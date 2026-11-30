#!/usr/bin/env python3
"""FLASH Fallen Silver SVG language-color and animation enhancer."""
from __future__ import annotations
import argparse
import html
import json
import re
from pathlib import Path

MARKER = "<!-- FLASH_FALLEN_SILVER_ENHANCED_V1 -->"
TITLE_RE = re.compile(r"^(?P<language>.+?)\s+(?P<count>[\d,]+)$")
PATH_RE = re.compile(r'<path(?P<attrs>\s[^>]*)>(?P<body>.*?)<title>(?P<title>[^<]+)</title>(?P<tail>.*?)</path>', re.S)
COLOR_RE = re.compile(r"fill\s*:\s*(#[0-9a-fA-F]{3,8}|rgb\([^)]+\))")
CELL_RE = re.compile(r'<rect\b[^>]*\bclass="cont-top-[2-4]"[^>]*>')
CENTER_RE = re.compile(r'<g\s+transform="translate\(130,\s*130\)">')
ROOT_RE = re.compile(r"<svg\b[^>]*>")

CSS = r"""
/* FLASH language-aware motion layer */
.language-slice { stroke-width:2.4px; stroke-opacity:.84; animation:flashLangSlice 5.8s ease-in-out infinite; }
.language-marker { animation:flashLangMarker 5.8s ease-in-out infinite; animation-delay:var(--flash-delay,0s); }
.language-label { font-weight:600; letter-spacing:.2px; animation:flashLangLabel 5.8s ease-in-out infinite; animation-delay:var(--flash-delay,0s); }
.language-orbit { fill:none; stroke:url(#flash-language-spectrum); stroke-width:1.8px; stroke-dasharray:4 9; opacity:.78; transform-origin:130px 130px; animation:flashOrbit 30s linear infinite; }
.language-orbit-secondary { fill:none; stroke:#dedbd4; stroke-width:.8px; stroke-dasharray:1 11; opacity:.34; transform-origin:130px 130px; animation:flashOrbitReverse 42s linear infinite; }
.language-center-title { fill:#dedbd4; text-anchor:middle; font-size:8px; font-weight:600; letter-spacing:1.25px; opacity:.8; }
.language-center-subtitle { fill:#77746c; text-anchor:middle; font-size:6px; letter-spacing:.9px; }
.flash-contrib-pulse { opacity:.92; animation:flashCubePulse 7.4s ease-in-out infinite; animation-delay:var(--flash-delay,0s); }
.radar { animation:flashRadarBreath 8s ease-in-out infinite; }
@keyframes flashLangSlice { 0%,100% {opacity:.91;stroke-width:2.2px} 50% {opacity:1;stroke-width:3.8px} }
@keyframes flashLangMarker { 0%,100% {opacity:.78} 50% {opacity:1} }
@keyframes flashLangLabel { 0%,100% {opacity:.82} 50% {opacity:1} }
@keyframes flashOrbit { from {transform:rotate(0deg)} to {transform:rotate(360deg)} }
@keyframes flashOrbitReverse { from {transform:rotate(360deg)} to {transform:rotate(0deg)} }
@keyframes flashCubePulse { 0%,100% {opacity:.84} 50% {opacity:1} }
@keyframes flashRadarBreath { 0%,100% {fill-opacity:.42} 50% {fill-opacity:.62} }
@media (prefers-reduced-motion:reduce) {
 .language-slice,.language-marker,.language-label,.language-orbit,.language-orbit-secondary,.flash-contrib-pulse,.radar { animation:none !important; }
}
"""
GRADIENT = """<defs><linearGradient id="flash-language-spectrum" x1="0%" y1="0%" x2="100%" y2="100%">
<stop offset="0%" stop-color="#f1e05a"/><stop offset="22%" stop-color="#3178c6"/>
<stop offset="43%" stop-color="#00add8"/><stop offset="64%" stop-color="#f34b7d"/>
<stop offset="82%" stop-color="#a97bff"/><stop offset="100%" stop-color="#e34c26"/>
</linearGradient></defs>"""

def valid_color(value):
    return isinstance(value, str) and bool(re.fullmatch(r"#[0-9a-fA-F]{3,8}|rgb\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}\s*\)", value.strip()))

def load_palette(path):
    if not path or not path.is_file():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("Language palette must be a JSON object.")
    return {k.casefold(): v.strip() for k, v in raw.items() if isinstance(k, str) and valid_color(v)}

def add_class(attrs, name):
    closing = "/>" if attrs.endswith("/>") else ">" if attrs.endswith(">") else ""
    core = attrs[:-len(closing)] if closing else attrs
    match = re.search(r'\bclass="([^"]*)"', core)
    if match:
        values = match.group(1).split()
        if name not in values:
            values.append(name)
        core = core[:match.start(1)] + " ".join(values) + core[match.end(1):]
    else:
        core += f' class="{name}"'
    return core + closing

def set_attr(attrs, name, value):
    closing = "/>" if attrs.endswith("/>") else ">" if attrs.endswith(">") else ""
    core = attrs[:-len(closing)] if closing else attrs
    escaped = html.escape(str(value), quote=True)
    pattern = re.compile(rf'\b{re.escape(name)}="[^"]*"')
    replacement = f'{name}="{escaped}"'
    if pattern.search(core):
        core = pattern.sub(replacement, core, count=1)
    else:
        core += " " + replacement
    return core + closing

def set_style(attrs, name, value):
    match = re.search(r'\bstyle="([^"]*)"', attrs)
    declarations = {}
    if match:
        for item in match.group(1).split(";"):
            if ":" in item:
                key, existing = item.split(":", 1)
                declarations[key.strip()] = existing.strip()
    declarations[name] = value
    return set_attr(attrs, "style", "; ".join(f"{k}: {v}" for k, v in declarations.items()) + ";")

def enhance_svg(source, palette=None):
    if MARKER in source:
        return source
    if not source.lstrip().startswith("<svg"):
        raise ValueError("Not an SVG document.")
    palette = {k.casefold(): v for k, v in (palette or {}).items() if valid_color(v)}
    languages = []

    def enhance_slice(match):
        title = match.group("title").strip()
        info = TITLE_RE.match(title)
        if not info:
            return match.group(0)
        name = info.group("language").strip()
        attrs = match.group("attrs")
        original_match = COLOR_RE.search(attrs)
        original = original_match.group(1) if original_match else None
        color = palette.get(name.casefold(), original)
        if not color:
            return match.group(0)
        attrs = add_class(attrs, "language-slice")
        attrs = set_attr(attrs, "data-language", name)
        attrs = set_style(attrs, "fill", color)
        attrs = set_style(attrs, "stroke", color)
        attrs = set_style(attrs, "stroke-linejoin", "round")
        languages.append({"name": name, "original": original or color, "color": color})
        return f'<path{attrs}>{match.group("body")}<title>{html.escape(title)}</title>{match.group("tail")}</path>'

    source = PATH_RE.sub(enhance_slice, source)
    if not languages:
        raise ValueError("No language slices found in the generated SVG.")

    for index, item in enumerate(languages):
        name, old, color = item["name"], item["original"], item["color"]
        delay = (index * .42) % 3
        # The generator emits legend markers in the same order as the
        # language slices. Pair by order, not color value: two languages can
        # legitimately share an upstream Linguist color.
        marker_re = re.compile(r'(<rect\b(?=[^>]*\bclass="stroke-bg")(?![^>]*\blanguage-marker)[^>]*>)')
        def marker_cb(match):
            tag = match.group(1)
            tag = set_attr(tag, "fill", color)
            tag = add_class(tag, "language-marker")
            tag = set_attr(tag, "data-language", name)
            return set_attr(tag, "style", f"--flash-delay: -{delay:.2f}s")
        source = marker_re.sub(marker_cb, source, count=1)

        label_re = re.compile(rf'(<text\b[^>]*>){re.escape(name)}(?=<animate\b)')
        def label_cb(match):
            tag = add_class(match.group(1), "language-label")
            tag = set_attr(tag, "data-language", name)
            tag = set_attr(tag, "fill", color)
            tag = set_attr(tag, "style", f"--flash-delay: -{delay:.2f}s")
            return tag + name
        source = label_re.sub(label_cb, source, count=1)

    center = CENTER_RE.search(source)
    if center:
        close = source.find("</g>", center.end())
        if close >= 0:
            orbit = ('<circle cx="130" cy="130" r="122.5" class="language-orbit"/>'
                     '<circle cx="130" cy="130" r="126" class="language-orbit-secondary"/>')
            source = source[:close] + orbit + source[close:]
            center_label = ('<text x="130" y="126" class="language-center-title">LANGUAGE</text>'
                            '<text x="130" y="139" class="language-center-subtitle">STACK / ACTIVE</text>')
            insert_at = close + len(orbit)
            source = source[:insert_at] + center_label + source[insert_at:]

    cells = list(CELL_RE.finditer(source))
    if cells:
        count = min(36, len(cells))
        indices = [0] if count == 1 else sorted({round(i * (len(cells)-1) / (count-1)) for i in range(count)})
        edits = []
        for n, index in enumerate(indices):
            match = cells[index]
            opening_start = source.rfind("<g ", 0, match.start())
            opening_end = source.find(">", opening_start)
            if opening_start < 0 or opening_end < 0:
                continue
            opening = source[opening_start:opening_end]
            if "flash-contrib-pulse" in opening:
                continue
            opening = add_class(opening, "flash-contrib-pulse")
            opening = set_attr(opening, "style", f"--flash-delay: -{(n*.31)%7.4:.2f}s")
            edits.append((opening_start, opening + ">"))
        for position, replacement in sorted(edits, reverse=True):
            end = source.find(">", position) + 1
            source = source[:position] + replacement + source[end:]

    style_end = source.find("</style>")
    if style_end < 0:
        raise ValueError("The generated SVG has no style element.")
    source = source[:style_end] + CSS + source[style_end:]
    # The CSS block itself references this identifier, so checking for the
    # bare name would always skip the required SVG gradient definition.
    if 'id="flash-language-spectrum"' not in source:
        style_end = source.find("</style>") + len("</style>")
        source = source[:style_end] + GRADIENT + source[style_end:]
    root = ROOT_RE.search(source)
    if root:
        description = (MARKER + "<title>FLASH Fallen Silver — animated language contribution profile</title>"
                       "<desc>3D contribution calendar, language-specific colors, animated language chart, and motion-reduced styling.</desc>")
        source = source[:root.end()] + description + source[root.end():]
    return source

def main():
    parser = argparse.ArgumentParser(description="Enhance the FLASH Fallen Silver contribution SVG.")
    parser.add_argument("svg", nargs="?", type=Path, default=Path("profile-3d-contrib/profile-fallen-silver.svg"))
    parser.add_argument("--colors", type=Path, default=Path("profile-language-colors.json"))
    args = parser.parse_args()
    if not args.svg.is_file():
        parser.error(f"SVG file not found: {args.svg}")
    result = enhance_svg(args.svg.read_text(encoding="utf-8"), load_palette(args.colors))
    args.svg.write_text(result, encoding="utf-8")
    print(f"Enhanced {args.svg}: {len(load_palette(args.colors))} language colors; {len(result)} bytes.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
