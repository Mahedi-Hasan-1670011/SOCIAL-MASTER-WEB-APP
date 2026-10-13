# backend/services/linkedin.py

import requests
from typing import Dict, Any


class LinkedInService:
    """
    LinkedIn Posting Service (UGC Posts API)
    - Token & Author URN must be passed per-user (SaaS safe)
    - Supports mock mode if token missing
    """

    BASE_URL = "https://api.linkedin.com/v2"

    def __init__(self):
        # No static token — multi-user SaaS safe!
        pass

    # ----------------------------------------------------
    # 🔹 POST TEXT TO LINKEDIN
    # ----------------------------------------------------
    def post_text(self, author_urn: str, message: str, access_token: str) -> Dict[str, Any]:

        # Mock mode (no user token)
        if not access_token:
            return {
                "success": True,
                "mock": True,
                "message": "Mock LinkedIn text post success",
                "author": author_urn,
                "content": message,
            }

        url = f"{self.BASE_URL}/ugcPosts"

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }

        payload = {
            "author": author_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": message},
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            },
        }

        try:
            resp = requests.post(url, json=payload, headers=headers, timeout=15)

            if resp.status_code not in (200, 201):
                return {
                    "success": False,
                    "status": resp.status_code,
                    "error": resp.text,
                }

            data = resp.json()
            return {
                "success": True,
                "post_urn": data.get("id"),
            }

        except Exception as e:
            return {"success": False, "error": str(e)}

    # ----------------------------------------------------
    # 🔹 POST IMAGE TO LINKEDIN (Multi-step)
    # ----------------------------------------------------
    def post_image(self, author_urn: str, caption: str, image_bytes: bytes, access_token: str) -> Dict[str, Any]:

        # Mock mode (no credentials)
        if not access_token:
            return {
                "success": True,
                "mock": True,
                "message": "Mock LinkedIn image post success",
                "caption": caption,
                "author": author_urn,
            }

        # ---------- Step 1: Register Upload ----------
        register_url = f"{self.BASE_URL}/assets?action=registerUpload"

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
            "X-Restli-Protocol-Version": "2.0.0",
        }

        register_payload = {
            "registerUploadRequest": {
                "recipes": ["urn:li:digitalmediaRecipe:feedshare-image"],
                "owner": author_urn,
                "serviceRelationships": [
                    {
                        "identifier": "urn:li:userGeneratedContent",
                        "relationshipType": "OWNER"
                    }
                ]
            }
        }

        try:
            r = requests.post(register_url, json=register_payload, headers=headers, timeout=15)
            if r.status_code not in (200, 201):
                return {"success": False, "stage": "register", "error": r.text}

            data = r.json()
            upload_url = data["value"]["uploadMechanism"]["com.linkedin.digitalmedia.uploading.MediaUploadHttpRequest"]["uploadUrl"]
            asset_urn = data["value"]["asset"]

        except Exception as e:
            return {"success": False, "stage": "register", "error": str(e)}

        # ---------- Step 2: Upload Image to Azure ----------
        try:
            put_headers = {"Authorization": f"Bearer {access_token}"}
            upload_resp = requests.put(upload_url, data=image_bytes, headers=put_headers, timeout=15)

            if upload_resp.status_code not in (200, 201):
                return {"success": False, "stage": "upload", "error": upload_resp.text}

        except Exception as e:
            return {"success": False, "stage": "upload", "error": str(e)}

        # ---------- Step 3: Publish Post ----------
        post_url = f"{self.BASE_URL}/ugcPosts"

        post_payload = {
            "author": author_urn,
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": caption},
                    "shareMediaCategory": "IMAGE",
                    "media": [
                        {
                            "status": "READY",
                            "description": {"text": caption},
                            "media": asset_urn,
                            "title": {"text": "Image"},
                        }
                    ],
                }
            },
            "visibility": {
                "com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"
            },
        }

        try:
            final_resp = requests.post(post_url, json=post_payload, headers=headers, timeout=15)

            if final_resp.status_code not in (200, 201):
                return {"success": False, "stage": "publish", "error": final_resp.text}

            return {
                "success": True,
                "post_urn": final_resp.json().get("id"),
                "asset_urn": asset_urn,
            }

        except Exception as e:
            return {"success": False, "stage": "publish", "error": str(e)}
