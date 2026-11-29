"""
Unit tests: Auth / Core module   (Owner: MD. Mahedi Hasan)

Follows the GeeksforGeeks unit-testing process:
  Step 1  Identify the unit : core.token_utils.create_access_token / decode_access_token
                              core.config.settings (JWT defaults)
  Step 2  Define test cases : see the table below
  Step 3  Write the tests   : unittest + assertEqual / assertRaises (AAA pattern)
  Step 4  Run               : python -m unittest discover -s tests -t . -v

| # | Test case                  | Input                              | Expected output                  |
|---|----------------------------|------------------------------------|----------------------------------|
| 1 | Create then decode token   | {"uid": "abc123"}                  | payload uid == "abc123", has exp |
| 2 | Expired token (edge case)  | exp = 1 minute ago                 | HTTPException 401 "Token expired"|
| 3 | Tampered token             | signed with a different secret     | HTTPException 401                |
| 4 | JWT configuration defaults | core.config.settings               | HS256 and 24-hour expiry         |
"""
import unittest
from datetime import datetime, timedelta

from tests import _setup  # noqa: F401
from fastapi import HTTPException
from jose import jwt

from core.token_utils import ALGORITHM, SECRET_KEY, create_access_token, decode_access_token
from core.config import settings


class TestJwtTokens(unittest.TestCase):
    def test_token_roundtrip_keeps_uid(self):
        token = create_access_token({"uid": "abc123"})

        payload = decode_access_token(token)

        self.assertEqual(payload["uid"], "abc123")
        self.assertIn("exp", payload)

    def test_expired_token_is_rejected_with_401(self):
        expired = jwt.encode(
            {"uid": "abc123", "exp": datetime.utcnow() - timedelta(minutes=1)},
            SECRET_KEY,
            algorithm=ALGORITHM,
        )

        with self.assertRaises(HTTPException) as ctx:
            decode_access_token(expired)

        self.assertEqual(ctx.exception.status_code, 401)
        self.assertEqual(ctx.exception.detail, "Token expired")

    def test_tampered_token_is_rejected_with_401(self):
        forged = jwt.encode(
            {"uid": "abc123"}, "a-different-secret-key-32-characters!", algorithm=ALGORITHM
        )

        with self.assertRaises(HTTPException) as ctx:
            decode_access_token(forged)

        self.assertEqual(ctx.exception.status_code, 401)


class TestJwtConfiguration(unittest.TestCase):
    def test_jwt_defaults_use_hs256_and_24_hour_expiry(self):
        self.assertEqual(settings.JWT_ALGORITHM, "HS256")
        self.assertEqual(settings.JWT_EXPIRE_MINUTES, 60 * 24)


if __name__ == "__main__":
    unittest.main()

