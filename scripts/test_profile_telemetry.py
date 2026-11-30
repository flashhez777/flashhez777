import unittest
import profile_telemetry

class FollowerMetricTests(unittest.TestCase):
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
