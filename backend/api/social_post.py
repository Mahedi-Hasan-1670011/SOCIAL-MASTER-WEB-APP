# backend/api/social_post.py

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    UploadFile,
    File,
    Form,
    Header,
)
from typing import Optional, List
import uuid

from core.token_utils import decode_access_token
from database.firestore import db
from firebase_admin import firestore
from services.unified_post_service import publish_to_platforms

router = APIRouter(
    prefix="/social-post",
    tags=["Social Post"]
)

# ----------------------------------------------------
# 🔐 Extract Current User From JWT
# ----------------------------------------------------
def get_current_user(authorization: str = Header(...)) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid token format")

    payload = decode_access_token(token)
    user_id = payload.get("uid")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    return user_id


# ----------------------------------------------------
# 🚀 MAIN ENDPOINT — Multi-platform posting
# ----------------------------------------------------
@router.post("/publish")
async def publish_social_post(
    content: str = Form(...),
    platforms: str = Form(...),
    media: Optional[UploadFile] = File(None),
    user_id: str = Depends(get_current_user),
):

    if not content.strip():
        raise HTTPException(status_code=400, detail="Content cannot be empty")

    # ✅ frontend থেকে আসা platforms (user-selected)
    requested_platforms: List[str] = [
        p.strip().lower() for p in platforms.split(",") if p.strip()
    ]
    if not requested_platforms:
        raise HTTPException(status_code=400, detail="Platforms cannot be empty")

    media_bytes = await media.read() if media else None
    media_name = media.filename if media else None

    user_snapshot = db.collection("users").document(user_id).get()
    if not user_snapshot.exists:
        raise HTTPException(status_code=404, detail="User not found")

    user_doc = user_snapshot.to_dict()

    # ----------------------------------------------------
    # 🔥 TOKENS — Always fetch fresh Page Access Token
    # ----------------------------------------------------
    import requests as _req
    fb_user_token = user_doc.get("facebook_access_token")
    fb_page_id    = user_doc.get("facebook_page_id")
    fb_page_token = user_doc.get("facebook_page_access_token")

    # Fetch fresh Page Access Token from Facebook API
    if fb_user_token and fb_page_id:
        try:
            pages_res = _req.get(
                "https://graph.facebook.com/v17.0/me/accounts",
                params={"access_token": fb_user_token, "fields": "id,name,access_token"},
                timeout=10,
            ).json()
            for page in pages_res.get("data", []):
                if page.get("id") == fb_page_id:
                    fresh = page.get("access_token")
                    if fresh:
                        fb_page_token = fresh
                        print(f"✅ Fresh Page Token fetched for page {fb_page_id}")
                    break
        except Exception as e:
            print(f"⚠️ Could not fetch fresh page token: {e}")

    final_fb_token = fb_page_token or fb_user_token

    user_tokens = {
        "facebook_page_id": fb_page_id,
        "facebook_token":   final_fb_token,

        "instagram_business_id":  user_doc.get("instagram_business_id"),
        "instagram_access_token": final_fb_token,

        "linkedin_author_urn":    user_doc.get("linkedin_author_urn"),
        "linkedin_access_token":  user_doc.get("linkedin_access_token"),
    }

    # ----------------------------------------------------
    # ✅ Publish via unified service
    # ----------------------------------------------------
    try:
        unified_result = publish_to_platforms(
            platforms=requested_platforms,
            content=content,
            media_bytes=media_bytes,
            user_tokens=user_tokens,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Platform publishing error: {str(e)}")

    posted_to = unified_result.get("posted_to", [])      # ✅ actually succeeded platforms
    publish_results = unified_result.get("results", {})  # ✅ per-platform results

    # ✅ Important: immediate publish হলে "published" দাও
    status = "published" if posted_to else "failed"

    post_id = str(uuid.uuid4())

    # ----------------------------------------------------
    # ✅ Save post log to Firestore
    # ----------------------------------------------------
    doc_data = {
        "post_id": post_id,
        "user_id": user_id,
        "content": content,

        # ✅ requested vs posted_to
        "requested_platforms": requested_platforms,
        "platforms": posted_to,

        "media_name": media_name,
        "status": status,

        "created_at": firestore.SERVER_TIMESTAMP,
        "scheduled_for": None,

        # ✅ Option B: publish success time
        "published_at": firestore.SERVER_TIMESTAMP if posted_to else None,

        "publish_result": publish_results,
    }

    db.collection("posts").document(post_id).set(doc_data)

    return {
        "success": True,
        "message": "Post sent successfully!" if posted_to else "Posting failed",
        "post_id": post_id,
        "requested_platforms": requested_platforms,
        "platforms": posted_to,
        "results": publish_results,
        "status": status,
    }
