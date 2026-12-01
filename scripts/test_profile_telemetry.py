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

    def test_svg_marks_ambiguous_private_profile_followers_as_hidden(self):
        data = {
            "generated_at": "2026-11-30T12:00:00Z",
            "profile": {
                "followers": None,
                "public_repositories": 3,
                "followers_status": "owner_token_required",
            },
            "owned_public_repository_totals": {
                "stars": 3,
                "forks": 0,
                "pagination_capped": False,
            },
            "public_activity": {
                "event_timeline_capped_at_300": False,
                "events_observed_30d": 0,
                "events_observed_7d": 0,
                "pushes_observed_7d": 0,
                "latest": {
                    "label": "NO RECENT PUBLIC EVENT",
                    "repository": "No public activity yet",
                    "relative": "NO RECENT PUBLIC EVENT",
                },
                "pushes_by_day_7d": [
                    {"day": day, "pushes": 0}
                    for day in ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
                ],
            },
        }
        svg = profile_telemetry.render_svg(data)
        self.assertIn(">HIDDEN</text>", svg)
        self.assertIn("PROFILE_GITHUB_TOKEN REQUIRED", svg)
        self.assertIn("hidden until PROFILE_GITHUB_TOKEN authenticates", svg)
        self.assertNotIn(">—</text>", svg)

    def test_svg_renders_the_verified_owner_follower_count(self):
        data = {
            "generated_at": "2026-11-30T12:00:00Z",
            "profile": {
                "followers": 1234,
                "public_repositories": 3,
                "followers_status": "verified_owner_token",
            },
            "owned_public_repository_totals": {
                "stars": 3,
                "forks": 0,
                "pagination_capped": False,
            },
            "public_activity": {
                "event_timeline_capped_at_300": False,
                "events_observed_30d": 0,
                "events_observed_7d": 0,
                "pushes_observed_7d": 0,
                "latest": {
                    "label": "NO RECENT PUBLIC EVENT",
                    "repository": "No public activity yet",
                    "relative": "NO RECENT PUBLIC EVENT",
                },
                "pushes_by_day_7d": [
                    {"day": day, "pushes": 0}
                    for day in ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
                ],
            },
        }
        svg = profile_telemetry.render_svg(data)
        self.assertIn(">1,234</text>", svg)
        self.assertIn("VERIFIED OWNER PROFILE", svg)


    def test_public_follower_count_is_rendered_without_owner_token(self):
        data = {
            "generated_at": "2026-12-01T12:00:00Z",
            "profile": {
                "followers": 1,
                "following": 3,
                "public_repositories": 2,
                "followers_status": "public_api",
            },
            "owned_public_repository_totals": {
                "stars": 3,
                "forks": 0,
                "pagination_capped": False,
            },
            "public_activity": {
                "event_timeline_capped_at_300": False,
                "events_observed_30d": 1,
                "events_observed_7d": 1,
                "pushes_observed_7d": 0,
                "latest": {
                    "label": "STARRED A REPOSITORY",
                    "repository": "flashhez777/flashhez777",
                    "relative": "1h AGO",
                },
                "pushes_by_day_7d": [
                    {"day": day, "pushes": 0}
                    for day in ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
                ],
            },
        }
        svg = profile_telemetry.render_svg(data)
        self.assertIn(">1</text>", svg)
        self.assertIn("PUBLIC PROFILE", svg)
        self.assertNotIn(">HIDDEN</text>", svg)

    def test_generated_telemetry_svg_disables_css_and_smil_motion_for_reduced_motion(self):
        data = {
            "generated_at": "2026-12-01T12:00:00Z",
            "profile": {
                "followers": 1,
                "following": 3,
                "public_repositories": 2,
                "followers_status": "public_api",
            },
            "owned_public_repository_totals": {
                "stars": 3,
                "forks": 0,
                "pagination_capped": False,
            },
            "public_activity": {
                "event_timeline_capped_at_300": False,
                "events_observed_30d": 0,
                "events_observed_7d": 0,
                "pushes_observed_7d": 0,
                "latest": {
                    "label": "NO RECENT PUBLIC EVENT",
                    "repository": "No public activity yet",
                    "relative": "NO RECENT PUBLIC EVENT",
                },
                "pushes_by_day_7d": [
                    {"day": day, "pushes": 0}
                    for day in ("MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN")
                ],
            },
        }
        svg = profile_telemetry.render_svg(data)
        self.assertIn("prefers-reduced-motion: reduce", svg)
        self.assertIn("animate, animateTransform", svg)
        self.assertIn("display: none !important", svg)

if __name__ == "__main__":
    unittest.main()
