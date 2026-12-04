#!/usr/bin/env python3
"""Build a seamless 4K animated Orbiter hero from the supplied still image.

Uses Pillow for deterministic atmosphere/hologram overlays and FFmpeg/libx264
for the final 3840x2160 H.264 MP4. No paid APIs or external services required.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps

WIDTH = 3840
HEIGHT = 2160
FPS = 24
FRAMES = 144  # 6-second seamless loop


def run(command: list[str]) -> None:
    subprocess.run(command, check=True)


def make_poster(source: Path, poster: Path) -> None:
    image = Image.open(source).convert("RGB")
    image = ImageOps.fit(image, (WIDTH, HEIGHT), method=Image.Resampling.LANCZOS, centering=(0.5, 0.5))
    image = ImageEnhance.Contrast(image).enhance(1.035)
    image = ImageEnhance.Color(image).enhance(1.045)
    image = ImageEnhance.Sharpness(image).enhance(1.12)
    image.save(poster, "WEBP", quality=94, method=6)


def star_field(seed: int = 1877) -> list[tuple[float, float, float, float, float]]:
    rng = random.Random(seed)
    points: list[tuple[float, float, float, float, float]] = []
    windows = [(90, 90, 515, 325), (545, 75, 935, 305)]
    for _ in range(78):
        x1, y1, x2, y2 = rng.choice(windows)
        x = rng.uniform(x1, x2)
        y = rng.uniform(y1, y2)
        if 350 < x < 565 and 205 < y < 350:
            continue
        points.append((x, y, rng.choice((0.55, 0.75, 1.0, 1.25)), rng.uniform(0, math.tau), rng.uniform(0.5, 1.8)))
    return points


def make_overlay_frame(frame: int, output: Path, stars: list[tuple[float, float, float, float, float]]) -> None:
    w, h = 960, 540
    phase = 2 * math.pi * frame / FRAMES
    base = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow, "RGBA")
    draw = ImageDraw.Draw(base, "RGBA")

    for x, y, radius, offset, speed in stars:
        twinkle = 0.34 + 0.66 * (0.5 + 0.5 * math.sin(phase * speed + offset))
        alpha = int(10 + 35 * twinkle)
        xx = x + 1.25 * math.sin(phase + offset)
        yy = y + 0.9 * math.cos(phase * 0.8 + offset)
        r = radius
        draw.ellipse((xx-r, yy-r, xx+r, yy+r), fill=(151, 213, 255, alpha))
        if radius > 1.1:
            draw.line((xx-r*2.0, yy, xx+r*2.0, yy), fill=(120, 198, 255, alpha//3), width=1)

    # Central navigation globe: slow rotating orbital wire arcs and tiny energy nodes.
    cx, cy = 480, 276
    angle = phase * 0.22
    rings = ((45, 28, 0.10, 52, 2), (58, 17, -0.15, 34, 1), (35, 40, 0.24, 25, 1))
    for ring_index, (rx, ry, tilt, alpha, width) in enumerate(rings):
        pts = []
        for step in range(121):
            a = (step / 120) * math.tau
            theta = a + angle * (1 if ring_index % 2 == 0 else -0.72)
            xx = rx * math.cos(theta)
            yy = ry * math.sin(theta)
            px = cx + xx * math.cos(tilt) - yy * math.sin(tilt)
            py = cy + xx * math.sin(tilt) + yy * math.cos(tilt)
            pts.append((px, py))
        draw.line(pts, fill=(73, 192, 255, alpha), width=width, joint="curve")

    pulse = 0.5 + 0.5 * math.sin(phase)
    halo_alpha = int(13 + pulse * 18)
    glow_draw.ellipse((cx-70, cy-40, cx+70, cy+40), outline=(43, 171, 255, halo_alpha), width=8)
    glow_draw.ellipse((cx-48, cy-27, cx+48, cy+27), outline=(90, 213, 255, int(halo_alpha*0.75)), width=5)

    rng = random.Random(4271)
    for _ in range(24):
        ox = rng.uniform(-35, 35)
        oy = rng.uniform(-45, 45)
        speed = rng.uniform(0.12, 0.45)
        start = rng.uniform(0, math.tau)
        u = (frame / FRAMES + (start / math.tau)) % 1.0
        xx = cx + ox + math.sin(phase + start) * 2.2
        yy = cy + oy - u * 42
        yy = cy + ((yy - cy + 48) % 96) - 48
        alpha = int(16 + 38 * (0.5 + 0.5 * math.sin(phase * speed + start)))
        radius = rng.choice((1.0, 1.3, 1.8))
        draw.ellipse((xx-radius, yy-radius, xx+radius, yy+radius), fill=(102, 213, 255, alpha))

    sun_x, sun_y = 329, 130
    sun_alpha = int(9 + 12 * (0.5 + 0.5 * math.sin(phase + 0.7)))
    glow_draw.ellipse((sun_x-42, sun_y-42, sun_x+42, sun_y+42), fill=(255, 227, 181, sun_alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(5))
    Image.alpha_composite(glow, base).save(output, "PNG", compress_level=1)


def render(source: Path, video: Path, poster: Path, work: Path) -> dict[str, object]:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg and ffprobe are required.")
    source = source.resolve()
    poster.parent.mkdir(parents=True, exist_ok=True)
    video.parent.mkdir(parents=True, exist_ok=True)
    work.mkdir(parents=True, exist_ok=True)
    make_poster(source, poster)

    stars = star_field()
    overlay_dir = work / "overlay"
    overlay_dir.mkdir(exist_ok=True)
    for frame in range(FRAMES):
        make_overlay_frame(frame, overlay_dir / f"fx_{frame:04d}.png", stars)

    intermediate = work / "orbiter-motion-1080p.mp4"
    filter_complex = (
        "[0:v]scale=1920:1080:flags=lanczos,setsar=1,format=yuv420p[base];"
        "[1:v]format=rgba[fx];"
        "[base][fx]overlay=0:0:shortest=1:format=auto,"
        "eq=contrast=1.015:saturation=1.025:brightness=0.001,setsar=1[out]"
    )
    run([
        ffmpeg, "-hide_banner", "-loglevel", "warning", "-y",
        "-loop", "1", "-framerate", str(FPS), "-i", str(source),
        "-framerate", str(FPS), "-i", str(overlay_dir / "fx_%04d.png"),
        "-filter_complex", filter_complex,
        "-map", "[out]", "-an", "-frames:v", str(FRAMES),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
        "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-fps_mode", "cfr", "-movflags", "+faststart", str(intermediate),
    ])
    run([
        ffmpeg, "-hide_banner", "-loglevel", "warning", "-y",
        "-i", str(intermediate), "-vf", f"scale={WIDTH}:{HEIGHT}:flags=lanczos,setsar=1",
        "-an", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
        "-threads", "8", "-profile:v", "high", "-level:v", "5.1",
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-fps_mode", "cfr",
        "-movflags", "+faststart", str(video),
    ])

    probe = subprocess.run(
        [ffprobe, "-v", "error", "-select_streams", "v:0", "-count_frames",
         "-show_entries", "stream=codec_name,width,height,r_frame_rate,pix_fmt,sample_aspect_ratio,display_aspect_ratio,nb_read_frames,duration,bit_rate",
         "-of", "json", str(video)],
        check=True, capture_output=True, text=True,
    )
    stream = json.loads(probe.stdout)["streams"][0]
    required = {
        "codec_name": "h264", "width": WIDTH, "height": HEIGHT,
        "r_frame_rate": f"{FPS}/1", "pix_fmt": "yuv420p",
        "sample_aspect_ratio": "1:1", "display_aspect_ratio": "16:9",
        "nb_read_frames": str(FRAMES),
    }
    for key, expected in required.items():
        if str(stream.get(key)) != str(expected):
            raise RuntimeError(f"Invalid output {key}: {stream.get(key)!r}; expected {expected!r}")
    if float(stream.get("duration", 0)) < 5.9:
        raise RuntimeError(f"Video duration unexpectedly short: {stream.get('duration')}")
    if video.stat().st_size < 100_000:
        raise RuntimeError("MP4 output unexpectedly small.")
    return {
        "video": str(video), "poster": str(poster), "video_bytes": video.stat().st_size,
        "poster_bytes": poster.stat().st_size, "stream": stream,
        "source_size": Image.open(source).size,
        "method": "Lanczos 4K upscale + deterministic seamless motion overlays; not a native 3D render",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate an upscaled, looping 4K Orbiter motion video.")
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--poster", type=Path, required=True)
    parser.add_argument("--work", type=Path, default=Path(tempfile.gettempdir()) / "flash-orbiter-render")
    args = parser.parse_args()
    try:
        result = render(args.source, args.video, args.poster, args.work)
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError, KeyError) as exc:
        print(f"Orbiter render failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
