"""
Unit tests: Dashboard / Analytics module   (Owner: Halima Afroz Barna)

Follows the GeeksforGeeks unit-testing process:
  Step 1  Identify the unit : api.analytics.calc_change(current, previous)
                              api.analytics.get_current_user(authorization)
  Step 2  Define test cases : see the table below
  Step 3  Write the tests   : unittest + assertEqual / assertRaises (AAA pattern)
  Step 4  Run               : python -m unittest discover -s tests -t . -v

| # | Test case                         | Input                 | Expected output            |
|---|-----------------------------------|-----------------------|----------------------------|
| 1 | No activity in both weeks         | current=0, previous=0 | 0.0                        |
| 2 | New activity (boundary: prev = 0) | current=5, previous=0 | 100.0                      |
| 3 | Decline                           | current=5, previous=10| -50.0                      |
| 4 | Invalid auth header (not Bearer)  | "Basic abc123"        | HTTPException 401          |
"""
import unittest

from tests import _setup  # noqa: F401  (fake Firebase, backend on sys.path)
from fastapi import HTTPException

from api.analytics import calc_change, get_current_user


class TestGrowthCalculation(unittest.TestCase):
    def test_no_activity_in_both_weeks_returns_zero(self):
        # Arrange
        current, previous = 0, 0
        # Act
        result = calc_change(current, previous)
        # Assert
        self.assertEqual(result, 0.0)

    def test_previous_zero_with_new_activity_returns_100(self):
        self.assertEqual(calc_change(5, 0), 100.0)

    def test_decline_returns_negative_percentage(self):
        self.assertEqual(calc_change(5, 10), -50.0)


class TestAuthHeader(unittest.TestCase):
    def test_non_bearer_scheme_is_rejected_with_401(self):
        with self.assertRaises(HTTPException) as ctx:
            get_current_user("Basic abc123")
        self.assertEqual(ctx.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
