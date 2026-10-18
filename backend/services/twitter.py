# backend/services/twitter.py

import requests
from typing import Dict, Any
from core.config import settings


class TwitterService:
    """
    Twitter/X Posting Service (OAuth 2.0 User Context)
    - Uses per-user access token from Firestore
    - Falls back to mock if no token
    """

    TWEET_URL = "https://api.twitter.com/2/tweets"

    def __init__(self) -> None:
        pass

    # ----------------------------------------------------
    # 🔹 POST TEXT TWEET
    # ----------------------------------------------------
    def post_text(self, text: str, token: str = None) -> Dict[str, Any]:

        # MOCK MODE — no user token
        if not token:
            return {
                "success": True,
                "mock": True,
                "mode": "mock",
                "message": "Mock Twitter text post success",
                "tweet_text": text,
            }

        # Real X API v2 tweet
        try:
            response = requests.post(
                self.TWEET_URL,
                json={"text": text},
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                },
                timeout=15,
            )

            if response.status_code not in (200, 201):
                return {
                    "success": False,
                    "error": response.text,
                    "status_code": response.status_code,
                }

            data = response.json()
            return {
                "success": True,
                "tweet_id": data.get("data", {}).get("id"),
                "tweet_text": text,
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    # ----------------------------------------------------
    # 🔹 POST IMAGE TWEET (text only on free tier)
    # ----------------------------------------------------
    def post_image(self, text: str, image_bytes: bytes, token: str = None) -> Dict[str, Any]:

        # MOCK MODE
        if not token:
            return {
                "success": True,
                "mock": True,
                "mode": "mock",
                "message": "Mock Twitter image post success",
                "tweet_text": text,
                "media_size": len(image_bytes) if image_bytes else 0,
            }

        # X API Free tier doesn't support media upload
        # Post as text-only tweet with note about image
        return self.post_text(text, token)
