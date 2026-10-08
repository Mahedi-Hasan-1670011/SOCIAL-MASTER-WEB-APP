# backend/services/facebook.py

import requests

class FacebookService:

    GRAPH_API_URL = "https://graph.facebook.com/v17.0"

    def __init__(self):
        """Token must be passed from Firestore per user."""
        pass

    # ------------------------------------------------------
    # 📝 POST TEXT
    # ------------------------------------------------------
    def post_text(self, page_id: str, message: str, user_fb_token: str):

        # MOCK MODE
        if not user_fb_token:
            return {
                "success": True,
                "mock": True,
                "message": "Mock Facebook text post success",
                "page_id": page_id,
                "content": message
            }

        url = f"{self.GRAPH_API_URL}/{page_id}/feed"

        params = {
            "message": message,
            "access_token": user_fb_token,
        }

        try:
            response = requests.post(url, data=params, timeout=10)
            print(f"[FB post_text] status={response.status_code} response={response.text[:200]}")

            if response.status_code != 200:
                return {
                    "success": False,
                    "error": response.text,
                    "status_code": response.status_code
                }

            data = response.json()
            return {
                "success": True,
                "post_id": data.get("id")
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    # ------------------------------------------------------
    # 🖼 POST IMAGE
    # ------------------------------------------------------
    def post_image(self, page_id: str, caption: str, image_bytes: bytes, user_fb_token: str):

        # MOCK MODE
        if not user_fb_token:
            return {
                "success": True,
                "mock": True,
                "message": "Mock Facebook image post success",
                "caption": caption,
                "page_id": page_id
            }

        url = f"{self.GRAPH_API_URL}/{page_id}/photos"

        data = {
            "caption": caption,
            "access_token": user_fb_token,
        }

        files = {
            "source": ("uploaded_image", image_bytes)
        }

        try:
            response = requests.post(url, data=data, files=files, timeout=15)

            if response.status_code != 200:
                return {
                    "success": False,
                    "error": response.text,
                    "status_code": response.status_code
                }

            data = response.json()
            return {
                "success": True,
                "photo_id": data.get("id")
            }

        except Exception as e:
            return {"success": False, "error": str(e)}
