from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from activate_orbiter_hero import (
    NEW_README_IMAGE,
    NEW_VIDEO,
    OLD_INDEX_IMAGE,
    OLD_README_IMAGE,
    activate,
)


class OrbiterActivationTests(unittest.TestCase):
    def make_root(self, root: Path) -> None:
        (root / "assets").mkdir(parents=True)
        (root / "assets/flash-fallen-orbiter-4k.mp4").write_bytes(b"x" * 100_100)
        (root / "assets/flash-fallen-orbiter-poster.webp").write_bytes(b"x" * 100_100)
        (root / "index.html").write_text(
            '<meta property="og:image" content="./assets/flash-fallen-orbiter-reference.webp">\n'
            '<div class="hero-visual">' + OLD_INDEX_IMAGE + '</div>\n'
            '  <script src="./assets/origin-system-motion.js" defer></script>\n',
            encoding="utf-8",
        )
        (root / "README.md").write_text(OLD_README_IMAGE + "\n", encoding="utf-8")

    def test_assets_activate_only_after_native_4k_files_exist(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.make_root(root)
            activate(root)
            index = (root / "index.html").read_text(encoding="utf-8")
            readme = (root / "README.md").read_text(encoding="utf-8")
            self.assertIn(NEW_VIDEO, index)
            self.assertIn("href=\"https://github.com/flashhez777/flashhez777/actions/workflows/orbiter-render.yml\"", index)
            self.assertIn("actions/workflows/orbiter-render.yml", readme)
            self.assertIn("./assets/origin-orbiter-video.js", index)
            self.assertIn('content="./assets/flash-fallen-orbiter-poster.webp"', index)
            self.assertIn(NEW_README_IMAGE, readme)
            self.assertNotIn(OLD_INDEX_IMAGE, index)
            self.assertNotIn(OLD_README_IMAGE, readme)

    def test_activation_fails_closed_when_rendered_assets_are_missing(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "assets").mkdir()
            (root / "index.html").write_text(OLD_INDEX_IMAGE, encoding="utf-8")
            (root / "README.md").write_text(OLD_README_IMAGE, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "video is missing"):
                activate(root)
            self.assertEqual((root / "index.html").read_text(encoding="utf-8"), OLD_INDEX_IMAGE)


if __name__ == "__main__":
    unittest.main()
