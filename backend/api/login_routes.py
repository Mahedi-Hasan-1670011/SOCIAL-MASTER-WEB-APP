# login_routes.py

from fastapi import APIRouter, HTTPException, Depends, Query
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
import urllib.parse
import requests
from datetime import datetime

from core.token_utils import create_access_token, decode_access_token
from database.firestore import db
from core.config import settings

router = APIRouter(tags=["Auth"])
auth_scheme = HTTPBearer()

FB_AUTH_URL = "https://www.facebook.com/v17.0/dialog/oauth"
FB_TOKEN_URL = "https://graph.facebook.com/v17.0/oauth/access_token"
FB_ME_URL = "https://graph.facebook.com/me?fields=id,name,email,picture"
FB_LONG_LIVED_URL = "https://graph.facebook.com/v17.0/oauth/access_token"
FB_ACCOUNTS_URL = "https://graph.facebook.com/v17.0/me/accounts"
IG_BUSINESS_URL = "https://graph.facebook.com/v17.0/{page_id}?fields=instagram_business_account&access_token={token}"


# ---------------------------------------------------------
# 🔥 FIREBASE LOGIN (Email/Password users)
# ---------------------------------------------------------
class FirebaseLogin(BaseModel):
    user_id: str
    email: str
    name: str = ""
    photo_url: str | None = None


@router.post("/firebase-login")
def firebase_login(data: FirebaseLogin):
    if not data.user_id:
        raise HTTPException(400, "Missing user_id")
    if not data.email:
        raise HTTPException(400, "Missing email")

    try:
        user_ref = db.collection("users").document(data.user_id)
        snap = user_ref.get()

        now = datetime.utcnow().isoformat()

        if not snap.exists:
            user_ref.set(
                {
                    "user_id": data.user_id,
                    "email": data.email,
                    "name": data.name,
                    "photo_url": data.photo_url,
                    "created_at": now,
                    "last_login": now,
                },
                merge=True,
            )
        else:
            user_ref.update(
                {
                    "name": data.name,
                    "photo_url": data.photo_url,
                    "last_login": now,
                }
            )

        token = create_access_token({"uid": data.user_id})
        return {
            "success": True,
            "token": token,
            "user": {
                "user_id": data.user_id,
                "email": data.email,
                "name": data.name,
                "photo_url": data.photo_url,
            },
        }

    except Exception as e:
        raise HTTPException(500, f"Login failed: {e}")


# ---------------------------------------------------------
# 🔵 FACEBOOK OAUTH LOGIN FLOW
# ---------------------------------------------------------
@router.get("/facebook/login")
def facebook_login(token: str | None = None):
    """
    state হিসেবে current JWT পাঠাই যাতে callback এ Firebase user identify করা যায়
    """
    if not settings.FB_APP_ID or not settings.FB_REDIRECT_URI:
        raise HTTPException(500, "FB_APP_ID / FB_REDIRECT_URI missing in env")

    params = {
        "client_id": settings.FB_APP_ID,
        "redirect_uri": settings.FB_REDIRECT_URI,
        "scope": settings.FB_SCOPE,
        "response_type": "code",
        "locale": "en_US",
    }

    if token:
        params["state"] = token

    url = FB_AUTH_URL + "?" + urllib.parse.urlencode(params)
    return RedirectResponse(url)


