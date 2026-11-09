"""
Unit tests: Create Post / Publishing module   (Owner: Fatem Seikh)

Follows the GeeksforGeeks unit-testing process:
  Step 1  Identify the unit : services.unified_post_service.normalize_platforms
                              services.unified_post_service.publish_to_platforms
                              services.linkedin.LinkedInService.post_text
  Step 2  Define test cases : see the table below
  Step 3  Write the tests   : unittest + mock (external LinkedIn API is mocked)
  Step 4  Run               : python -m unittest discover -s tests -t . -v

| # | Test case                          | Input                                | Expected output                     |
|---|------------------------------------|--------------------------------------|-------------------------------------|
| 1 | Alias names with spaces/upper case | [" FB ", "Li"]                       | ["facebook", "linkedin"]            |
| 2 | Facebook not connected             | platforms=["facebook"], no tokens    | success False, "not connected" msg  |
| 3 | LinkedIn API success (mocked)      | HTTP 201 + id                        | success True, post_urn returned     |
| 4 | LinkedIn API error (mocked)        | HTTP 401                             | success False, status 401           |
"""
import unittest
from unittest.mock import patch, MagicMock

from tests import _setup  # noqa: F401
from services.linkedin import LinkedInService
from services.unified_post_service import normalize_platforms, publish_to_platforms


class TestPlatformNormalization(unittest.TestCase):
    def test_aliases_are_mapped_ignoring_case_and_spaces(self):
        self.assertEqual(normalize_platforms([" FB ", "Li"]), ["facebook", "linkedin"])


class TestPublishing(unittest.TestCase):
    def test_facebook_without_connection_returns_clear_error(self):
        result = publish_to_platforms(["facebook"], "hello", user_tokens={})

        self.assertFalse(result["success"])
        self.assertIn("not connected", result["results"]["facebook"]["error"].lower())


class TestLinkedInService(unittest.TestCase):
    def test_post_text_success_returns_post_urn(self):
        fake_response = MagicMock(status_code=201)
        fake_response.json.return_value = {"id": "urn:li:share:123"}

        with patch("services.linkedin.requests.post", return_value=fake_response) as mock_post:
            result = LinkedInService().post_text("urn:li:person:abc", "Hi", "token")

        self.assertEqual(result, {"success": True, "post_urn": "urn:li:share:123"})
        self.assertEqual(mock_post.call_args.kwargs["json"]["author"], "urn:li:person:abc")

    def test_post_text_api_error_is_reported_as_failure(self):
        fake_response = MagicMock(status_code=401, text="Unauthorized")

        with patch("services.linkedin.requests.post", return_value=fake_response):
            result = LinkedInService().post_text("urn:li:person:abc", "Hi", "bad-token")

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], 401)


if __name__ == "__main__":
    unittest.main()
