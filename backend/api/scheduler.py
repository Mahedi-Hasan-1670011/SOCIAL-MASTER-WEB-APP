# backend/api/scheduler.py

from fastapi import APIRouter, Depends, Header, HTTPException, Form
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from firebase_admin import firestore

from core.token_utils import decode_access_token
from database.firestore import db

router = APIRouter(prefix="/scheduler", tags=["Scheduler"])

COLLECTION_POSTS = "posts"
BD_TZ = ZoneInfo("Asia/Dhaka")


# ---------------------------------------------------------
# 🔐 Extract Firebase UID from JWT Token
# ---------------------------------------------------------
def get_current_user(authorization: str = Header(...)) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(status_code=401, detail="Invalid token format")

    payload = decode_access_token(token)
    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid user in token")

    return user_id


# ---------------------------------------------------------
# 🕒 Parse BD local date+time safely
# Accepts:
#   date: YYYY-MM-DD
#   time: "HH:MM" (24h) OR "H:MM AM/PM"
# Returns:
#   bd_naive (no tz), utc_dt (tz-aware), local_label
# ---------------------------------------------------------
def parse_schedule_dt_bd(schedule_date: str, schedule_time: str):
    schedule_string = f"{schedule_date} {schedule_time}".strip()

    local_naive = None
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %I:%M %p"):
        try:
            local_naive = datetime.strptime(schedule_string, fmt)
            break
        except ValueError:
            pass

    if local_naive is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid date/time. Use YYYY-MM-DD and HH:MM (24h) or H:MM AM/PM",
        )

    # ✅ BD local naive (store in Firestore for UI-friendly)
    bd_naive = local_naive

    # ✅ Convert to UTC for worker comparisons
    bd_aware = bd_naive.replace(tzinfo=BD_TZ)
    utc_dt = bd_aware.astimezone(timezone.utc)

    # ✅ Exact label for UI (05:50 AM)
    local_label = bd_aware.strftime("%d/%m/%Y @ %I:%M %p")

    return bd_naive, utc_dt, local_label


# ---------------------------------------------------------
# 📌 Schedule a post (FormData)
# ---------------------------------------------------------
@router.post("/add")
async def schedule_post(
    content: str = Form(...),
    platforms: str = Form(...),
    schedule_date: str = Form(...),
    schedule_time: str = Form(...),
    user_id: str = Depends(get_current_user),
):
    post_id = datetime.utcnow().strftime("%Y%m%d%H%M%S%f")

    platform_list = [p.strip() for p in platforms.split(",") if p.strip()]
    if not platform_list:
        raise HTTPException(status_code=400, detail="platforms cannot be empty")

    bd_naive, utc_dt, local_label = parse_schedule_dt_bd(schedule_date, schedule_time)

    doc = {
        "post_id": post_id,
        "user_id": user_id,
        "content": content,
        "platforms": platform_list,

        # ✅ BD local (naive) for UI ordering/display if needed
        "scheduled_for": bd_naive,

        # ✅ UTC datetime for worker logic
        "scheduled_for_utc": utc_dt,

        # ✅ UI-friendly exact string
        "scheduled_for_local": local_label,
        "timezone": "Asia/Dhaka",

        "status": "scheduled",
        "created_at": firestore.SERVER_TIMESTAMP,
    }

    db.collection(COLLECTION_POSTS).document(post_id).set(doc)

    return {
        "success": True,
        "message": "Post scheduled successfully",
        "post_id": post_id,
        "scheduled": True,
        "scheduled_for": bd_naive.isoformat(),          # BD naive string
        "scheduled_for_utc": utc_dt.isoformat(),        # UTC string
        "scheduled_for_local": local_label,             # "03/12/2025 @ 05:50 AM"
        "timezone": "Asia/Dhaka",
    }


# ---------------------------------------------------------
# 📬 Get scheduled posts for user
# ---------------------------------------------------------
@router.get("/my-scheduled")
def get_scheduled_posts(user_id: str = Depends(get_current_user)):
    try:
        # ✅ order_by UTC field (more reliable)
        docs = (
            db.collection(COLLECTION_POSTS)
            .where("user_id", "==", user_id)
            .where("status", "==", "scheduled")
            .order_by("scheduled_for_utc")
            .stream()
        )

        posts = [d.to_dict() for d in docs]
        return {"success": True, "total": len(posts), "posts": posts}

    except Exception as e:
        msg = str(e)
        if "requires an index" in msg:
            return {
                "success": False,
                "error": "Firestore index missing for posts query.",
                "needs_index": True,
                "message": "Create index in Firebase Console → Firestore → Indexes",
                "firestore_error": msg,
            }
        raise HTTPException(status_code=500, detail=f"Failed to load scheduled posts: {msg}")


# ---------------------------------------------------------
# 🗑 Delete a scheduled post
# ---------------------------------------------------------
@router.delete("/delete/{post_id}")
def delete_scheduled_post(post_id: str, user_id: str = Depends(get_current_user)):
    ref = db.collection(COLLECTION_POSTS).document(post_id)
    snap = ref.get()

    if not snap.exists:
        raise HTTPException(status_code=404, detail="Post not found")

    data = snap.to_dict() or {}
    if data.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Not allowed")

    ref.delete()
    return {"success": True, "post_id": post_id}


# ---------------------------------------------------------
# ✏ Update a scheduled post (FormData)
# ---------------------------------------------------------
@router.put("/update/{post_id}")
def update_scheduled_post(
    post_id: str,
    content: str = Form(...),
    platforms: str = Form(...),
    schedule_date: str = Form(...),
    schedule_time: str = Form(...),
    user_id: str = Depends(get_current_user),
):
    ref = db.collection(COLLECTION_POSTS).document(post_id)
    snap = ref.get()

    if not snap.exists:
        raise HTTPException(status_code=404, detail="Post not found")

    old = snap.to_dict() or {}
    if old.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Not allowed")

    platform_list = [p.strip() for p in platforms.split(",") if p.strip()]
    if not platform_list:
        raise HTTPException(status_code=400, detail="platforms cannot be empty")

    bd_naive, utc_dt, local_label = parse_schedule_dt_bd(schedule_date, schedule_time)

    ref.update(
        {
            "content": content,
            "platforms": platform_list,
            "scheduled_for": bd_naive,
            "scheduled_for_utc": utc_dt,
            "scheduled_for_local": local_label,
            "timezone": "Asia/Dhaka",
            "status": "scheduled",
            "updated_at": firestore.SERVER_TIMESTAMP,
        }
    )

    return {
        "success": True,
        "post_id": post_id,
        "scheduled_for": bd_naive.isoformat(),
        "scheduled_for_utc": utc_dt.isoformat(),
        "scheduled_for_local": local_label,
        "timezone": "Asia/Dhaka",
    }


# ---------------------------------------------------------
# 🕒 Get due posts (for worker / debugging)
# ---------------------------------------------------------
@router.get("/due")
def get_due_posts():
    now_utc = datetime.now(timezone.utc)

    # ✅ where <= + order_by same field (Firestore rule)
    docs = (
        db.collection(COLLECTION_POSTS)
        .where("status", "==", "scheduled")
        .where("scheduled_for_utc", "<=", now_utc)
        .order_by("scheduled_for_utc")
        .limit(20)
        .stream()
    )

    posts = [d.to_dict() for d in docs]
    return {"success": True, "now_utc": now_utc.isoformat(), "total": len(posts), "posts": posts}
