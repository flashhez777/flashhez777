#!/usr/bin/env python3
"""Build a synchronized, self-contained animated GitHub profile card.

Composites the original Discord APNG decorations for Shadow, wept and rockyln.
Rocky’s full-color blue avatar and the blue SVG overlay are retained; this
build never desaturates or recolors Rocky’s portrait or decoration.
"""
from __future__ import annotations

import argparse
import base64
import math
import re
import struct
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageStat

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
FPS = 30
MAX_OUTPUT_BYTES = 160 * 1024 * 1024
RING_SOURCE_FRAMES = FPS
WEBP_FPS = 12
WEBP_QUALITY = 72
RENDER_SCALE = 2
MAX_WEBP_BYTES = 8 * 1024 * 1024

LAYOUTS = (
    {
        "name": "desktop",
        "svg": "flash-badgemaxxer-credits.svg",
        "output": "flash-badgemaxxer-credits-animated.png",
        "placements": {
            "shadow": (132, 166, 164),
            "wept": (584, 166, 164),
            "rocky": (1036, 166, 164),
            "ring": (584, 166, 156),
        },
    },
    {
        "name": "mobile",
        "svg": "flash-badgemaxxer-credits-mobile.svg",
        "output": "flash-badgemaxxer-credits-mobile-animated.png",
        "placements": {
            "shadow": (142, 181, 164),
            "wept": (142, 516, 164),
            "rocky": (142, 851, 164),
            "ring": (142, 516, 156),
        },
    },
)


def apng_metadata(path: Path) -> tuple[int, int, int, int, int]:
    """Return APNG frame count, loop count, duration and canvas dimensions."""
    image = Image.open(path)
    if image.format != "PNG":
        raise RuntimeError(f"{path.name}: expected PNG/APNG, got {image.format}")
    frame_count = getattr(image, "n_frames", 1)
    if frame_count < 2:
        raise RuntimeError(f"{path.name}: Discord endpoint returned a static PNG")
    durations = []
    for frame_index in range(frame_count):
        image.seek(frame_index)
        duration = float(image.info.get("duration", 0))
        if duration <= 0:
            raise RuntimeError(f"{path.name}: frame {frame_index} has no duration")
        durations.append(duration)
    loops = int(image.info.get("loop", 0))
    width, height = image.size
    if loops != 0:
        raise RuntimeError(f"{path.name}: expected infinite source loop, got {loops}")
    return frame_count, loops, round(sum(durations)), width, height


def inspect_apng(path: Path, expected_dimensions: tuple[int, int], expected_frames: int) -> None:
    """Validate APNG control chunks without decoding every output frame."""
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
        raise RuntimeError(f"{path.name}: unexpectedly large output ({len(data)} bytes)")



