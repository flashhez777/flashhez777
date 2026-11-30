import datetime as dt
import unittest

import fetch_profile_calendar
from fetch_profile_calendar import extract_svg_period, parse_graphql_calendar


def sample_payload(counts=(0, 100000)):
    start = dt.date(2025, 11, 30)
    days = []
    for index, count in enumerate(counts):
        day = start + dt.timedelta(days=index)
        level = "NONE" if count == 0 else "FOURTH_QUARTILE"
        days.append(
            {
                "date": day.isoformat() + "T00:00:00.000Z",
                "contributionCount": count,
                "contributionLevel": level,
            }
        )
    return {
        "data": {
            "user": {
                "contributionsCollection": {
                    "contributionCalendar": {
                        "totalContributions": sum(counts),
                        "weeks": [{"contributionDays": days}],
                    }
                }
            }
        }
    }


class FetchProfileCalendarTests(unittest.TestCase):
    def test_graphql_client_rejects_redirects_for_bearer_authenticated_requests(self):
        from urllib.request import Request

        request = Request(
            "https://api.github.com/graphql",
            headers={"Authorization": "Bearer test-only"},
            method="POST",
        )
        self.assertIsNone(
            fetch_profile_calendar._RejectRedirects().redirect_request(
                request,
                None,
                302,
                "Found",
                {},
                "https://attacker.example/collect",
            )
        )

    def test_graphql_fetch_validates_owner_and_token_before_network_access(self):
        start = dt.date(2025, 11, 30)
        end = dt.date(2025, 12, 1)
        for token, username in (
            ("", "flashhez777"),
            ("bad\ntoken", "flashhez777"),
            ("valid-token", "../other"),
            ("valid-token", "name/other"),
        ):
            with self.subTest(token=repr(token), username=username):
                with self.assertRaises(ValueError):
                    fetch_profile_calendar.fetch_calendar(token, username, start, end)

    def test_svg_period_is_used_as_the_exact_graphql_boundary(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as directory:
            svg = Path(directory) / "profile.svg"
            svg.write_text(
                '<svg xmlns="http://www.w3.org/2000/svg">'
                '<text>2025-11-30 / 2026-11-29</text></svg>',
                encoding="utf-8",
            )
            self.assertEqual(
                extract_svg_period(svg),
                (dt.date(2025, 11, 30), dt.date(2026, 11, 29)),
            )

    def test_graphql_parser_rejects_a_period_shift(self):
        with self.assertRaisesRegex(ValueError, "does not match"):
            parse_graphql_calendar(
                sample_payload(),
                "flashhez777",
                dt.date(2025, 11, 29),
                dt.date(2025, 11, 30),
            )

    def test_graphql_calendar_exports_exact_daily_counts(self):
        result = parse_graphql_calendar(sample_payload(), "flashhez777")
        self.assertEqual(result["username"], "flashhez777")
        self.assertEqual(result["dateStart"], "2025-11-30")
        self.assertEqual(result["dateEnd"], "2025-12-01")
        self.assertEqual(result["totalContributions"], 100000)
        self.assertEqual(result["days"][1]["contributionCount"], 100000)
        self.assertEqual(result["days"][1]["contributionLevel"], "FOURTH_QUARTILE")
        self.assertEqual(result["timePrecision"], "date-only")

    def test_daily_counts_must_sum_to_source_total(self):
        payload = sample_payload()
        payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["totalContributions"] = 99999
        with self.assertRaisesRegex(ValueError, "do not sum"):
            parse_graphql_calendar(payload, "flashhez777")

    def test_duplicate_dates_are_rejected(self):
        payload = sample_payload()
        days = payload["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"][0]["contributionDays"]
        days[1]["date"] = days[0]["date"]
        with self.assertRaisesRegex(ValueError, "duplicate date"):
            parse_graphql_calendar(payload, "flashhez777")

    def test_graphql_errors_are_not_silently_ignored(self):
        with self.assertRaisesRegex(RuntimeError, "GraphQL returned errors"):
            parse_graphql_calendar({"errors": [{"message": "forbidden"}]}, "flashhez777")

    def test_missing_user_calendar_fails_clearly(self):
        with self.assertRaisesRegex(ValueError, "missing contribution-calendar"):
            parse_graphql_calendar({"data": {"user": None}}, "flashhez777")


if __name__ == "__main__":
    unittest.main()