@router.get("/facebook/callback")
def facebook_callback(code: str, state: str | None = None):
    """
    Facebook callback:
    - code -> short-lived token
    - short-lived -> long-lived token
    - /me + /me/accounts (one page) -> page_id + page_access_token
    - user doc এ save (merge=True)
    - frontend এ redirect (token সহ)
    """

    if not settings.FB_APP_ID or not settings.FB_APP_SECRET or not settings.FB_REDIRECT_URI:
        raise HTTPException(500, "FB_APP_ID / FB_APP_SECRET / FB_REDIRECT_URI missing in env")

    # 1) Exchange code -> short-lived access token
    token_res = requests.get(
        FB_TOKEN_URL,
        params={
            "client_id": settings.FB_APP_ID,
            "client_secret": settings.FB_APP_SECRET,
            "redirect_uri": settings.FB_REDIRECT_URI,
            "code": code,
        },
        timeout=20,
    ).json()

    if "access_token" not in token_res:
        raise HTTPException(400, f"OAuth failed (token): {token_res}")

    short_token = token_res["access_token"]

    # 2) Exchange short-lived -> long-lived token
    ll_res = requests.get(
        FB_LONG_LIVED_URL,
        params={
            "grant_type": "fb_exchange_token",
            "client_id": settings.FB_APP_ID,
            "client_secret": settings.FB_APP_SECRET,
            "fb_exchange_token": short_token,
        },
        timeout=20,
    ).json()

    fb_token = ll_res.get("access_token") or short_token  # fallback safe

    # 3) Fetch FB profile
    profile = requests.get(FB_ME_URL, params={"access_token": fb_token}, timeout=20).json()
    fb_id = profile.get("id")
    if not fb_id:
        raise HTTPException(400, f"Failed to load Facebook profile: {profile}")

    fb_email = profile.get("email", f"{fb_id}@facebook.com")
    fb_name = profile.get("name", "")
    fb_photo_url = profile.get("picture", {}).get("data", {}).get("url")

    # 4) ✅ CRITICAL: state = logged-in user's sm_token (JWT)
    #    Facebook MUST link to EXISTING Firebase account — never create a ghost account
    user_id = None
    if state:
        try:
            from jose import jwt as jose_jwt
            payload = jose_jwt.decode(
                state,
                settings.JWT_SECRET_KEY,
                algorithms=[settings.JWT_ALGORITHM],
                options={"verify_exp": False},  # allow slightly expired tokens during OAuth flow
            )
            user_id = payload.get("uid")
            print(f"[OK] Facebook linking to existing Firebase user: {user_id}")
        except Exception as e:
            print(f"[WARN] State JWT decode failed: {e}")
            user_id = None

    if not user_id:
        # ❌ No valid session — return error page instead of creating ghost account
        from fastapi.responses import HTMLResponse
        error_html = """<!DOCTYPE html><html>
        <head><title>Session Expired</title>
        <style>
            body{font-family:sans-serif;display:flex;justify-content:center;align-items:center;
                 min-height:100vh;background:#fef2f2;margin:0}
            .card{background:white;padding:36px 24px;border-radius:20px;
                  box-shadow:0 10px 25px rgba(0,0,0,.1);max-width:380px;text-align:center}
            h1{color:#dc2626;font-size:20px;margin-bottom:8px}
            p{color:#6b7280;font-size:14px;line-height:1.6;margin-bottom:16px}
            a{display:inline-block;background:#4f46e5;color:white;padding:10px 24px;
              border-radius:8px;text-decoration:none;font-weight:600}
        </style></head>
        <body><div class="card">
            <div style="font-size:48px">⚠️</div>
            <h1>Session Expired</h1>
            <p>আপনার login session শেষ হয়ে গেছে।<br>
               Web App-এ আবার login করে<br>Settings থেকে Facebook connect করুন।</p>
            <a href="http://localhost:5173">← Web App-এ ফিরে যান</a>
        </div></body></html>"""
        return HTMLResponse(content=error_html, status_code=200)

    # 5) Fetch ALL pages and auto-detect Instagram Business Account
    pages_res = requests.get(
        FB_ACCOUNTS_URL,
        params={"access_token": fb_token, "fields": "id,name,access_token,instagram_business_account"},
        timeout=20,
    ).json()

    pages = pages_res.get("data") or []

    page_id    = None
    page_token = None
    ig_business_id = None

    # Iterate all pages — find the one with Instagram Business linked
    for page in pages:
        pid   = page.get("id")
        ptoken = page.get("access_token")

        # Check if this page already has instagram_business_account returned
        ig_from_page = page.get("instagram_business_account", {})
        ig_id = ig_from_page.get("id") if ig_from_page else None

        if not ig_id and pid and ptoken:
            # Fallback: explicit API call for this page
            try:
                ig_res = requests.get(
                    f"https://graph.facebook.com/v17.0/{pid}",
                    params={
                        "fields": "instagram_business_account",
                        "access_token": ptoken,
                    },
                    timeout=20,
                ).json()
                ig_account = ig_res.get("instagram_business_account") or {}
                ig_id = ig_account.get("id")
                if ig_id:
                    print(f"📸 Instagram Business found via explicit call: {ig_id} (page {pid})")
                else:
                    print(f"⚠️  Page {pid}: no Instagram Business account linked. Response: {ig_res}")
            except Exception as ig_err:
                print(f"Instagram detection error for page {pid}: {ig_err}")

        # Use the first page that has Instagram, or just the first page as fallback
        if page_id is None:
            page_id    = pid
            page_token = ptoken

        if ig_id and not ig_business_id:
            ig_business_id = ig_id
            page_id    = pid     # prefer the page that has Instagram
            page_token = ptoken
            break                # found — stop searching

    # 7) Save into Firestore (merge)
    now = datetime.utcnow().isoformat()
    save_data = {
        "facebook_user_id": fb_id,
        "facebook_email": fb_email,
        "facebook_name": fb_name,
        "facebook_photo_url": fb_photo_url,

        # ✅ long-lived user token
        "facebook_access_token": fb_token,

        "last_login": now,
    }

    # ✅ Page info (if available)
    if page_id and page_token:
        save_data["facebook_page_id"] = page_id
        save_data["facebook_page_access_token"] = page_token

    # ✅ Instagram Business Account (auto-detected from FB Page)
    if ig_business_id:
        save_data["instagram_business_id"] = ig_business_id
        save_data["instagram_access_token"] = page_token  # same as page token

    db.collection("users").document(user_id).set(save_data, merge=True)

    # 8) Always create fresh JWT token (state token may be expired)
    jwt_token = create_access_token({"uid": user_id})

    # ✅ Web redirect: sends user back to the web app settings page
    from fastapi.responses import RedirectResponse, HTMLResponse
    web_redirect = f"http://localhost:5173/settings?token={jwt_token}&connected=facebook"

    # HTML page that auto-redirects to the web app
    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <title>Facebook Connected!</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
               display: flex; justify-content: center; align-items: center;
               min-height: 100vh; margin: 0; background: #f3f4f6; text-align: center; padding: 20px; }}
        .card {{ background: white; padding: 36px 24px; border-radius: 20px;
                  box-shadow: 0 10px 25px rgba(0,0,0,0.1); max-width: 380px; width: 100%; }}
        .icon {{ font-size: 54px; margin-bottom: 12px; }}
        h1 {{ color: #16a34a; font-size: 22px; margin-bottom: 8px; }}
        p {{ color: #4b5563; font-size: 15px; line-height: 1.5; margin-bottom: 20px; }}
        .btn {{ display: inline-block; background: #4f46e5; color: white; padding: 12px 28px;
                border-radius: 10px; text-decoration: none; font-weight: 600; font-size: 16px; }}
    </style>
    <script>
        // Auto-redirect to web app
        setTimeout(function() {{
            window.location.href = "{web_redirect}";
        }}, 800);
    </script>
    </head>
    <body>
    <div class="card">
        <div class="icon">🎉</div>
        <h1>Facebook Connected!</h1>
        <p>আপনার Facebook Account সফলভাবে যুক্ত হয়েছে।<br>Web App-এ redirect হচ্ছে...</p>
        <a href="{web_redirect}" class="btn">🌐 Web App-এ ফিরে যান</a>
    </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html)


# ---------------------------------------------------------
# 3️⃣ FETCH USER'S FACEBOOK PAGES (optional)
# ---------------------------------------------------------
@router.get("/facebook/pages")
def facebook_get_pages(user_id: str = Query(...)):
    user_doc = db.collection("users").document(user_id).get()
    if not user_doc.exists:
        raise HTTPException(404, "User not found")

    fb_token = (user_doc.to_dict() or {}).get("facebook_access_token")
    if not fb_token:
        raise HTTPException(400, "No Facebook token found")

    res = requests.get(
        FB_ACCOUNTS_URL,
        params={"access_token": fb_token},
        timeout=20,
    ).json()

    if "data" not in res:
        raise HTTPException(400, f"Failed to fetch pages: {res}")

    pages = [
        {
            "page_id": p.get("id"),
            "name": p.get("name"),
            "category": p.get("category"),
            "page_access_token": p.get("access_token"),
        }
        for p in res["data"]
    ]
    return {"success": True, "pages": pages}


# ---------------------------------------------------------
# 4️⃣ SAVE SELECTED FACEBOOK PAGE (manual override)
# ---------------------------------------------------------
@router.post("/facebook/select-page")
def facebook_select_page(user_id: str, page_id: str, page_access_token: str):
    try:
        db.collection("users").document(user_id).set(
            {
                "facebook_page_id": page_id,
                "facebook_page_access_token": page_access_token,
            },
            merge=True,
        )
        return {"success": True, "message": "Facebook page saved!", "page_id": page_id}
    except Exception as e:
        raise HTTPException(500, f"Failed to save page: {e}")


# ---------------------------------------------------------
# 🆕 5️⃣ GET CURRENT USER INFO
# ---------------------------------------------------------
@router.get("/me")
def get_me(credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)):
    token = credentials.credentials
    payload = decode_access_token(token)

    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(401, "Invalid token")

    user_doc = db.collection("users").document(user_id).get()
    if not user_doc.exists:
        raise HTTPException(404, "User not found")

    return user_doc.to_dict()


# ---------------------------------------------------------
# ✅ DEBUG: Verify page token works
# ---------------------------------------------------------
@router.get("/facebook/debug-page")
def facebook_debug_page(credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)):
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(401, "Invalid token")

    user_doc = db.collection("users").document(user_id).get()
    if not user_doc.exists:
        raise HTTPException(404, "User not found")

    u = user_doc.to_dict() or {}
    page_id = u.get("facebook_page_id")
    page_token = u.get("facebook_page_access_token")

    if not page_id or not page_token:
        raise HTTPException(400, "Missing facebook_page_id or facebook_page_access_token in Firestore")

    url = f"https://graph.facebook.com/v17.0/{page_id}"
    res = requests.get(
        url,
        params={"fields": "id,name", "access_token": page_token},
        timeout=20,
    )

    return {"ok": res.ok, "status_code": res.status_code, "graph_response": res.json()}
