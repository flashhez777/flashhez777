import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import adaptive_scaling


class AdaptiveScalingAgentTests(unittest.TestCase):
    def make_request(self, level):
        return {
            "platform": "linux",
            "gpu_vendor": "intel",
            "scaling_level": level,
            "source_width": 1280,
            "source_height": 1024,
            "target_width": 1920,
            "target_height": 1080,
        }

    def test_aspect_ratio_is_uniform_and_centered(self):
        plan = adaptive_scaling.calculate_plan(self.make_request("aspect_ratio"))
        self.assertAlmostEqual(plan["transform"]["scale_x"], 1.0546875)
        self.assertEqual(plan["transform"]["scale_x"], plan["transform"]["scale_y"])
        self.assertEqual(plan["transform"]["offset_x"], 285.0)
        self.assertEqual(plan["transform"]["offset_y"], 0.0)

    def test_stretched_and_no_aspect_ratio_fill_target(self):
        for level in ("stretched", "no_aspect_ratio"):
            with self.subTest(level=level):
                plan = adaptive_scaling.calculate_plan(self.make_request(level))
                self.assertAlmostEqual(plan["transform"]["scale_x"], 1.5)
                self.assertAlmostEqual(plan["transform"]["scale_y"], 1.0546875)
                self.assertFalse(plan["transform"]["preserve_aspect_ratio"])

    def test_by_gpu_defaults_to_aspect_ratio_driver_mode(self):
        plan = adaptive_scaling.calculate_plan(self.make_request("by_gpu"))
        self.assertEqual(plan["effective_mode"], "aspect_ratio")
        self.assertTrue(plan["transform"]["preserve_aspect_ratio"])

    def test_rejects_dimensions_outside_safe_bounds(self):
        request = self.make_request("stretched")
        request["target_width"] = 20000
        with self.assertRaises(ValueError):
            adaptive_scaling.calculate_plan(request)

    def test_platform_and_vendor_selection_are_explicit(self):
        request = self.make_request("aspect_ratio")
        request["platform"] = "macos"
        request["gpu_vendor"] = "apple"
        plan = adaptive_scaling.calculate_plan(request)
        self.assertEqual(plan["platform"], "macos")
        self.assertEqual(plan["gpu_vendor"], "apple")


if __name__ == "__main__":
    unittest.main()
