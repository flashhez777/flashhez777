#!/usr/bin/env python3
"""Generate device-sized AVIF/WebP artwork while preserving original assets.

The native 4K Orbiter poster is retained as the final fallback. The animated
Badgemaxxer WebP keeps its original frame count, frame durations and loop.

The responsive-images GitHub Actions workflow runs this generator on source
asset changes and commits the resulting derivatives to the main branch.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "assets" / "flash-fallen-orbiter-poster.webp"
DEFAULT_ANIMATED_SOURCE = ROOT / "assets" / "flash-badgemaxxer-credits-animated.webp"
DEFAULT_OUTPUT = ROOT / "assets"
SIZES = (480, 768, 1200, 1600, 2400, 3840)
ANIMATED_SIZES = (480, 768, 1200)
BASE_NAME = "flash-fallen-orbiter-poster"
ANIMATED_BASE_NAME = "flash-badgemaxxer-credits-animated"


def _open_source(source: Path) -> tuple[Image.Image, bytes | None]:
    if not source.is_file():
        raise FileNotFoundError(f"Responsive image source is missing: {source}")

    with Image.open(source) as opened:
        image = ImageOps.exif_transpose(opened).convert("RGB")
        profile = opened.info.get("icc_profile")

    if image.size != (3840, 2160):
        raise ValueError(
            f"Expected a native 3840x2160 poster, received {image.size}."
        )
    return image, profile


def _save_and_verify(
    image: Image.Image,
    destination: Path,
    image_format: str,
    icc_profile: bytes | None,
) -> None:
    options: dict[str, object] = {}
    if icc_profile:
        options["icc_profile"] = icc_profile

    if image_format == "AVIF":
        options.update(
            quality=70,
            speed=6,
            subsampling="4:2:0",
            max_threads=4,
        )
    elif image_format == "WEBP":
        options.update(
            quality=84,
            method=6,
            exact=True,
        )
    else:
        raise ValueError(f"Unsupported responsive image format: {image_format}")

    destination.parent.mkdir(parents=True, exist_ok=True)
    image.save(destination, format=image_format, **options)

    with Image.open(destination) as check:
        if check.format != image_format:
            raise RuntimeError(
                f"{destination.name} encoded as {check.format}, expected {image_format}."
            )
        if check.size != image.size:
            raise RuntimeError(
                f"{destination.name} has dimensions {check.size}, expected {image.size}."
            )
        check.verify()

    if destination.stat().st_size <= 0:
        raise RuntimeError(f"Generated image is empty: {destination}")


def generate_responsive_images(
    source: Path = DEFAULT_SOURCE,
    output_dir: Path = DEFAULT_OUTPUT,
    widths: tuple[int, ...] = SIZES,
) -> list[Path]:
    """Generate AVIF and WebP files at every requested width without upscaling."""
    if not widths:
        raise ValueError("At least one responsive image width is required.")
    if any(width <= 0 for width in widths):
        raise ValueError("Responsive image widths must be positive integers.")
    if len(set(widths)) != len(widths):
        raise ValueError("Responsive image widths must not contain duplicates.")

    source_image, icc_profile = _open_source(source)
    generated: list[Path] = []

    for width in sorted(widths):
        if width > source_image.width:
            continue

        height = round(source_image.height * width / source_image.width)
        resized = source_image.resize(
            (width, height),
            resample=Image.Resampling.LANCZOS,
        )

        for extension, image_format in (("avif", "AVIF"), ("webp", "WEBP")):
            destination = output_dir / f"{BASE_NAME}-{width}.{extension}"
            _save_and_verify(resized, destination, image_format, icc_profile)
            generated.append(destination)
            print(
                f"{destination.name}: {width}x{height}, "
                f"{destination.stat().st_size:,} bytes"
            )

        resized.close()

    source_image.close()
    return generated


def check_responsive_images(
    output_dir: Path = DEFAULT_OUTPUT,
    widths: tuple[int, ...] = SIZES,
) -> list[Path]:
    """Verify all generated responsive poster variants without changing files."""
    checked: list[Path] = []
    for width in sorted(widths):
        height = round(2160 * width / 3840)
        for extension, image_format in (("avif", "AVIF"), ("webp", "WEBP")):
            path = output_dir / f"{BASE_NAME}-{width}.{extension}"
            if not path.is_file():
                raise FileNotFoundError(f"Missing responsive image variant: {path}")
            with Image.open(path) as image:
                if image.format != image_format or image.size != (width, height):
                    raise RuntimeError(
                        f"{path.name} is {image.format} {image.size}; "
                        f"expected {image_format} {(width, height)}."
                    )
                image.verify()
            checked.append(path)

    return checked


def generate_animated_webp_variants(
    source: Path = DEFAULT_ANIMATED_SOURCE,
    output_dir: Path = DEFAULT_OUTPUT,
    widths: tuple[int, ...] = ANIMATED_SIZES,
) -> list[Path]:
    """Resize an animated WebP without dropping frames, durations or looping."""
    if not source.is_file():
        raise FileNotFoundError(f"Animated WebP source is missing: {source}")
    if not widths or any(width <= 0 for width in widths):
        raise ValueError("Animated WebP widths must be positive integers.")

    generated: list[Path] = []
    with Image.open(source) as original:
        if original.format != "WEBP" or getattr(original, "n_frames", 1) < 2:
            raise ValueError("The Badgemaxxer source must be an animated WebP.")

        source_width, source_height = original.size
        if source_width < max(widths):
            raise ValueError(
                f"Animated source must be at least {max(widths)}px wide; received {source_width}px."
            )
        frame_count = original.n_frames
        loop = original.info.get("loop", 0)
        icc_profile = original.info.get("icc_profile")

        for width in sorted(widths):
            if width > source_width:
                continue
            height = round(source_height * width / source_width)
            frames: list[Image.Image] = []
            durations: list[int] = []

            for frame_index in range(frame_count):
                original.seek(frame_index)
                original.load()
                durations.append(int(original.info.get("duration", 100)))
                rgba = original.convert("RGBA")
                frames.append(
                    rgba.resize(
                        (width, height),
                        resample=Image.Resampling.LANCZOS,
                    )
                )
                rgba.close()

            if len(frames) != frame_count:
                raise RuntimeError(
                    f"Animation frame count changed while reading source: {len(frames)} != {frame_count}."
                )

            destination = output_dir / f"{ANIMATED_BASE_NAME}-{width}.webp"
            destination.parent.mkdir(parents=True, exist_ok=True)
            options: dict[str, object] = {
                "format": "WEBP",
                "save_all": True,
                "append_images": frames[1:],
                "duration": durations,
                "loop": loop,
                "quality": 80,
                "method": 5,
                "exact": True,
            }
            if icc_profile:
                options["icc_profile"] = icc_profile

            try:
                frames[0].save(destination, **options)
            finally:
                for frame in frames:
                    frame.close()

            with Image.open(destination) as check:
                if check.format != "WEBP" or check.size != (width, height):
                    raise RuntimeError(
                        f"Invalid responsive animation: {destination.name} {check.format} {check.size}."
                    )
                if check.n_frames != frame_count:
                    raise RuntimeError(
                        f"{destination.name} lost animation frames: {check.n_frames} != {frame_count}."
                    )
                check.verify()

            if destination.stat().st_size <= 0:
                raise RuntimeError(f"Generated animation is empty: {destination}")

            generated.append(destination)
            print(
                f"{destination.name}: {width}x{height}, {frame_count} frames, "
                f"{destination.stat().st_size:,} bytes"
            )

    return generated


def check_animated_webp_variants(
    source: Path = DEFAULT_ANIMATED_SOURCE,
    output_dir: Path = DEFAULT_OUTPUT,
    widths: tuple[int, ...] = ANIMATED_SIZES,
) -> list[Path]:
    """Verify the responsive animations retain the source frame count and timing."""
    with Image.open(source) as original:
        source_width, source_height = original.size
        if source_width < max(widths):
            raise ValueError(
                f"Animated source must be at least {max(widths)}px wide; received {source_width}px."
            )
        frame_count = original.n_frames
        loop = original.info.get("loop", 0)
        durations = []
        for frame_index in range(frame_count):
            original.seek(frame_index)
            original.load()
            durations.append(int(original.info.get("duration", 100)))

    checked: list[Path] = []
    for width in sorted(widths):
        if width > source_width:
            continue
        height = round(source_height * width / source_width)
        path = output_dir / f"{ANIMATED_BASE_NAME}-{width}.webp"
        if not path.is_file():
            raise FileNotFoundError(f"Missing responsive animated WebP variant: {path}")

        with Image.open(path) as image:
            if image.format != "WEBP" or image.size != (width, height):
                raise RuntimeError(
                    f"{path.name} is {image.format} {image.size}; expected WEBP {(width, height)}."
                )
            if image.n_frames != frame_count or image.info.get("loop", 0) != loop:
                raise RuntimeError(f"{path.name} does not preserve the source animation metadata.")
            actual_durations = []
            for frame_index in range(image.n_frames):
                image.seek(frame_index)
                image.load()
                actual_durations.append(int(image.info.get("duration", 100)))
            if actual_durations != durations:
                raise RuntimeError(f"{path.name} changed the animation frame durations.")

        with Image.open(path) as verify_image:
            verify_image.verify()

        checked.append(path)

    return checked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--animated-source", type=Path, default=DEFAULT_ANIMATED_SOURCE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify existing poster and animated WebP variants without regenerating.",
    )
    args = parser.parse_args()

    try:
        if args.check:
            poster_files = check_responsive_images(args.output_dir)
            animation_files = check_animated_webp_variants(
                args.animated_source, args.output_dir
            )
            print(
                f"Verified {len(poster_files)} responsive poster images and "
                f"{len(animation_files)} responsive animated WebP files."
            )
        else:
            poster_files = generate_responsive_images(args.source, args.output_dir)
            animation_files = generate_animated_webp_variants(
                args.animated_source, args.output_dir
            )
            checked_posters = check_responsive_images(args.output_dir)
            checked_animation = check_animated_webp_variants(
                args.animated_source, args.output_dir
            )
            print(
                f"Generated {len(poster_files)} responsive poster images and "
                f"{len(animation_files)} animations; verified "
                f"{len(checked_posters) + len(checked_animation)} files."
            )
    except Exception as error:
        print(f"Responsive image generation failed: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
