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

    def test_linux_kms_mode_mapping_is_vendor_scaler_specific(self):
        self.assertEqual(adaptive_scaling.kms_scaling_mode("aspect_ratio"), "Full aspect")
        self.assertEqual(adaptive_scaling.kms_scaling_mode("stretched"), "Full")
        self.assertEqual(adaptive_scaling.kms_scaling_mode("no_aspect_ratio"), "Full")
        with self.assertRaises(ValueError):
            adaptive_scaling.kms_scaling_mode("gpu")

    def test_xrandr_output_section_selects_only_requested_connector(self):
        output = """Screen 0: minimum 320 x 200, current 2560 x 1440, maximum 16384 x 16384
HDMI-1 connected primary 1920x1080+0+0
        scaling mode: Full aspect
                supported: Full Center Full aspect None
DP-1 connected 640x480+1920+0
        scaling mode: Full
        """
        section = adaptive_scaling.output_property_section("HDMI-1", output)
        self.assertIn("scaling mode: Full aspect", section)
        self.assertNotIn("scaling mode: Full", section)

    def test_xrandr_output_section_rejects_missing_connector(self):
        with self.assertRaises(RuntimeError):
            adaptive_scaling.output_property_section("DP-2", "HDMI-1 connected 1920x1080+0+0")

    def test_linux_kms_apply_saves_previous_property_and_verifies_new_value(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import json

        with TemporaryDirectory() as tmp:
            with patch.object(adaptive_scaling, "state_dir", return_value=Path(tmp)), \
                 patch.object(adaptive_scaling.shutil, "which", return_value="/usr/bin/xrandr"), \
                 patch.object(adaptive_scaling, "read_kms_scaling_property", side_effect=[
                     ("scaling mode", "Full"),
                     ("scaling mode", "Full aspect"),
                 ]), \
                 patch.object(adaptive_scaling, "set_kms_scaling_property") as setter:
                result = adaptive_scaling.apply_linux_kms_scaling("HDMI-1", "amd", "aspect_ratio")
                self.assertEqual(result["applied_value"], "Full aspect")
                self.assertEqual(setter.call_args.args, ("HDMI-1", "scaling mode", "Full aspect"))
                saved = json.loads((Path(tmp) / "last-display-backup.json").read_text())
                self.assertEqual(saved["previous_value"], "Full")
                self.assertEqual(saved["vendor"], "amd")

    def test_linux_kms_apply_rolls_back_when_driver_does_not_apply_requested_mode(self):
        from unittest.mock import patch
        with patch.object(adaptive_scaling.shutil, "which", return_value="/usr/bin/xrandr"), \
             patch.object(adaptive_scaling, "read_kms_scaling_property", side_effect=[
                 ("scaling mode", "Full"),
                 ("scaling mode", "Full"),
             ]), \
             patch.object(adaptive_scaling, "set_kms_scaling_property") as setter:
            with self.assertRaisesRegex(RuntimeError, "verification failed"):
                adaptive_scaling.apply_linux_kms_scaling("DP-1", "intel", "aspect_ratio")
            self.assertEqual(setter.call_args_list[0].args, ("DP-1", "scaling mode", "Full aspect"))
            self.assertEqual(setter.call_args_list[1].args, ("DP-1", "scaling mode", "Full"))

    def test_linux_kms_rejects_wayland_without_trying_xrandr(self):
        from unittest.mock import patch
        with patch.dict(adaptive_scaling.os.environ, {"WAYLAND_DISPLAY":"wayland-0"}), \
             patch.object(adaptive_scaling.shutil, "which") as which:
            with self.assertRaisesRegex(RuntimeError, "Wayland detected"):
                adaptive_scaling.apply_linux_kms_scaling("DP-1", "amd", "stretched")
            which.assert_not_called()

    def test_windows_apply_routes_all_four_modes_through_the_selected_gpu_driver(self):
        from unittest.mock import patch
        for level in ("stretched", "by_gpu", "no_aspect_ratio", "aspect_ratio"):
            with self.subTest(level=level):
                plan = {"scaling_level":level,"effective_mode":"aspect_ratio" if level=="by_gpu" else level,"gpu_vendor":"amd"}
                with patch.object(adaptive_scaling.platform, "system", return_value="Windows"), \
                     patch.object(adaptive_scaling, "apply_vendor_bridge", return_value={"success":True}) as bridge:
                    result = adaptive_scaling.apply_plan(plan, display_index=2)
                    self.assertTrue(result["success"])
                    bridge.assert_called_once_with("amd", plan, display_index=2)

    def test_intel_native_bridge_passes_and_persists_previous_enabled_state(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import json
        import subprocess

        response = {"success":True,"provider":"intel-igcl","display_index":0,
                    "previous_mode":"aspect_ratio","previous_enabled":False,
                    "applied_mode":"stretched","applied_enabled":True}
        with TemporaryDirectory() as tmp:
            completed = subprocess.CompletedProcess(["flash-intel-scaling.exe"], 0, json.dumps(response), "")
            plan = {"effective_mode":"stretched","scaling_level":"stretched","gpu_vendor":"intel"}
            with patch.object(adaptive_scaling.shutil, "which", return_value="C:/tools/flash-intel-scaling.exe"), \
                 patch.object(adaptive_scaling, "run", return_value=completed) as runner, \
                 patch.object(adaptive_scaling, "state_dir", return_value=Path(tmp)):
                adaptive_scaling.apply_vendor_bridge("intel", plan, enabled=True)
                self.assertIn("--enabled", runner.call_args.args[0])
                self.assertIn("true", runner.call_args.args[0])
                saved = json.loads((Path(tmp) / "last-display-backup.json").read_text())
                self.assertFalse(saved["previous_enabled"])

    def test_remote_api_rejects_plain_http_before_sending_bearer_token(self):
        with self.assertRaisesRegex(ValueError, "must use HTTPS"):
            adaptive_scaling.api_plan("http://api.example.test", {}, "sensitive-token")

    def test_api_origin_allows_loopback_http_for_local_development(self):
        self.assertEqual(
            adaptive_scaling._validated_api_origin("http://localhost:8787"),
            ("http", "localhost", 8787),
        )
        self.assertEqual(
            adaptive_scaling._validated_api_origin("https://api.example.test/"),
            ("https", "api.example.test", 443),
        )

    def test_api_origin_rejects_embedded_credentials_and_paths(self):
        for value in (
            "https://user:password@api.example.test",
            "https://api.example.test/private-prefix",
            "https://api.example.test/?token=secret",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    adaptive_scaling._validated_api_origin(value)

    def test_authenticated_api_redirects_must_remain_on_the_same_origin(self):
        from urllib.error import HTTPError
        from urllib.request import Request

        handler = adaptive_scaling._SameOriginRedirectHandler(
            ("https", "api.example.test", 443)
        )
        request = Request(
            "https://api.example.test/api/v1/adaptive-scaling/plan",
            headers={"Authorization": "Bearer test-only"},
        )
        same_origin = handler.redirect_request(
            request, None, 307, "Temporary Redirect", {},
            "https://api.example.test/v2/adaptive-scaling/plan",
        )
        self.assertIsNotNone(same_origin)
        with self.assertRaisesRegex(HTTPError, "cross-origin"):
            handler.redirect_request(
                request, None, 307, "Temporary Redirect", {},
                "https://attacker.example/collect",
            )
        with self.assertRaises(HTTPError):
            handler.redirect_request(
                request, None, 302, "Found", {},
                "http://api.example.test/api/v1/adaptive-scaling/plan",
            )

    def test_intel_reset_restores_the_original_enable_flag_and_removes_backup(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import json

        with TemporaryDirectory() as tmp:
            backup_path = Path(tmp) / "last-display-backup.json"
            backup_path.write_text(json.dumps({
                "provider": "intel-igcl",
                "display_index": 0,
                "previous_mode": "aspect_ratio",
                "applied_mode": "stretched",
                "previous_enabled": False,
                "applied_enabled": True
            }), encoding="utf-8")
            with patch.object(adaptive_scaling, "state_dir", return_value=Path(tmp)), \\
                 patch.object(adaptive_scaling, "apply_vendor_bridge", return_value={
                     "success": True,
                     "applied_mode": "aspect_ratio",
                     "applied_enabled": False
                 }) as bridge:
                result = adaptive_scaling.reset_last()
                self.assertTrue(result["success"])
                self.assertEqual(result["provider"], "intel-igcl")
                bridge.assert_called_once()
                self.assertEqual(bridge.call_args.kwargs["operation"], "restore")
                self.assertEqual(bridge.call_args.kwargs["mode"], "aspect_ratio")
                self.assertIs(bridge.call_args.kwargs["enabled"], False)
                self.assertFalse(backup_path.exists())

    def test_intel_reset_refuses_backup_without_previous_enable_flag(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import json

        with TemporaryDirectory() as tmp:
            backup_path = Path(tmp) / "last-display-backup.json"
            backup_path.write_text(json.dumps({
                "provider": "intel-igcl",
                "display_index": 0,
                "previous_mode": "aspect_ratio"
            }), encoding="utf-8")
            with patch.object(adaptive_scaling, "state_dir", return_value=Path(tmp)):
                with self.assertRaisesRegex(RuntimeError, "previous enable/disable flag"):
                    adaptive_scaling.reset_last()
                self.assertTrue(backup_path.exists())

    def test_native_vendor_bridge_uses_cli_protocol_and_persists_rollback(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        import json
        import subprocess

        response = {"success":True,"provider":"amd-adlx","display_index":1,
                    "previous_mode":"aspect_ratio","applied_mode":"stretched"}
        with TemporaryDirectory() as tmp:
            completed = subprocess.CompletedProcess(["flash-amd-scaling.exe"], 0, json.dumps(response), "")
            plan = {"effective_mode":"stretched","scaling_level":"by_gpu","gpu_vendor":"amd"}
            with patch.object(adaptive_scaling.shutil, "which", return_value="C:/tools/flash-amd-scaling.exe"), \
                 patch.object(adaptive_scaling, "run", return_value=completed) as runner, \
                 patch.object(adaptive_scaling, "state_dir", return_value=Path(tmp)):
                result = adaptive_scaling.apply_vendor_bridge("amd", plan, display_index=1)
                self.assertTrue(result["success"])
                args = runner.call_args.args[0]
                self.assertIn("--operation", args)
                self.assertIn("apply", args)
                self.assertIn("--display-index", args)
                self.assertIn("1", args)
                self.assertIn("--mode", args)
                self.assertIn("stretched", args)
                saved = json.loads((Path(tmp) / "last-display-backup.json").read_text())
                self.assertEqual(saved["provider"], "amd-adlx")
                self.assertEqual(saved["previous_mode"], "aspect_ratio")


if __name__ == "__main__":
    unittest.main()
