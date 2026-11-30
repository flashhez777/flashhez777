import unittest
import profile_telemetry

class FollowerMetricTests(unittest.TestCase):
    def test_github_username_validation_rejects_path_and_header_injection(self):
        for value in ("", "user/name", "../other", "name?query", "x" * 40, "name\nX-Injected: yes"):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    profile_telemetry.validate_username(value)
        self.assertEqual(profile_telemetry.validate_username("flashhez777"), "flashhez777")

    def test_github_api_token_validation_rejects_control_characters_and_oversize_values(self):
        self.assertEqual(profile_telemetry.validate_api_token("token-value"), "token-value")
        for value in ("bad\ntoken", "bad\rtoken", "\x7f", "x" * 8193):
            with self.subTest(value=repr(value)):
                with self.assertRaises(ValueError):
                    profile_telemetry.validate_api_token(value)

    def test_github_api_client_does_not_follow_redirects(self):
        from urllib.request import Request
        handler = profile_telemetry._RejectRedirects()
        request = Request("https://api.github.com/user", headers={"Authorization": "Bearer test"})
        self.assertIsNone(handler.redirect_request(
            request, None, 302, "Found", {}, "https://attacker.example/collect"
        ))

    def test_github_api_path_rejects_non_absolute_and_cross_origin_forms(self):
        for path in ("", "users/flashhez777", "//attacker.example/path", "/user\\other"):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    profile_telemetry.api_get(path)

    def test_owner_authenticated_private_profile_values_are_verified(self):
        result = profile_telemetry.resolve_follower_metrics(
            {"followers": 0, "following": 0},
            {"login": "flashhez777", "followers": 17, "following": 5},
            "flashhez777",
        )
        self.assertEqual(result, {"followers": 17, "following": 5, "status": "verified_owner_token"})

    def test_non_owner_token_does_not_publish_ambiguous_zeroes(self):
        result = profile_telemetry.resolve_follower_metrics(
            {"followers": 0, "following": 0},
            {"login": "github-actions[bot]", "followers": 0, "following": 0},
            "flashhez777",
        )
        self.assertIsNone(result["followers"])
        self.assertIsNone(result["following"])
        self.assertEqual(result["status"], "owner_token_required")

    def test_public_nonzero_values_remain_available_without_owner_token(self):
        result = profile_telemetry.resolve_follower_metrics(
            {"followers": 12, "following": 7}, None, "flashhez777"
        )
        self.assertEqual(result["followers"], 12)
        self.assertEqual(result["following"], 7)
        self.assertEqual(result["status"], "public_api")

    def test_zero_is_valid_when_owner_authenticated(self):
        result = profile_telemetry.resolve_follower_metrics(
            {"followers": 9, "following": 1},
            {"login": "flashhez777", "followers": 0, "following": 0},
            "flashhez777",
        )
        self.assertEqual(result["followers"], 0)
        self.assertEqual(result["status"], "verified_owner_token")

if __name__ == "__main__":
    unittest.main()
