#!/usr/bin/env python3
"""Build seamless animated GitHub profile cards from Discord collectible APNGs.

The two Discord decorations have different loop periods (Shadow: 1.5 s;
wept: 5 s). Their least common loop is 15 s, so both animations return to
their first frame together at the end of the generated 30 fps APNG.
"""
from __future__ import annotations

import argparse
import math
import struct
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FPS = 30
MAX_OUTPUT_BYTES = 90 * 1024 * 1024

LAYOUTS = (
    {
        "name": "desktop",
        "svg": "flash-badgemaxxer-credits.svg",
        "output": "flash-badgemaxxer-credits-animated.png",
        "placements": ((132, 166, 164), (584, 166, 164)),
    },
    {
        "name": "mobile",
        "svg": "flash-badgemaxxer-credits-mobile.svg",
        "output": "flash-badgemaxxer-credits-mobile-animated.png",
        "placements": ((142, 181, 164), (142, 516, 164)),
    },
)


def apng_metadata(path: Path) -> tuple[int, int, int]:
    """Return APNG frame count, loop count and total duration in milliseconds."""
    image = Image.open(path)
    if image.format != "PNG":
        raise RuntimeError(f"{path.name}: expected PNG/APNG, got {image.format}")
    frame_count = getattr(image, "n_frames", 1)
    if frame_count < 2:
        raise RuntimeError(f"{path.name}: the Discord endpoint returned a static PNG")
    durations = []
    for frame_index in range(frame_count):
        image.seek(frame_index)
        duration = float(image.info.get("duration", 0))
        if duration <= 0:
            raise RuntimeError(f"{path.name}: frame {frame_index} has no duration")
        durations.append(duration)
    loops = int(image.info.get("loop", 0))
    return frame_count, loops, round(sum(durations))


def inspect_apng(path: Path, expected_dimensions: tuple[int, int], expected_frames: int) -> None:
    """Validate APNG control chunks without decoding hundreds of full-canvas frames."""
    data = path.read_bytes()
    if data[:8] != bytes((137, 80, 78, 71, 13, 10, 26, 10)):
        raise RuntimeError(f"{path.name}: invalid PNG signature")

    offset = 8
    dimensions = None
    declared_frames = None
    loops = None
    frame_controls = 0
    saw_end = False
    while offset + 12 <= len(data):
        chunk_length = struct.unpack(">I", data[offset : offset + 4])[0]
        chunk_type = data[offset + 4 : offset + 8]
        payload_start = offset + 8
        payload_end = payload_start + chunk_length
        if payload_end + 4 > len(data):
            raise RuntimeError(f"{path.name}: truncated PNG chunk")
        payload = data[payload_start:payload_end]
        if chunk_type == b"IHDR":
            dimensions = struct.unpack(">II", payload[:8])
        elif chunk_type == b"acTL":
            declared_frames, loops = struct.unpack(">II", payload[:8])
        elif chunk_type == b"fcTL":
            frame_controls += 1
        elif chunk_type == b"IEND":
            saw_end = True
            break
        offset = payload_end + 4

    if not saw_end:
        raise RuntimeError(f"{path.name}: missing IEND")
    if dimensions != expected_dimensions:
        raise RuntimeError(f"{path.name}: expected {expected_dimensions}, got {dimensions}")
    if declared_frames != expected_frames or frame_controls != expected_frames:
        raise RuntimeError(
            f"{path.name}: expected {expected_frames} frames, "
            f"declared={declared_frames}, controls={frame_controls}"
        )
    if loops != 0:
        raise RuntimeError(f"{path.name}: expected infinite loop (0), got {loops}")
    if len(data) > MAX_OUTPUT_BYTES:
        raise RuntimeError(f"{path.name}: output is unexpectedly large ({len(data)} bytes)")


