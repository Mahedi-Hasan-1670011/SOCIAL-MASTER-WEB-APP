# backend/api/linkedin_auth.py

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import requests
import urllib.parse
from datetime import datetime

from core.config import settings
from core.token_utils import decode_access_token, create_access_token
from database.firestore import db

router = APIRouter(prefix="/linkedin", tags=["LinkedIn Auth"])
auth_scheme = HTTPBearer()

LI_AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
LI_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
LI_PROFILE_URL = "https://api.linkedin.com/v2/userinfo"
LI_REDIRECT_URI = "http://localhost:8000/api/auth/linkedin/callback"


# ---------------------------------------------------------
# 🔵 STEP 1: LinkedIn OAuth Login
# ---------------------------------------------------------
@router.get("/login")
def linkedin_login(token: str | None = None):
    if not settings.LINKEDIN_CLIENT_ID:
        raise HTTPException(500, "LINKEDIN_CLIENT_ID missing in .env")

    params = {
        "response_type": "code",
        "client_id": settings.LINKEDIN_CLIENT_ID,
        "redirect_uri": LI_REDIRECT_URI,
        "scope": "openid profile email w_member_social",
    }

    if token:
        params["state"] = token

    url = LI_AUTH_URL + "?" + urllib.parse.urlencode(params)
    return RedirectResponse(url)


# ---------------------------------------------------------
# 🔵 STEP 2: LinkedIn OAuth Callback
# ---------------------------------------------------------
@router.get("/callback")
def linkedin_callback(code: str, state: str | None = None):
    if not settings.LINKEDIN_CLIENT_ID or not settings.LINKEDIN_CLIENT_SECRET:
        raise HTTPException(500, "LinkedIn credentials missing in .env")

    # 1) Exchange code -> access token
    token_res = requests.post(
        LI_TOKEN_URL,
        data={
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": LI_REDIRECT_URI,
            "client_id": settings.LINKEDIN_CLIENT_ID,
            "client_secret": settings.LINKEDIN_CLIENT_SECRET,
        },
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        timeout=20,
    ).json()

    if "access_token" not in token_res:
        raise HTTPException(400, f"LinkedIn OAuth failed: {token_res}")

    li_token = token_res["access_token"]

    # 2) Fetch LinkedIn profile (OpenID Connect userinfo)
    profile = requests.get(
        LI_PROFILE_URL,
        headers={"Authorization": f"Bearer {li_token}"},
        timeout=20,
    ).json()

    li_sub = profile.get("sub")  # LinkedIn member URN ID
    li_name = profile.get("name", "")
    li_email = profile.get("email", "")

    if not li_sub:
        raise HTTPException(400, f"Failed to get LinkedIn profile: {profile}")

    author_urn = f"urn:li:person:{li_sub}"
    print(f"💼 LinkedIn connected: {li_name} ({li_email}) — URN: {author_urn}")

    # 3) Identify Firebase user from state (JWT)
    user_id = None
    if state:
        try:
            payload = decode_access_token(state)
            user_id = payload.get("uid")
        except Exception:
            user_id = None

    if not user_id:
        user_id = li_sub  # fallback

    # 4) Save to Firestore
    now = datetime.utcnow().isoformat()
    db.collection("users").document(user_id).set(
        {
            "linkedin_access_token": li_token,
            "linkedin_author_urn": author_urn,
            "linkedin_name": li_name,
            "linkedin_email": li_email,
            "linkedin_connected_at": now,
        },
        merge=True,
    )

    # 5) Redirect to web app frontend
    jwt_token = create_access_token({"uid": user_id})
    return RedirectResponse(f"http://localhost:5173/settings?token={jwt_token}&connected=linkedin")
