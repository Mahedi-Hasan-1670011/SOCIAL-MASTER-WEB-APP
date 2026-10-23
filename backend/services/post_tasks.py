# backend/services/post_tasks.py
# Celery replaced with direct functions — APScheduler calls these from main.py

from datetime import datetime, timezone
from typing import Dict, Any, Optional, List

from firebase_admin import firestore

from database.firestore import db
from services.social_poster import SocialPoster

COLLECTION_POSTS = "posts"
COLLECTION_USERS = "users"


# ---------------------------------------------------
# Helpers
# ---------------------------------------------------
def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _to_utc_dt(value) -> Optional[datetime]:
    if value is None:
        return None
    if hasattr(value, "to_datetime"):
        dt = value.to_datetime()
    else:
        dt = value
    if isinstance(dt, datetime):
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    return None


def _log_post_event(post_id: str, user_id: Optional[str], event_type: str, details: Dict[str, Any]):
    try:
        db.collection(COLLECTION_POSTS) \
          .document(post_id) \
          .collection("logs") \
          .add({
              "post_id": post_id,
              "user_id": user_id,
              "event_type": event_type,
              "details": details,
              "timestamp": firestore.SERVER_TIMESTAMP,
          })
    except Exception:
        pass


def _build_user_tokens(user_profile: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "facebook_page_id": user_profile.get("facebook_page_id"),
        "facebook_token": user_profile.get("facebook_page_access_token")
                         or user_profile.get("facebook_access_token"),
        "instagram_business_id": user_profile.get("instagram_business_id"),
        "instagram_access_token": user_profile.get("instagram_access_token"),
        "linkedin_author_urn": user_profile.get("linkedin_author_urn"),
        "linkedin_access_token": user_profile.get("linkedin_access_token"),
        "twitter_token": user_profile.get("twitter_access_token"),
    }


def _publish_real(post_data: Dict[str, Any], tokens: Dict[str, Any]) -> Dict[str, Any]:
    poster = SocialPoster()
    return poster.publish(
        platforms=post_data.get("platforms", []) or [],
        content=post_data.get("content", "") or "",
        media_bytes=None,
        user_tokens=tokens,
    )


def _did_post_any(result: Any) -> bool:
    if not result:
        return False
    if isinstance(result, dict):
        if isinstance(result.get("posted_to"), list) and len(result["posted_to"]) > 0:
            return True
        for v in result.values():
            if isinstance(v, dict) and v.get("success") is True:
                return True
    return False


def _extract_posted_to(result: Any) -> List[str]:
    if not result:
        return []
    if isinstance(result, dict):
        posted_to = result.get("posted_to")
        if isinstance(posted_to, list):
            return [str(x) for x in posted_to]
        out = []
        for k, v in result.items():
            if isinstance(v, dict) and v.get("success") is True:
                out.append(str(k))
        return out
    return []


# ---------------------------------------------------
# 🟢 Publish Single Post (called directly, no Celery)
# ---------------------------------------------------
def publish_post_task(post_id: str) -> Dict[str, Any]:
    doc_ref = db.collection(COLLECTION_POSTS).document(post_id)
    snap = doc_ref.get()

    if not snap.exists:
        return {"success": False, "error": "Post not found", "post_id": post_id}

    post_data = snap.to_dict() or {}
    user_id = post_data.get("user_id")

    if not user_id:
        doc_ref.update({"status": "failed", "failed_at": firestore.SERVER_TIMESTAMP, "error": "Missing user_id"})
        _log_post_event(post_id, None, "failed", {"error": "Missing user_id"})
        return {"success": False, "post_id": post_id, "error": "Missing user_id"}

    # Prevent duplicate runs
    status = post_data.get("status")
    if status in ("processing", "published"):
        return {"success": False, "post_id": post_id, "error": f"Already {status}"}

    # Mark processing
    doc_ref.update({"status": "processing", "processing_at": firestore.SERVER_TIMESTAMP})
    _log_post_event(post_id, user_id, "processing", {"message": "Publishing started"})

    user_profile = db.collection(COLLECTION_USERS).document(user_id).get().to_dict() or {}
    tokens = _build_user_tokens(user_profile)

    try:
        result = _publish_real(post_data, tokens)

        if not _did_post_any(result):
            doc_ref.update({
                "status": "failed",
                "failed_at": firestore.SERVER_TIMESTAMP,
                "error": "No platform posted successfully",
                "last_publish_result": result,
            })
            _log_post_event(post_id, user_id, "failed", {"error": "No platform posted successfully", "result": result})
            return {"success": False, "post_id": post_id, "error": "No platform posted successfully", "result": result}

        posted_to = _extract_posted_to(result)
        doc_ref.update({
            "status": "published",
            "published_at": firestore.SERVER_TIMESTAMP,
            "platforms": posted_to or post_data.get("platforms", []),
            "last_publish_result": result,
            "scheduled_for": None,
            "scheduled_for_utc": None,
        })
        _log_post_event(post_id, user_id, "published", {"posted_to": posted_to, "result": result})
        return {"success": True, "post_id": post_id, "posted_to": posted_to, "result": result}

    except Exception as e:
        error = str(e)
        doc_ref.update({"status": "failed", "failed_at": firestore.SERVER_TIMESTAMP, "error": error})
        _log_post_event(post_id, user_id, "failed", {"error": error})
        return {"success": False, "post_id": post_id, "error": error}


# ---------------------------------------------------
# 🕒 Check & Publish All Due Scheduled Posts
# Called every minute by APScheduler in main.py
# ---------------------------------------------------
def check_scheduled_posts() -> Dict[str, Any]:
    now = _now_utc()
    print(f"[Scheduler] Checking scheduled posts at {now.isoformat()}")

    try:
        docs = (
            db.collection(COLLECTION_POSTS)
            .where("status", "==", "scheduled")
            .where("scheduled_for_utc", "<=", now)
            .stream()
        )
    except Exception as e:
        print(f"[Scheduler] Firestore query failed: {e}")
        return {"success": False, "error": str(e)}

    triggered = []
    checked = 0

    for doc in docs:
        checked += 1
        post_id = doc.id
        data = doc.to_dict() or {}
        user_id = data.get("user_id")

        scheduled_for = _to_utc_dt(data.get("scheduled_for_utc"))
        if not scheduled_for or scheduled_for > now:
            continue

        # Claim atomically
        post_ref = db.collection(COLLECTION_POSTS).document(post_id)
        try:
            snap = post_ref.get()
            if not snap.exists:
                continue
            cur = snap.to_dict() or {}
            if cur.get("status") != "scheduled":
                continue
            post_ref.update({"status": "queued", "queued_at": firestore.SERVER_TIMESTAMP})
        except Exception as e:
            print(f"[Scheduler] Failed to claim post {post_id}: {e}")
            continue

        _log_post_event(post_id, user_id, "queued", {"reason": "scheduled time reached"})

        # Publish directly (no Celery delay — runs synchronously in background thread)
        try:
            result = publish_post_task(post_id)
            triggered.append({"post_id": post_id, "result": result})
            print(f"[Scheduler] Published post {post_id}: {result}")
        except Exception as e:
            print(f"[Scheduler] Publish failed for {post_id}: {e}")

    print(f"[Scheduler] Done — checked={checked}, triggered={len(triggered)}")
    return {"success": True, "checked": checked, "triggered": triggered, "checked_at": now.isoformat()}