def inspect_animated_webp(
    path: Path,
    expected_dimensions: tuple[int, int],
    expected_frames: int,
    expected_duration_ms: int,
) -> None:
    """Validate animated WebP dimensions, looping, frame count and total timing."""
    with Image.open(path) as image:
        if image.format != "WEBP":
            raise RuntimeError(f"{path.name}: expected animated WebP, got {image.format}")
        if image.size != expected_dimensions:
            raise RuntimeError(
                f"{path.name}: expected {expected_dimensions}, got {image.size}"
            )
        if getattr(image, "n_frames", 1) != expected_frames:
            raise RuntimeError(
                f"{path.name}: expected {expected_frames} frames, "
                f"got {getattr(image, 'n_frames', 1)}"
            )
        if int(image.info.get("loop", -1)) != 0:
            raise RuntimeError(f"{path.name}: expected an infinite WebP loop")

    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise RuntimeError(f"{path.name}: invalid WebP RIFF header")

    offset = 12
    frame_durations: list[int] = []
    animation_loop = None
    saw_end = False
    while offset + 8 <= len(data):
        chunk_type = data[offset : offset + 4]
        chunk_length = int.from_bytes(data[offset + 4 : offset + 8], "little")
        payload_start = offset + 8
        payload_end = payload_start + chunk_length
        if payload_end > len(data):
            raise RuntimeError(f"{path.name}: truncated {chunk_type!r} chunk")
        payload = data[payload_start:payload_end]
        if chunk_type == b"ANIM":
            if len(payload) < 6:
                raise RuntimeError(f"{path.name}: invalid ANIM control chunk")
            animation_loop = int.from_bytes(payload[4:6], "little")
        elif chunk_type == b"ANMF":
            if len(payload) < 16:
                raise RuntimeError(f"{path.name}: invalid ANMF frame chunk")
            frame_durations.append(int.from_bytes(payload[12:15], "little"))
        elif chunk_type == b"XEND":
            saw_end = True
            break
        offset = payload_end + (chunk_length & 1)

    if animation_loop != 0:
        raise RuntimeError(f"{path.name}: missing infinite-loop ANIM control chunk")
    if len(frame_durations) != expected_frames:
        raise RuntimeError(
            f"{path.name}: expected {expected_frames} ANMF chunks, "
            f"got {len(frame_durations)}"
        )
    actual_duration_ms = sum(frame_durations)
    if abs(actual_duration_ms - expected_duration_ms) > 50:
        raise RuntimeError(
            f"{path.name}: expected about {expected_duration_ms} ms, "
            f"got {actual_duration_ms} ms"
        )
    if path.stat().st_size > MAX_WEBP_BYTES:
        raise RuntimeError(
            f"{path.name}: animated WebP exceeds the 2 MiB profile-asset budget"
        )


def draw_silver_ring_frame(index: int, total: int, size: int = 288) -> Image.Image:
    """Draw a restrained silver orbit ring for wept without glow, fog or flame."""
    frame = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(frame)
    center = size / 2
    phase = (2 * math.pi * index) / total

    draw.ellipse(
        (center - 116, center - 116, center + 116, center + 116),
        outline=(247, 245, 251, 205),
        width=3,
    )
    for segment in range(3):
        start = math.degrees(phase) + segment * 120
        draw.arc(
            (center - 129, center - 129, center + 129, center + 129),
            start=start,
            end=start + 23,
            fill=(233, 229, 240, 190),
            width=3,
        )
    for dot in range(20):
        angle = -phase + (2 * math.pi * dot / 20)
        radius = 130
        x = center + math.cos(angle) * radius
        y = center + math.sin(angle) * radius
        alpha = 95 + int(75 * (0.5 + 0.5 * math.sin(phase * 2 + dot)))
        dot_radius = 1.8 if dot % 4 else 2.8
        draw.ellipse(
            (x - dot_radius, y - dot_radius, x + dot_radius, y + dot_radius),
            fill=(255, 255, 255, alpha),
        )
    pulse = 113 + 1.5 * math.sin(phase)
    draw.ellipse(
        (center - pulse, center - pulse, center + pulse, center + pulse),
        outline=(216, 213, 226, 85),
        width=1,
    )
    return frame


def build_silver_ring_apng(output: Path, temp_dir: Path, size: int = 288) -> None:
    """Build a one-second 30 fps transparent orbit APNG for ffmpeg to loop."""
    frame_dir = temp_dir / "silver-ring-frames"
    frame_dir.mkdir(parents=True, exist_ok=True)
    for index in range(RING_SOURCE_FRAMES):
        draw_silver_ring_frame(index, RING_SOURCE_FRAMES, size=size).save(
            frame_dir / f"ring-{index:03d}.png",
            optimize=True,
        )
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-framerate", str(FPS),
        "-i", str(frame_dir / "ring-%03d.png"),
        "-frames:v", str(RING_SOURCE_FRAMES),
        "-plays", "0", "-pred", "mixed", "-f", "apng", str(output),
    ]
    subprocess.run(command, check=True)


def svg_dimensions(svg_path: Path) -> tuple[int, int]:
    svg_text = svg_path.read_text(encoding="utf-8")
    match = re.search(r'<svg[^>]*\bwidth="(\d+)"[^>]*\bheight="(\d+)"', svg_text)
    if not match:
        raise RuntimeError(f"{svg_path.name}: could not read SVG canvas dimensions")
    return int(match.group(1)), int(match.group(2))