def render_layout(
    layout: dict,
    shadow_path: Path,
    wept_path: Path,
    output_dir: Path,
    duration_seconds: int,
    frame_count: int,
) -> None:
    svg_path = ASSETS / layout["svg"]
    if not svg_path.is_file():
        raise FileNotFoundError(svg_path)

    output_path = output_dir / layout["output"]
    placements = layout["placements"]
    (shadow_cx, shadow_cy, shadow_size), (wept_cx, wept_cy, wept_size) = placements
    shadow_xy = (round(shadow_cx - shadow_size / 2), round(shadow_cy - shadow_size / 2))
    wept_xy = (round(wept_cx - wept_size / 2), round(wept_cy - wept_size / 2))

    # CairoSVG rasterizes the authored profile card; ffmpeg then overlays both
    # native animated Discord assets with alpha preserved and synchronized loops.
    with tempfile.TemporaryDirectory(prefix="discord-profile-") as temp_dir:
        base_png = Path(temp_dir) / f"{layout['name']}-base.png"
        import cairosvg

        cairosvg.svg2png(url=str(svg_path), write_to=str(base_png))

        command = [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-loop",
            "1",
            "-framerate",
            str(FPS),
            "-i",
            str(base_png),
            "-stream_loop",
            "-1",
            "-i",
            str(shadow_path),
            "-stream_loop",
            "-1",
            "-i",
            str(wept_path),
            "-filter_complex",
            (
                f"[1:v]scale={shadow_size}:{shadow_size}:flags=lanczos[shadow];"
                f"[2:v]scale={wept_size}:{wept_size}:flags=lanczos[wept];"
                f"[0:v][shadow]overlay=x={shadow_xy[0]}:y={shadow_xy[1]}[tmp];"
                f"[tmp][wept]overlay=x={wept_xy[0]}:y={wept_xy[1]},fps={FPS}[out]"
            ),
            "-map",
            "[out]",
            "-t",
            str(duration_seconds),
            "-plays",
            "0",
            "-pred",
            "mixed",
            "-f",
            "apng",
            str(output_path),
        ]
        subprocess.run(command, check=True)

    with Image.open(base_png) if False else tempfile.TemporaryDirectory():
        pass

    # Read dimensions from the source SVG's declared canvas to validate the output.
    import re

    svg_text = svg_path.read_text(encoding="utf-8")
    match = re.search(r"<svg[^>]*\bwidth=\"(\d+)\"[^>]*\bheight=\"(\d+)\"", svg_text)
    if not match:
        raise RuntimeError(f"{svg_path.name}: could not read SVG canvas dimensions")
    dimensions = (int(match.group(1)), int(match.group(2)))
    inspect_apng(output_path, dimensions, frame_count)
    print(
        f"{output_path.relative_to(ROOT)}: {output_path.stat().st_size:,} bytes, "
        f"{dimensions[0]}x{dimensions[1]}, {frame_count} frames, "
        f"{duration_seconds}s seamless loop"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shadow", type=Path, required=True, help="Shadow Discord APNG")
    parser.add_argument("--wept", type=Path, required=True, help="wept Discord APNG")
    parser.add_argument("--output-dir", type=Path, default=ASSETS)
    args = parser.parse_args()

    shadow = args.shadow.resolve()
    wept = args.wept.resolve()
    if not shadow.is_file() or not wept.is_file():
        raise FileNotFoundError("Both downloaded Discord decorations must exist")

    shadow_frames, _, shadow_duration = apng_metadata(shadow)
    wept_frames, _, wept_duration = apng_metadata(wept)
    duration_ms = math.lcm(shadow_duration, wept_duration)
    if duration_ms % (1000 // FPS) != 0:
        raise RuntimeError("The Discord loop periods do not align cleanly to the selected frame rate")
    duration_seconds = duration_ms // 1000
    frame_count = duration_seconds * FPS
    if frame_count > 900:
        raise RuntimeError(f"Unexpectedly long synchronized animation: {frame_count} frames")

    print(
        f"Shadow source: {shadow_frames} frames / {shadow_duration} ms; "
        f"wept source: {wept_frames} frames / {wept_duration} ms; "
        f"shared loop: {duration_seconds}s ({frame_count} frames at {FPS} fps)"
    )
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for layout in LAYOUTS:
        render_layout(
            layout,
            shadow,
            wept,
            args.output_dir,
            duration_seconds,
            frame_count,
        )


if __name__ == "__main__":
    main()
