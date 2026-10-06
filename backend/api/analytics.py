# backend/api/analytics.py

from fastapi import APIRouter, Depends, HTTPException, Header
from datetime import datetime, timedelta, timezone

from core.token_utils import decode_access_token
from database.firestore import db

router = APIRouter(prefix="/analytics", tags=["Analytics"])


# -----------------------------
# 🔐 AUTH HELPER
# -----------------------------
def get_current_user(authorization: str = Header(...)):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    scheme, _, token = authorization.partition(" ")

    if scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid token format")

    try:
        payload = decode_access_token(token)
        uid = payload.get("uid")
        if not uid:
            raise HTTPException(status_code=401, detail="Invalid token payload")
        return uid
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")


def calc_change(current: int, previous: int) -> float:
    """Calculate % change from previous to current period."""
    if previous == 0:
        return 0.0 if current == 0 else 100.0
    return round((current - previous) / previous * 100, 1)


# -----------------------------
# 📊 ANALYTICS SUMMARY — with real growth %
# -----------------------------
@router.get("/summary")
def analytics_summary(user_id: str = Depends(get_current_user)):

    now        = datetime.now(timezone.utc)
    week_start = now - timedelta(days=7)   # this week
    prev_start = now - timedelta(days=14)  # last week

    posts_ref = db.collection("posts").where("user_id", "==", user_id)
    posts = list(posts_ref.stream())

    # Totals
    total_posts = 0
    scheduled   = 0
    published   = 0
    failed      = 0

    # This week vs last week
    sched_this  = 0; sched_prev  = 0
    pub_this    = 0; pub_prev    = 0

    for doc in posts:
        data   = doc.to_dict()
        status = data.get("status", "")

        # Parse created_at
        created_raw = data.get("created_at")
        created_at  = None
        if created_raw:
            try:
                if hasattr(created_raw, "timestamp"):        # Firestore Timestamp
                    created_at = datetime.fromtimestamp(
                        created_raw.timestamp(), tz=timezone.utc
                    )
                elif isinstance(created_raw, (int, float)):  # Unix epoch
                    created_at = datetime.fromtimestamp(created_raw, tz=timezone.utc)
                elif isinstance(created_raw, str):
                    created_at = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
            except Exception:
                pass

        total_posts += 1

        if status == "scheduled":
            scheduled += 1
            if created_at:
                if created_at >= week_start:        sched_this += 1
                elif created_at >= prev_start:      sched_prev += 1

        elif status in ("immediate", "published"):
            published += 1
            if created_at:
                if created_at >= week_start:        pub_this += 1
                elif created_at >= prev_start:      pub_prev += 1

        elif status == "failed":
            failed += 1

    return {
        "total_posts":      total_posts,
        "scheduled":        scheduled,
        "published":        published,
        "failed":           failed,
        # ✅ Real growth % (this week vs last week)
        "scheduled_change": calc_change(sched_this, sched_prev),
        "published_change": calc_change(pub_this,   pub_prev),
    }


