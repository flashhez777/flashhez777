from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from PIL import Image

from generate_responsive_images import (
    check_animated_webp_variants,
    check_responsive_images,
    generate_animated_webp_variants,
    generate_responsive_images,
)


class ResponsiveImageTests(unittest.TestCase):
    def test_generates_device_sized_avif_and_webp_without_upscaling(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source.webp"
            output = root / "generated"
            Image.new("RGB", (3840, 2160), (12, 34, 72)).save(
                source, "WEBP", quality=90, method=4
            )

            generated = generate_responsive_images(
                source=source,
                output_dir=output,
                widths=(480, 768),
            )
            self.assertEqual(len(generated), 4)

            checked = check_responsive_images(
                output_dir=output,
                widths=(480, 768),
            )
            self.assertEqual(len(checked), 4)

            expected = {
                "flash-fallen-orbiter-poster-480.avif": ("AVIF", (480, 270)),
                "flash-fallen-orbiter-poster-480.webp": ("WEBP", (480, 270)),
                "flash-fallen-orbiter-poster-768.avif": ("AVIF", (768, 432)),
                "flash-fallen-orbiter-poster-768.webp": ("WEBP", (768, 432)),
            }
            for name, (image_format, dimensions) in expected.items():
                with self.subTest(name=name), Image.open(output / name) as image:
                    self.assertEqual(image.format, image_format)
                    self.assertEqual(image.size, dimensions)

            self.assertTrue(source.is_file(), "The original source must remain untouched.")

    def test_responsive_animated_webp_preserves_frames_durations_and_loop(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "source-animated.webp"
            output = root / "generated"
            frames = [
                Image.new("RGBA", (1920, 1080), (210, 230, 255, 255)),
                Image.new("RGBA", (1920, 1080), (20, 90, 160, 255)),
                Image.new("RGBA", (1920, 1080), (110, 75, 200, 255)),
            ]
            try:
                frames[0].save(
                    source,
                    "WEBP",
                    save_all=True,
                    append_images=frames[1:],
                    duration=[80, 120, 100],
                    loop=0,
                    quality=90,
                    method=4,
                )
            finally:
                for frame in frames:
                    frame.close()

            generated = generate_animated_webp_variants(
                source=source,
                output_dir=output,
                widths=(480, 768, 1200),
            )
            self.assertEqual(len(generated), 3)
            checked = check_animated_webp_variants(
                source=source,
                output_dir=output,
                widths=(480, 768, 1200),
            )
            self.assertEqual(len(checked), 3)

            for width in (480, 768, 1200):
                path = output / f"flash-badgemaxxer-credits-animated-{width}.webp"
                with Image.open(path) as image:
                    self.assertTrue(image.is_animated)
                    self.assertEqual(image.n_frames, 3)
                    self.assertEqual(image.size, (width, round(1080 * width / 1920)))

    def test_animated_webp_variants_preserve_frame_count_and_timing(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "animated.webp"
            output = root / "generated"
            frames = [
                Image.new("RGBA", (1920, 1080), (210, 230, 255, 255)),
                Image.new("RGBA", (1920, 1080), (20, 90, 160, 255)),
                Image.new("RGBA", (1920, 1080), (110, 75, 200, 255)),
            ]
            try:
                frames[0].save(
                    source,
                    "WEBP",
                    save_all=True,
                    append_images=frames[1:],
                    duration=[80, 120, 100],
                    loop=0,
                    quality=90,
                    method=4,
                )
            finally:
                for frame in frames:
                    frame.close()

            generated = generate_animated_webp_variants(
                source=source,
                output_dir=output,
                widths=(480, 768, 1200),
            )
            self.assertEqual(len(generated), 3)
            for width in (480, 768, 1200):
                with Image.open(output / f"flash-badgemaxxer-credits-animated-{width}.webp") as image:
                    self.assertTrue(image.is_animated)
                    self.assertEqual(image.n_frames, 3)
                    self.assertEqual(image.size, (width, round(1080 * width / 1920)))
                    durations = []
                    for index in range(image.n_frames):
                        image.seek(index)
                        image.load()
                        durations.append(int(image.info.get("duration", 100)))
                    self.assertEqual(durations, [80, 120, 100])

    def test_rejects_non_4k_source_instead_of_silently_upscaling(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / "small.webp"
            Image.new("RGB", (1280, 720), (20, 40, 80)).save(source, "WEBP")
            with self.assertRaisesRegex(ValueError, "3840x2160"):
                generate_responsive_images(
                    source=source,
                    output_dir=root / "generated",
                    widths=(480,),
                )


if __name__ == "__main__":
    unittest.main()