def validate_rocky_avatar_asset(avatar_path: Path) -> None:
    """Reject the old tiny/broken avatar and ensure the restored blue portrait is usable."""
    if not avatar_path.is_file():
        raise FileNotFoundError(f"Rocky avatar asset is missing: {avatar_path}")
    with Image.open(avatar_path) as avatar:
        if avatar.format != "WEBP":
            raise RuntimeError(f"Rocky avatar must be WebP, got {avatar.format}")
        if avatar.width < 256 or avatar.height < 256:
            raise RuntimeError(
                f"Rocky avatar is too small: {avatar.width}x{avatar.height}; "
                "expected at least 256x256"
            )
        avatar.load()
        rgba = avatar.convert("RGBA")
        if rgba.getchannel("A").getextrema() == (0, 0):
            raise RuntimeError("Rocky avatar is fully transparent.")
        red, _green, blue = ImageStat.Stat(rgba.convert("RGB")).mean
        if blue <= red:
            raise RuntimeError(
                "Rocky avatar no longer appears blue; refusing to publish a "
                "mistakenly desaturated or replaced portrait."
            )


def validate_profile_avatar_asset(avatar_path: Path, minimum_dimension: int = 64) -> None:
    """Validate a local profile portrait before embedding or composing it."""
    if not avatar_path.is_file():
        raise FileNotFoundError(f"Profile avatar asset is missing: {avatar_path}")
    try:
        with Image.open(avatar_path) as avatar:
            if avatar.format != "WEBP":
                raise RuntimeError(
                    f"{avatar_path.name}: expected WebP, got {avatar.format}"
                )
            if avatar.width < minimum_dimension or avatar.height < minimum_dimension:
                raise RuntimeError(
                    f"{avatar_path.name}: image is too small: "
                    f"{avatar.width}x{avatar.height}; expected at least "
                    f"{minimum_dimension}x{minimum_dimension}"
                )
            avatar.load()
            rgba = avatar.convert("RGBA")
            if rgba.getchannel("A").getextrema() == (0, 0):
                raise RuntimeError(f"{avatar_path.name}: image is fully transparent.")
    except OSError as exc:
        raise RuntimeError(f"{avatar_path.name}: invalid or unreadable WebP image.") from exc


def validate_rocky_avatar_asset(avatar_path: Path) -> None:
    """Require Rocky's restored full-resolution blue avatar."""
    validate_profile_avatar_asset(avatar_path, minimum_dimension=256)
    with Image.open(avatar_path) as avatar:
        red, _green, blue = ImageStat.Stat(avatar.convert("RGB")).mean
        if blue <= red:
            raise RuntimeError(
                "Rocky avatar no longer appears blue; refusing to publish a "
                "mistakenly desaturated or replaced portrait."
            )


def validate_embedded_profile_avatar(
    svg_path: Path,
    avatar_path: Path,
    clip_id: str,
) -> None:
    """Require an SVG to embed the exact verified local profile portrait."""
    svg_text = svg_path.read_text(encoding="utf-8")
    image_pattern = r'<image href="data:image/webp;base64,([A-Za-z0-9+/=]+)"[^>]*/>'
    matches = [
        candidate
        for candidate in re.finditer(image_pattern, svg_text)
        if f'clip-path="url(#{clip_id})"' in candidate.group(0)
    ]
    if len(matches) != 1:
        raise RuntimeError(
            f"{svg_path.name}: expected exactly one embedded {clip_id} WebP portrait."
        )
    match = matches[0]
    try:
        embedded = base64.b64decode(match.group(1), validate=True)
    except ValueError as exc:
        raise RuntimeError(
            f"{svg_path.name}: invalid {clip_id} avatar data URI."
        ) from exc
    if embedded != avatar_path.read_bytes():
        raise RuntimeError(
            f"{svg_path.name}: embedded {clip_id} portrait does not match "
            f"{avatar_path.name}."
        )


