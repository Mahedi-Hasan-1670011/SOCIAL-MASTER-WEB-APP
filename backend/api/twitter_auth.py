# backend/api/twitter_auth.py

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import RedirectResponse
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import requests
import urllib.parse
import hashlib
import base64
import os
from datetime import datetime

from core.config import settings
from core.token_utils import decode_access_token, create_access_token
from database.firestore import db

router = APIRouter(prefix="/twitter", tags=["Twitter Auth"])
auth_scheme = HTTPBearer()

TW_AUTH_URL = "https://twitter.com/i/oauth2/authorize"
TW_TOKEN_URL = "https://api.twitter.com/2/oauth2/token"
TW_ME_URL = "https://api.twitter.com/2/users/me"
TW_REDIRECT_URI = "http://localhost:8000/api/auth/twitter/callback"

# Store PKCE verifiers temporarily (in production use Redis)
_pkce_store = {}


def _generate_pkce():
    """Generate PKCE code_verifier and code_challenge for OAuth 2.0"""
    verifier = base64.urlsafe_b64encode(os.urandom(32)).rstrip(b"=").decode("ascii")
    challenge = base64.urlsafe_b64encode(
        hashlib.sha256(verifier.encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")
    return verifier, challenge


# ---------------------------------------------------------
# 🐦 STEP 1: Twitter OAuth 2.0 Login (PKCE)
# ---------------------------------------------------------
@router.get("/login")
def twitter_login(token: str | None = None):
    if not settings.TWITTER_API_KEY:
        raise HTTPException(500, "TWITTER_API_KEY missing in .env")

    verifier, challenge = _generate_pkce()

    # Use JWT token as state key
    state_key = token or os.urandom(16).hex()
    _pkce_store[state_key] = verifier

    params = {
        "response_type": "code",
        "client_id": settings.TWITTER_API_KEY,
        "redirect_uri": TW_REDIRECT_URI,
        "scope": "tweet.read tweet.write users.read offline.access",
        "state": state_key,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }

    url = TW_AUTH_URL + "?" + urllib.parse.urlencode(params)
    return RedirectResponse(url)


# ---------------------------------------------------------
# 🐦 STEP 2: Twitter OAuth 2.0 Callback
# ---------------------------------------------------------
@router.get("/callback")
def twitter_callback(code: str, state: str | None = None):
    if not settings.TWITTER_API_KEY or not settings.TWITTER_API_SECRET:
        raise HTTPException(500, "Twitter credentials missing in .env")

    # Retrieve PKCE verifier
    verifier = _pkce_store.pop(state, None) if state else None
    if not verifier:
        raise HTTPException(400, "PKCE verifier not found. Please try login again.")

    # 1) Exchange code -> access token
    auth_header = base64.b64encode(
        f"{settings.TWITTER_API_KEY}:{settings.TWITTER_API_SECRET}".encode()
    ).decode()

    token_res = requests.post(
        TW_TOKEN_URL,
        data={
            "code": code,
            "grant_type": "authorization_code",
            "redirect_uri": TW_REDIRECT_URI,
            "code_verifier": verifier,
        },
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "Authorization": f"Basic {auth_header}",
        },
        timeout=20,
    ).json()

    if "access_token" not in token_res:
        raise HTTPException(400, f"Twitter OAuth failed: {token_res}")

    tw_token = token_res["access_token"]
    tw_refresh = token_res.get("refresh_token")

    # 2) Fetch Twitter profile
    profile = requests.get(
        TW_ME_URL,
        headers={"Authorization": f"Bearer {tw_token}"},
        timeout=20,
    ).json()

    tw_data = profile.get("data", {})
    tw_id = tw_data.get("id")
    tw_username = tw_data.get("username", "")
    tw_name = tw_data.get("name", "")

    if not tw_id:
        raise HTTPException(400, f"Failed to get Twitter profile: {profile}")

    print(f"🐦 Twitter connected: @{tw_username} ({tw_name})")

    # 3) Identify Firebase user from state (JWT)
    user_id = None
    if state:
        try:
            payload = decode_access_token(state)
            user_id = payload.get("uid")
        except Exception:
            user_id = None

    if not user_id:
        user_id = tw_id  # fallback

    # 4) Save to Firestore
    now = datetime.utcnow().isoformat()
    db.collection("users").document(user_id).set(
        {
            "twitter_access_token": tw_token,
            "twitter_refresh_token": tw_refresh,
            "twitter_user_id": tw_id,
            "twitter_username": tw_username,
            "twitter_name": tw_name,
            "twitter_connected_at": now,
        },
        merge=True,
    )

    # 5) Redirect to web app frontend
    jwt_token = create_access_token({"uid": user_id})
    return RedirectResponse(f"http://localhost:5173/settings?token={jwt_token}&connected=twitter")
