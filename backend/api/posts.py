# backend/api/posts.py

from fastapi import APIRouter, Depends, Header, HTTPException, UploadFile, File, Form
from typing import Optional, List
import uuid

from core.token_utils import decode_access_token
from database.firestore import db
from services.unified_post_service import publish_to_platforms

from firebase_admin import firestore
from dateutil import parser  # Universal date parser

router = APIRouter(prefix="/posts", tags=["Posts"])


# ----------------------------------------------------
# 🔐 AUTH → Extract Firebase UID from JWT
# ----------------------------------------------------
def get_current_user(authorization: str = Header(...)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid token format. Use Bearer <token>")

    payload = decode_access_token(token)

    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    return user_id


# ----------------------------------------------------
# 📝 CREATE POST (Immediate or Scheduled)
# ----------------------------------------------------
@router.post("/create")
async def create_post(
    content: str = Form(...),
    platforms: str = Form(...),
    schedule_date: Optional[str] = Form(None),
    schedule_time: Optional[str] = Form(None),
    media: Optional[UploadFile] = File(None),
    user_id: str = Depends(get_current_user),
):
    # Validation
    if not content.strip():
        raise HTTPException(status_code=400, detail="Content cannot be empty")

    platform_list: List[str] = [p.strip().lower() for p in platforms.split(",") if p.strip()]
    if not platform_list:
        raise HTTPException(status_code=400, detail="Platforms cannot be empty")

    post_id = str(uuid.uuid4())

    # Media Handling
    media_bytes = None
    media_name = None
    if media:
        media_name = media.filename
        media_bytes = await media.read()

    # Scheduling Logic
    scheduled_for = None
    status = "published"
    published_at = firestore.SERVER_TIMESTAMP
    publish_results = {}

    if schedule_date and schedule_time:
        try:
            scheduled_for = parser.parse(f"{schedule_date} {schedule_time}")
            status = "scheduled"
            published_at = None
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid schedule date/time format: {str(e)}"
            )

    # ✅ IMMEDIATE POST → Actually publish to social media
    if status == "published":
        # Get user tokens from Firestore
        user_doc = db.collection("users").document(user_id).get()
        user_data = user_doc.to_dict() or {}

        # 🔄 Always fetch fresh Page Access Token from Facebook API
        import requests as _requests
        fb_user_token = user_data.get("facebook_access_token")
        fb_page_id = user_data.get("facebook_page_id")
        fb_page_token = user_data.get("facebook_page_access_token")

        if fb_user_token and fb_page_id:
            try:
                pages_res = _requests.get(
                    "https://graph.facebook.com/v17.0/me/accounts",
                    params={"access_token": fb_user_token, "fields": "id,name,access_token"},
                    timeout=10,
                ).json()
                for page in pages_res.get("data", []):
                    if page.get("id") == fb_page_id:
                        fresh_token = page.get("access_token")
                        if fresh_token:
                            fb_page_token = fresh_token
                            break
            except Exception:
                pass  # fallback to stored token

        final_fb_token = fb_page_token or fb_user_token

        user_tokens = {
            "facebook_token": final_fb_token,
            "facebook_page_id": fb_page_id,
            "instagram_business_id": user_data.get("instagram_business_id"),
            "instagram_access_token": final_fb_token,
            "linkedin_access_token": user_data.get("linkedin_access_token"),
            "linkedin_author_urn": user_data.get("linkedin_author_urn"),
        }

        # Call the actual publish service
        try:
            publish_results = publish_to_platforms(
                platforms=platform_list,
                content=content,
                media_bytes=media_bytes,
                user_tokens=user_tokens,
            )

            # If ALL platforms failed → return error
            if not publish_results.get("success"):
                return {
                    "success": False,
                    "post_id": post_id,
                    "status": "failed",
                    "publish_results": publish_results,
                    "message": "Post failed on all platforms. Check publish_results for details."
                }

        except Exception as e:
            return {
                "success": False,
                "post_id": post_id,
                "status": "failed",
                "error": str(e),
                "message": "Publishing failed due to server error."
            }

        # Update status based on actual result
        posted_to = publish_results.get("posted_to", [])
        if not posted_to:
            status = "failed"
            published_at = None

    # Firestore Save
    doc_data = {
        "post_id": post_id,
        "user_id": user_id,
        "content": content,
        "platforms": platform_list,
        "media_name": media_name,

        "created_at": firestore.SERVER_TIMESTAMP,
        "status": status,

        # schedule
        "scheduled_for": scheduled_for,

        # publish timestamp
        "published_at": published_at,

        # actual publish results from APIs
        "publish_results": publish_results if status == "published" else {},
    }

    db.collection("posts").document(post_id).set(doc_data)

    return {
        "success": True,
        "post_id": post_id,
        "scheduled": status == "scheduled",
        "status": status,
        "posted_to": publish_results.get("posted_to", []) if status == "published" else [],
        "publish_results": publish_results if status == "published" else {},
    }


# ----------------------------------------------------
# 📬 GET ALL POSTS
# ----------------------------------------------------
@router.get("/my-posts")
def get_my_posts(user_id: str = Depends(get_current_user)):
    posts_ref = (
        db.collection("posts")
        .where("user_id", "==", user_id)
        .order_by("created_at", direction=firestore.Query.DESCENDING)
    )

    posts = [doc.to_dict() for doc in posts_ref.stream()]
    return {"total": len(posts), "posts": posts}


# ----------------------------------------------------
# ❌ DELETE POST
# ----------------------------------------------------
@router.delete("/{post_id}")
def delete_post(post_id: str, user_id: str = Depends(get_current_user)):
    ref = db.collection("posts").document(post_id)
    snap = ref.get()

    if not snap.exists:
        raise HTTPException(status_code=404, detail="Post not found")

    if snap.to_dict().get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    ref.delete()
    return {"success": True, "message": "Post deleted"}


# ----------------------------------------------------
# 🔐 TEST PROTECTED ROUTE
# ----------------------------------------------------
@router.get("/protected-test")
def protected_test(current_user=Depends(get_current_user)):
    return {"message": "JWT working!", "user": current_user}
