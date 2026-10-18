# backend/services/instagram.py

import requests
from typing import Dict, Any


class InstagramService:
    """
    Instagram Business Posting Service
    - Requires per-user Instagram Business ID + Access Token
    - If missing, returns mock success
    """

    BASE_URL = "https://graph.facebook.com/v17.0"

    def __init__(self):
        # Tokens must be passed per-user dynamically
        pass

    # ----------------------------------------------------
    # 📸 POST IMAGE TO INSTAGRAM BUSINESS
    # ----------------------------------------------------
    def post_image(
        self,
        caption: str,
        image_bytes: bytes,
        business_id: str,
        access_token: str,
        mime_type: str = "image/jpeg",
    ) -> Dict[str, Any]:

        # MOCK MODE — no credentials
        if not business_id or not access_token:
            return {
                "success": True,
                "mock": True,
                "message": "Mock Instagram image post success",
                "caption": caption
            }

        # --------------------------------
        # 🔹 Step 1: Upload media
        # --------------------------------
        upload_url = f"{self.BASE_URL}/{business_id}/media"

        files = {
            "source": ("uploaded_image", image_bytes, mime_type)
        }

        data = {
            "caption": caption,
            "access_token": access_token
        }

        try:
            upload_resp = requests.post(upload_url, data=data, files=files, timeout=20)

            if upload_resp.status_code != 200:
                return {
                    "success": False,
                    "stage": "upload",
                    "error": upload_resp.text
                }

            upload_json = upload_resp.json()
            creation_id = upload_json.get("id")

            if not creation_id:
                return {
                    "success": False,
                    "stage": "upload",
                    "error": "creation_id missing",
                    "details": upload_json
                }

        except Exception as e:
            return {"success": False, "stage": "upload", "error": str(e)}

        # --------------------------------
        # 🔹 Step 2: Publish uploaded media
        # --------------------------------
        publish_url = f"{self.BASE_URL}/{business_id}/media_publish"
        params = {
            "creation_id": creation_id,
            "access_token": access_token
        }

        try:
            publish_resp = requests.post(publish_url, params=params, timeout=20)

            if publish_resp.status_code != 200:
                return {
                    "success": False,
                    "stage": "publish",
                    "error": publish_resp.text
                }

            publish_json = publish_resp.json()
            return {
                "success": True,
                "post_id": publish_json.get("id"),
                "creation_id": creation_id
            }

        except Exception as e:
            return {"success": False, "stage": "publish", "error": str(e)}