def validate_embedded_rocky_avatar(svg_path: Path, avatar_path: Path) -> None:
    """Backward-compatible wrapper for the Rocky portrait validator."""
    validate_embedded_profile_avatar(svg_path, avatar_path, "rockyClip")

def render_layout(
    layout: dict,
    shadow_path: Path,
    wept_path: Path,
    rocky_path: Path,
    output_dir: Path,
    duration_ms: int,
    frame_count: int,
    playback_factors: dict[str, float],
) -> None:
    svg_path = ASSETS / layout["svg"]
    if not svg_path.is_file():
        raise FileNotFoundError(svg_path)
    output_path = output_dir.resolve() / layout["output"]
    placements = layout["placements"]
    base_width, base_height = svg_dimensions(svg_path)
    dimensions = (base_width * RENDER_SCALE, base_height * RENDER_SCALE)
    positions = {
        key: (
            round((cx - size / 2) * RENDER_SCALE),
            round((cy - size / 2) * RENDER_SCALE),
            size * RENDER_SCALE,
        )
        for key, (cx, cy, size) in placements.items()
    }

    with tempfile.TemporaryDirectory(prefix="discord-profile-") as temp_name:
        temp_dir = Path(temp_name)
        base_png = temp_dir / f"{layout['name']}-base.png"
        ring_apng = temp_dir / "wept-silver-ring.png"
        import cairosvg
        cairosvg.svg2png(
            url=str(svg_path),
            write_to=str(base_png),
            output_width=dimensions[0],
            output_height=dimensions[1],
        )
        for avatar_name, clip_id in (
            ("shadow-avatar.webp", "shadowClip"),
            ("wept-avatar.webp", "weptClip"),
            ("rockykln-avatar.webp", "rockyClip"),
        ):
            validate_embedded_profile_avatar(
                svg_path,
                ASSETS / avatar_name,
                clip_id,
            )
        build_silver_ring_apng(ring_apng, temp_dir, size=288 * RENDER_SCALE)

        shadow_x, shadow_y, shadow_size = positions["shadow"]
        wept_x, wept_y, wept_size = positions["wept"]
        rocky_x, rocky_y, rocky_size = positions["rocky"]
        ring_x, ring_y, ring_size = positions["ring"]

        command = [
            "ffmpeg",
            "-hide_banner", "-loglevel", "error", "-y",
            "-loop", "1", "-framerate", str(FPS), "-i", str(base_png),
            "-stream_loop", "-1", "-i", str(shadow_path),
            "-stream_loop", "-1", "-i", str(wept_path),
            "-stream_loop", "-1", "-i", str(rocky_path),
            "-stream_loop", "-1", "-i", str(ring_apng),
            "-filter_complex",
            (
                f"[1:v]setpts=PTS*{playback_factors['Shadow']:.9f},scale={shadow_size}:{shadow_size}:flags=lanczos[shadow];"
                f"[2:v]setpts=PTS*{playback_factors['wept']:.9f},scale={wept_size}:{wept_size}:flags=lanczos[wept];"
                f"[3:v]setpts=PTS*{playback_factors['rockykln']:.9f},scale={rocky_size}:{rocky_size}:flags=lanczos[rocky];"
                f"[4:v]scale={ring_size}:{ring_size}:flags=lanczos,format=rgba[ring];"
                f"[0:v][shadow]overlay=x={shadow_x}:y={shadow_y}[a];"
                f"[a][wept]overlay=x={wept_x}:y={wept_y}[b];"
                f"[b][rocky]overlay=x={rocky_x}:y={rocky_y}[c];"
                f"[c][ring]overlay=x={ring_x}:y={ring_y},fps={FPS}[out]"
            ),
            "-map", "[out]",
            "-t", f"{duration_ms / 1000:.6f}",
            "-plays", "0",
            "-pred", "mixed",
            "-f", "apng",
            str(output_path),
        ]
        subprocess.run(command, check=True)

    inspect_apng(output_path, dimensions, frame_count)

    # GitHub and mobile README previews use a smaller animated WebP derivative.
    # The lossless 30 fps APNG master remains alongside the 12 fps WebP preview.
    webp_output_path = output_path.with_suffix(".webp")
    webp_command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(output_path),
        "-vf", f"fps={WEBP_FPS}",
        "-c:v", "libwebp_anim",
        "-lossless", "0",
        "-q:v", str(WEBP_QUALITY),
        "-compression_level", "6",
        "-loop", "0",
        "-an",
        str(webp_output_path),
    ]
    subprocess.run(webp_command, check=True)
    webp_frame_count = round(duration_ms * WEBP_FPS / 1000)
    inspect_animated_webp(
        webp_output_path,
        dimensions,
        webp_frame_count,
        duration_ms,
    )

    print(
        f"{output_path.relative_to(ROOT)}: {output_path.stat().st_size:,} bytes, "
        f"{dimensions[0]}x{dimensions[1]}, {frame_count} frames at {FPS} fps"
    )
    print(
        f"{webp_output_path.relative_to(ROOT)}: "
        f"{webp_output_path.stat().st_size:,} bytes, "
        f"{dimensions[0]}x{dimensions[1]}, {webp_frame_count} frames "
        f"at {WEBP_FPS} fps, {duration_ms / 1000:g}s seamless loop"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shadow", type=Path, required=True, help="Shadow Discord APNG")
    parser.add_argument("--wept", type=Path, required=True, help="wept Discord APNG")
    parser.add_argument("--rocky", type=Path, required=True, help="rockykln Discord APNG")
    parser.add_argument("--output-dir", type=Path, default=ASSETS)
    args = parser.parse_args()

    sources = {
        "Shadow": args.shadow.resolve(),
        "wept": args.wept.resolve(),
        "rockykln": args.rocky.resolve(),
    }
    for name, path in sources.items():
        if not path.is_file():
            raise FileNotFoundError(f"{name} Discord decoration is missing: {path}")

    validate_profile_avatar_asset(ASSETS / "shadow-avatar.webp")
    validate_profile_avatar_asset(ASSETS / "wept-avatar.webp")
    validate_rocky_avatar_asset(ASSETS / "rockykln-avatar.webp")
    metadata = {name: apng_metadata(path) for name, path in sources.items()}
    for name, (frames, loops, duration, width, height) in metadata.items():
        print(f"{name} source: {frames} frames / {duration} ms / {width}x{height} / infinite loop")

    # Discord's APNGs may differ by a few milliseconds despite visually
    # identical 5-second loop timing. Normalize each source to the nearest
    # 100 ms only when the correction is <=1%; this avoids multi-minute LCMs.
    playback_factors = {}
    normalized_durations = {}
    for name, info in metadata.items():
        actual_ms = info[2]
        normalized_ms = round(actual_ms / 100) * 100
        correction = abs(normalized_ms - actual_ms) / actual_ms
        if correction > 0.01:
            raise RuntimeError(
                f"{name} loop duration {actual_ms} ms is too far from a 100 ms boundary "
                "to normalize safely (maximum adjustment is 1%)."
            )
        normalized_durations[name] = normalized_ms
        playback_factors[name] = normalized_ms / actual_ms
        if normalized_ms != actual_ms:
            print(
                f"{name}: timing normalized {actual_ms} ms -> {normalized_ms} ms "
                f"({playback_factors[name]:.4%} playback multiplier)"
            )

    duration_ms = math.lcm(*normalized_durations.values())
    exact_frames = duration_ms * FPS
    if exact_frames % 1000:
        raise RuntimeError("The synchronized source loops do not align to whole 30 fps frames")
    frame_count = exact_frames // 1000
    if frame_count > 900:
        raise RuntimeError(f"Unexpectedly long synchronized animation: {frame_count} frames")

    print(f"Shared loop: {duration_ms / 1000:g}s ({frame_count} frames at {FPS} fps)")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for layout in LAYOUTS:
        render_layout(
            layout,
            sources["Shadow"],
            sources["wept"],
            sources["rockykln"],
            args.output_dir,
            duration_ms,
            frame_count,
            playback_factors,
        )


if __name__ == "__main__":
    main()
