"""
Unit tests: Scheduler / Background jobs   (Owner: Mahinur Rahman)

Follows the GeeksforGeeks unit-testing process:
  Step 1  Identify the unit : api.scheduler.parse_schedule_dt_bd(date, time)
                              services.post_tasks._did_post_any(result)
  Step 2  Define test cases : see the table below
  Step 3  Write the tests   : unittest + assertEqual / assertRaises (AAA pattern)
  Step 4  Run               : python -m unittest discover -s tests -t . -v

| # | Test case                       | Input                      | Expected output                         |
|---|---------------------------------|----------------------------|-----------------------------------------|
| 1 | 24-hour time, Dhaka -> UTC      | "2026-12-10", "10:00"      | UTC 04:00 (Dhaka is UTC+6)              |
| 2 | 12-hour AM/PM time              | "2026-12-10", "05:50 PM"   | UTC 11:50                               |
| 3 | Invalid time (invalid data)     | "2026-12-10", "not-a-time" | HTTPException 400                       |
| 4 | Worker decides if post succeeded| posted_to / success flags  | True when any platform succeeded        |
"""
import unittest
from datetime import datetime, timezone

from tests import _setup  # noqa: F401
from fastapi import HTTPException

from api.scheduler import parse_schedule_dt_bd
from services.post_tasks import _did_post_any


class TestScheduleTimeParsing(unittest.TestCase):
    def test_24_hour_time_is_converted_from_bd_to_utc(self):
        bd_naive, utc_dt, label = parse_schedule_dt_bd("2026-12-10", "10:00")

        self.assertEqual(bd_naive, datetime(2026, 12, 10, 10, 0))
        self.assertEqual(utc_dt, datetime(2026, 12, 10, 4, 0, tzinfo=timezone.utc))
        self.assertEqual(label, "10/12/2026 @ 10:00 AM")

    def test_12_hour_am_pm_time_is_accepted(self):
        _, utc_dt, _ = parse_schedule_dt_bd("2026-12-10", "05:50 PM")

        self.assertEqual(utc_dt, datetime(2026, 12, 10, 11, 50, tzinfo=timezone.utc))

    def test_invalid_time_is_rejected_with_400(self):
        with self.assertRaises(HTTPException) as ctx:
            parse_schedule_dt_bd("2026-12-10", "not-a-time")

        self.assertEqual(ctx.exception.status_code, 400)


class TestPublishResult(unittest.TestCase):
    def test_did_post_any_detects_success_in_both_result_shapes(self):
        self.assertTrue(_did_post_any({"posted_to": ["facebook"]}))
        self.assertTrue(_did_post_any({"linkedin": {"success": True}}))
        self.assertFalse(_did_post_any({"linkedin": {"success": False}}))


if __name__ == "__main__":
    unittest.main()
