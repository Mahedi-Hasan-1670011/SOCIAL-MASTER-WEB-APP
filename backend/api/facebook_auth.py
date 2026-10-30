# backend/api/facebook_auth.py

from fastapi import APIRouter
from core.config import settings
import urllib.parse

router = APIRouter(prefix="/auth/facebook", tags=["Facebook Auth"])


# ------------------------------------------------
# STEP 1: Generate Facebook Login URL
# ------------------------------------------------
@router.get("/login-url")
def facebook_login_url():

    params = {
        "client_id": settings.FB_APP_ID,
        "redirect_uri": settings.FB_REDIRECT_URI,
        "scope": settings.FB_SCOPE,
        "response_type": "code"
    }

    url = "https://www.facebook.com/v18.0/dialog/oauth?" + urllib.parse.urlencode(params)

    return {
        "success": True,
        "login_url": url
    }
