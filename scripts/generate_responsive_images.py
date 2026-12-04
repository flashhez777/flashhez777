#!/usr/bin/env python3
"""Generate device-sized AVIF and WebP derivatives for the 4K Orbiter poster.

The original 3840x2160 WebP is retained as the final fallback and is never
overwritten. This script only writes size-specific derivatives beside it.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_SOURCE = ROOT / "assets" / "flash-fallen-orbiter-poster.webp"
DEFAULT_OUTPUT = ROOT / "assets"
SIZES = (480, 768, 1200, 1600, 2400)
BASE_NAME = "flash-fallen-orbiter-poster"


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
            quality=62,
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
    """Verify all generated responsive variants without changing any files."""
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify existing AVIF/WebP variants without regenerating them.",
    )
    args = parser.parse_args()

    try:
        if args.check:
            checked = check_responsive_images(args.output_dir)
            print(f"Verified {len(checked)} responsive AVIF/WebP files.")
        else:
            generated = generate_responsive_images(args.source, args.output_dir)
            checked = check_responsive_images(args.output_dir)
            print(
                f"Generated {len(generated)} responsive images and "
                f"verified {len(checked)} files."
            )
    except Exception as error:
        print(f"Responsive image generation failed: {error}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
