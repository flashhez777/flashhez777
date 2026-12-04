#!/usr/bin/env python3
"""Switch the site to the rendered 4K Orbiter loop only after both assets validate."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

VIDEO = Path("assets/flash-fallen-orbiter-4k.mp4")
POSTER = Path("assets/flash-fallen-orbiter-poster.webp")
OLD_INDEX_IMAGE = "<a class=\"orbiter-render-link\" href=\"https://github.com/flashhez777/flashhez777/actions/workflows/orbiter-render.yml\" target=\"_blank\" rel=\"noopener noreferrer\" aria-label=\"Open the Orbiter Render workflow in a new tab\">\n            <img src=\"./assets/flash-fallen-orbiter-reference.webp\" width=\"800\" height=\"450\" alt=\"Photorealistic Warframe-inspired Orbiter bridge: an armored operator at left, glowing blue navigation hologram at center, blue planet and orbital cathedral beyond the panoramic segmented canopy\" fetchpriority=\"high\" decoding=\"async\">\n            <span class=\"orbiter-render-cta\" aria-hidden=\"true\">OPEN ORBITER RENDER ↗</span>\n          </a>"
NEW_VIDEO = """<a class="orbiter-render-link" href="https://github.com/flashhez777/flashhez777/actions/workflows/orbiter-render.yml" target="_blank" rel="noopener noreferrer" aria-label="Open the Orbiter Render workflow in a new tab">
            <video class="orbiter-hero-video" data-origin-orbiter autoplay muted loop playsinline preload="metadata" poster="./assets/flash-fallen-orbiter-poster.webp" aria-label="Native 4K animated three-dimensional Orbiter bridge with a panoramic canopy, armored operator, navigation altar, Orokin detailing and illuminated systems consoles">
              <source src="./assets/flash-fallen-orbiter-4k.mp4" type="video/mp4">
              <img src="./assets/flash-fallen-orbiter-poster.webp" width="3840" height="2160" alt="Native 4K rendered three-dimensional Orbiter bridge with a panoramic canopy, armored operator, floating navigation hologram, starboard console and Orokin metalwork">
            </video>
            <span class="orbiter-render-cta" aria-hidden="true">OPEN ORBITER RENDER ↗</span>
          </a>"""
OLD_README_IMAGE = "<a href=\"https://github.com/flashhez777/flashhez777/actions/workflows/orbiter-render.yml\" target=\"_blank\" rel=\"noopener noreferrer\"><img src=\"./assets/flash-fallen-orbiter-reference.webp\" width=\"100%\" alt=\"Photorealistic Orbiter bridge with an armored operator, glowing blue navigation hologram, blue planet and Orokin orbital structure; open the 4K render workflow\" /></a>"
NEW_README_IMAGE = "<a href=\"https://github.com/flashhez777/flashhez777/actions/workflows/orbiter-render.yml\" target=\"_blank\" rel=\"noopener noreferrer\"><img src=\"./assets/flash-fallen-orbiter-poster.webp\" width=\"100%\" alt=\"Native 4K animated three-dimensional Orbiter bridge rendered with Blender; open the Orbiter Render workflow\" /></a>"


def activate(root: Path) -> None:
    video = root / VIDEO
    poster = root / POSTER
    if not video.is_file() or video.stat().st_size < 100_000:
        raise ValueError(f"Native 4K Orbiter video is missing or too small: {video}")
    if not poster.is_file() or poster.stat().st_size < 100_000:
        raise ValueError(f"Native 4K Orbiter poster is missing or too small: {poster}")

    index_path = root / "index.html"
    readme_path = root / "README.md"
    index = index_path.read_text(encoding="utf-8")
    readme = readme_path.read_text(encoding="utf-8")
    if OLD_INDEX_IMAGE in index:
        index = index.replace(OLD_INDEX_IMAGE, NEW_VIDEO, 1)
    elif 'data-origin-orbiter' not in index:
        raise ValueError("The expected original hero image was not found in index.html.")
    for source in ("./assets/flash-fallen-orbiter-reference.webp", "./assets/flash-fallen-hero.svg"):
        marker = 'content="' + source + '"'
        if marker in index:
            index = index.replace(
                marker,
                'content="./assets/flash-fallen-orbiter-poster.webp"',
                1,
            )
    if OLD_README_IMAGE in readme:
        readme = readme.replace(OLD_README_IMAGE, NEW_README_IMAGE, 1)
    elif "flash-fallen-orbiter-poster.webp" not in readme:
        raise ValueError("The expected original hero image was not found in README.md.")

    if "https://github.com/flashhez777/flashhez777/actions/workflows/orbiter-render.yml" not in index:
        raise ValueError("The Orbiter hero must link to its GitHub render workflow.")
    if "https://github.com/flashhez777/flashhez777/actions/workflows/orbiter-render.yml" not in readme:
        raise ValueError("The README hero must link to its GitHub render workflow.")

    if "./assets/origin-orbiter-video.js" not in index:
        script_tag = '  <script src="./assets/origin-system-motion.js" defer></script>'
        if script_tag not in index:
            raise ValueError("Could not locate the local script insertion point in index.html.")
        index = index.replace(
            script_tag,
            script_tag + '\n  <script src="./assets/origin-orbiter-video.js" defer></script>',
            1,
        )

    index_path.write_text(index, encoding="utf-8", newline="\n")
    readme_path.write_text(readme, encoding="utf-8", newline="\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="Activate the native 4K Orbiter video after validating its assets.")
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    try:
        activate(args.root.resolve())
    except (OSError, ValueError) as exc:
        print(f"Orbiter activation failed: {exc}", file=sys.stderr)
        return 1
    print("Activated the native 3840x2160 Blender-rendered Orbiter hero in index.html and README.md.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
