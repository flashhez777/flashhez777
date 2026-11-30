import datetime as dt
import unittest

from fetch_profile_calendar import parse_graphql_calendar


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