# -----------------------------
# 📈 ENGAGEMENT via Facebook Page Insights API
# Metrics: page_fans, page_post_engagements, page_actions_post_reactions_like_total,
#          page_engaged_users, page_views_total
# + per-post comments & shares from last 7 days
# -----------------------------
@router.get("/engagement")
def real_engagement(user_id: str = Depends(get_current_user)):
    import requests as _req
    from urllib.parse import urlencode

    GRAPH = "https://graph.facebook.com/v17.0"
    now        = datetime.now(timezone.utc)
    week_start = now - timedelta(days=7)
    since_ts   = int(week_start.timestamp())
    until_ts   = int(now.timestamp())

    day_labels = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    day_engage = [0] * 7
    day_likes  = [0] * 7

    total_likes     = 0
    total_comments  = 0
    total_shares    = 0
    total_followers = 0
    fb_connected    = False

    # ── Get user's FB credentials
    user_doc   = db.collection("users").document(user_id).get().to_dict() or {}
    fb_page_id = user_doc.get("facebook_page_id")
    fb_token   = user_doc.get("facebook_page_access_token") or user_doc.get("facebook_access_token")

    if fb_page_id and fb_token:
        fb_connected = True

        # ── 1) Followers — Always try fan_count first (works without read_insights)
        try:
            page_res = _req.get(
                f"{GRAPH}/{fb_page_id}",
                params={"fields": "fan_count,followers_count,name", "access_token": fb_token},
                timeout=10,
            ).json()
            total_followers = (
                page_res.get("followers_count")
                or page_res.get("fan_count")
                or 0
            )
            print(f"[OK] Page followers: {total_followers} (page: {page_res.get('name')})")
        except Exception as e:
            print(f"fan_count fetch failed: {e}")

        # ── Upgrade: try Insights page_fans if read_insights scope available
        if total_followers == 0:
            try:
                fans_res = _req.get(
                    f"{GRAPH}/{fb_page_id}/insights/page_fans",
                    params={"period": "lifetime", "access_token": fb_token},
                    timeout=10,
                ).json()
                fans_data = fans_res.get("data", [])
                if fans_data:
                    insights_val = fans_data[-1].get("values", [{}])[-1].get("value", 0)
                    if insights_val:
                        total_followers = insights_val
            except Exception as e:
                print(f"page_fans insights failed: {e}")

        # ── 2) Page Reactions (Likes) via Insights — last 7 days daily
        try:
            reactions_res = _req.get(
                f"{GRAPH}/{fb_page_id}/insights/page_actions_post_reactions_like_total",
                params={
                    "period": "day",
                    "since": since_ts,
                    "until": until_ts,
                    "access_token": fb_token,
                },
                timeout=10,
            ).json()
            for entry in reactions_res.get("data", [{}])[0].get("values", []):
                end_time = entry.get("end_time", "")
                val      = entry.get("value", 0)
                if end_time:
                    try:
                        dt = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
                        wd = dt.weekday()
                        day_likes[wd]  += val
                        day_engage[wd] += val
                        total_likes    += val
                    except Exception:
                        pass
        except Exception as e:
            print(f"page_reactions insights failed: {e}")

        # ── 3) Page Post Engagements via Insights — last 7 days daily
        try:
            eng_res = _req.get(
                f"{GRAPH}/{fb_page_id}/insights/page_post_engagements",
                params={
                    "period": "day",
                    "since": since_ts,
                    "until": until_ts,
                    "access_token": fb_token,
                },
                timeout=10,
            ).json()
            for entry in eng_res.get("data", [{}])[0].get("values", []):
                end_time = entry.get("end_time", "")
                val      = entry.get("value", 0)
                if end_time:
                    try:
                        dt = datetime.fromisoformat(end_time.replace("Z", "+00:00"))
                        wd = dt.weekday()
                        day_engage[wd] = max(day_engage[wd], val)  # use max to avoid double-counting
                    except Exception:
                        pass
        except Exception as e:
            print(f"page_post_engagements insights failed: {e}")

        # ── 4) Per-post Comments & Shares from last 7 days posts
        try:
            posts_res = _req.get(
                f"{GRAPH}/{fb_page_id}/posts",
                params={
                    "fields": "id,created_time,comments.summary(true).limit(0),shares",
                    "since": since_ts,
                    "until": until_ts,
                    "limit": 25,
                    "access_token": fb_token,
                },
                timeout=12,
            ).json()
            for post in posts_res.get("data", []):
                total_comments += post.get("comments", {}).get("summary", {}).get("total_count", 0)
                total_shares   += post.get("shares", {}).get("count", 0)
        except Exception as e:
            print(f"per-post comments/shares failed: {e}")

    # ── 5) Count posts this week from Firestore (for posts_this_week stat)
    posts_ref = db.collection("posts").where("user_id", "==", user_id)
    posts_this_week = 0
    for doc in list(posts_ref.stream()):
        data = doc.to_dict()
        created_raw = data.get("created_at")
        created_at = None
        if created_raw:
            try:
                if hasattr(created_raw, "timestamp"):
                    created_at = datetime.fromtimestamp(created_raw.timestamp(), tz=timezone.utc)
                elif isinstance(created_raw, (int, float)):
                    created_at = datetime.fromtimestamp(created_raw, tz=timezone.utc)
                elif isinstance(created_raw, str):
                    created_at = datetime.fromisoformat(created_raw.replace("Z", "+00:00"))
            except Exception:
                pass
        if created_at and created_at >= week_start:
            posts_this_week += 1

    # ── 6) Build chart
    chart = [
        {
            "day":        day_labels[i],
            "engagement": day_engage[i],
            "likes":      day_likes[i],
        }
        for i in range(7)
    ]

    total_engagement = total_likes + total_comments + total_shares
    if not fb_connected:
        total_engagement = posts_this_week

    engagement_rate = (
        round(total_engagement / max(total_followers, 1) * 100, 2)
        if total_followers > 0 else 0.0
    )

    return {
        "followers":       total_followers,
        "likes":           total_likes,
        "comments":        total_comments,
        "shares":          total_shares,
        "engagement_rate": engagement_rate,
        "chart":           chart,
        "fb_connected":    fb_connected,
        "posts_this_week": posts_this_week,
    }

