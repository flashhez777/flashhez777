import tempfile
import unittest
from pathlib import Path

import patch_profile_3d_generator as patcher


class Profile3DGeneratorPatchTests(unittest.TestCase):
    def make_bundle(self, text):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        bundle = Path(directory.name) / "index.js"
        bundle.write_text(text, encoding="utf-8")
        return bundle

    def test_patch_expands_languages_and_uses_dynamic_legend_rows(self):
        bundle = self.make_bundle(
            "const languages = userInfo.contributesLanguage.slice(0, 5);\n"
            "const row = 8;\n"
        )
        self.assertTrue(patcher.patch_bundle(bundle))
        result = bundle.read_text(encoding="utf-8")
        self.assertIn("userInfo.contributesLanguage.slice(0, 16)", result)
        self.assertIn("const row = Math.max(8, languages.length);", result)
        self.assertNotIn("slice(0, 5)", result)
        self.assertNotIn("const row = 8;", result)

    def test_patch_is_idempotent(self):
        bundle = self.make_bundle(
            patcher.NEW_LANGUAGE_LIMIT + "\n" + patcher.NEW_ROW_COUNT + "\n"
        )
        self.assertFalse(patcher.patch_bundle(bundle))
        self.assertEqual(
            bundle.read_text(encoding="utf-8"),
            patcher.NEW_LANGUAGE_LIMIT + "\n" + patcher.NEW_ROW_COUNT + "\n",
        )

    def test_unknown_upstream_bundle_fails_closed(self):
        bundle = self.make_bundle("const languages = userInfo.languages;\nconst row = 12;\n")
        with self.assertRaisesRegex(RuntimeError, "top-five language limit"):
            patcher.patch_bundle(bundle)

    def test_missing_bundle_is_an_explicit_error(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "missing.js"
            with self.assertRaises(FileNotFoundError):
                patcher.patch_bundle(missing)


if __name__ == "__main__":
    unittest.main()
