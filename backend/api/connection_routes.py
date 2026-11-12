from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from google.cloud import firestore  # ✅ Needed for DELETE_FIELD
from database.firestore import db
from core.token_utils import decode_access_token
import requests

router = APIRouter(tags=["Connections"])

auth_scheme = HTTPBearer()


# ---------------------- DETECT & SAVE FACEBOOK PAGE ----------------------
@router.post("/facebook/detect-page")
def facebook_detect_page(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    """
    Re-fetches /me/accounts with stored token and saves the first page found.
    Use when Facebook is connected but facebook_page shows Not Connected.
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_doc = db.collection("users").document(user_id).get()
    if not user_doc.exists:
        raise HTTPException(status_code=404, detail="User not found")

    data = user_doc.to_dict() or {}
    fb_token = data.get("facebook_access_token") or data.get("facebook_page_access_token")

    if not fb_token:
        raise HTTPException(status_code=400, detail="Facebook not connected. Connect Facebook first.")

    # Call /me/accounts to get pages
    try:
        pages_res = requests.get(
            "https://graph.facebook.com/v17.0/me/accounts",
            params={
                "access_token": fb_token,
                "fields": "id,name,access_token,instagram_business_account,connected_instagram_account"
            },
            timeout=20,
        ).json()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Facebook API call failed: {e}")

    pages = pages_res.get("data") or []

    if not pages:
        return {
            "success": False,
            "message": "❌ কোনো Facebook Page পাওয়া যায়নি। নিশ্চিত করো: ১) Facebook Page আছে, ২) Settings → Facebook → Disconnect → আবার Connect করো।",
            "api_response": pages_res,
            "debug": {
                "token_preview": fb_token[:20] + "..." if fb_token else None,
                "user_id": user_id,
            }
        }

    # Save the first page (prefer one with Instagram)
    page_id = None
    page_token = None
    ig_business_id = None
    ig_username = None

    for page in pages:
        pid = page.get("id")
        ptoken = page.get("access_token")
        ig_obj = page.get("instagram_business_account") or page.get("connected_instagram_account") or {}
        ig_id = ig_obj.get("id")

        if page_id is None:
            page_id = pid
            page_token = ptoken

        if ig_id and not ig_business_id:
            ig_business_id = ig_id
            page_id = pid
            page_token = ptoken
            break

    # Fetch IG username if found
    if ig_business_id and page_token:
        try:
            uname = requests.get(
                f"https://graph.facebook.com/v17.0/{ig_business_id}",
                params={"fields": "id,username", "access_token": page_token},
                timeout=15,
            ).json()
            ig_username = uname.get("username", "")
        except Exception:
            pass

    # Save to Firestore
    update_data = {
        "facebook_page_id": page_id,
        "facebook_page_access_token": page_token or fb_token,
    }
    if ig_business_id:
        update_data["instagram_business_id"] = ig_business_id
        update_data["instagram_access_token"] = page_token or fb_token
        if ig_username:
            update_data["instagram_username"] = ig_username

    db.collection("users").document(user_id).update(update_data)

    return {
        "success": True,
        "message": f"✅ Facebook Page সংযুক্ত হয়েছে! Page ID: {page_id}",
        "page_id": page_id,
        "instagram_found": bool(ig_business_id),
        "instagram_username": ig_username,
        "total_pages": len(pages),
    }


# ---------------------- DEBUG INSTAGRAM ----------------------
@router.get("/debug/instagram")
def debug_instagram(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    """Debug: returns raw Facebook API responses to diagnose Instagram detection."""
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_doc = db.collection("users").document(user_id).get()
    data = user_doc.to_dict() or {}

    fb_token   = data.get("facebook_access_token") or data.get("facebook_page_access_token")
    page_id    = data.get("facebook_page_id")
    page_token = data.get("facebook_page_access_token") or fb_token

    result = {
        "stored": {
            "facebook_page_id": page_id,
            "has_facebook_token": bool(data.get("facebook_access_token")),
            "has_page_token":     bool(data.get("facebook_page_access_token")),
            "instagram_business_id": data.get("instagram_business_id"),
            "instagram_username":    data.get("instagram_username"),
        },
        "api": {}
    }

    if not fb_token:
        result["api"]["error"] = "No Facebook token stored"
        return result

    try:
        result["api"]["me"] = requests.get(
            "https://graph.facebook.com/v17.0/me",
            params={"access_token": fb_token, "fields": "id,name,permissions"},
            timeout=15
        ).json()
    except Exception as e:
        result["api"]["me_error"] = str(e)

    try:
        result["api"]["instagram_accounts"] = requests.get(
            "https://graph.facebook.com/v17.0/me/instagram_accounts",
            params={"access_token": fb_token, "fields": "id,username,name"},
            timeout=15
        ).json()
    except Exception as e:
        result["api"]["instagram_accounts_error"] = str(e)

    try:
        result["api"]["pages"] = requests.get(
            "https://graph.facebook.com/v17.0/me/accounts",
            params={
                "access_token": fb_token,
                "fields": "id,name,instagram_business_account,connected_instagram_account"
            },
            timeout=15
        ).json()
    except Exception as e:
        result["api"]["pages_error"] = str(e)

    if page_id and page_token:
        try:
            result["api"]["page_detail"] = requests.get(
                f"https://graph.facebook.com/v17.0/{page_id}",
                params={
                    "access_token": page_token,
                    "fields": "id,name,instagram_business_account,connected_instagram_account"
                },
                timeout=15
            ).json()
        except Exception as e:
            result["api"]["page_detail_error"] = str(e)

    return result


# ---------------------- MANUAL INSTAGRAM TOKEN SAVE ----------------------
@router.post("/instagram/manual-connect")
def instagram_manual_connect(
    instagram_user_id: str = Query(..., description="Instagram Business Account User ID"),
    instagram_token:   str = Query(..., description="Instagram access token from Developer Console"),
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    """
    Manually save Instagram token (from Developer Console test token).
    Use when automatic detection fails due to Meta Business Account restriction.
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Verify the token works by calling Instagram API
    try:
        verify = requests.get(
            f"https://graph.facebook.com/v17.0/{instagram_user_id}",
            params={"fields": "id,username,name", "access_token": instagram_token},
            timeout=15
        ).json()
        if "error" in verify:
            raise HTTPException(status_code=400, detail=f"Invalid Instagram token: {verify['error'].get('message')}")
        ig_username = verify.get("username", "")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Token verification failed: {e}")

    # Save to Firestore
    db.collection("users").document(user_id).update({
        "instagram_business_id":  instagram_user_id,
        "instagram_access_token": instagram_token,
        "instagram_username":     ig_username,
    })

    return {
        "success":  True,
        "instagram": True,
        "username": ig_username,
        "message":  f"✅ Instagram @{ig_username} connected successfully!",
    }


# ---------------------- RE-DETECT INSTAGRAM ----------------------
@router.post("/instagram/redetect")
def instagram_redetect(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    """
    Re-runs Instagram detection using stored Facebook token.
    Tries multiple API fields: instagram_business_account, connected_instagram_account, /me/instagram_accounts
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_doc = db.collection("users").document(user_id).get()
    if not user_doc.exists:
        raise HTTPException(status_code=404, detail="User not found")

    data = user_doc.to_dict() or {}
    fb_token   = data.get("facebook_access_token") or data.get("facebook_page_access_token")
    page_id    = data.get("facebook_page_id")
    page_token = data.get("facebook_page_access_token") or fb_token

    if not fb_token:
        raise HTTPException(status_code=400, detail="Facebook not connected. Connect Facebook first.")

    ig_business_id = None
    ig_username    = None
    found_page_id    = page_id
    found_page_token = page_token

    # ── Method 1: /me/instagram_accounts (user-level)
    try:
        ig_accounts_res = requests.get(
            "https://graph.facebook.com/v17.0/me/instagram_accounts",
            params={"access_token": fb_token, "fields": "id,username,name"},
            timeout=20,
        ).json()
        ig_list = ig_accounts_res.get("data") or []
        if ig_list:
            ig_business_id = ig_list[0].get("id")
            ig_username    = ig_list[0].get("username", "")
            print(f"📸 IG via /me/instagram_accounts: {ig_business_id} @{ig_username}")
    except Exception as e:
        print(f"Method 1 error: {e}")

    # ── Method 2: /me/accounts with both instagram fields
    if not ig_business_id:
        try:
            pages_res = requests.get(
                "https://graph.facebook.com/v17.0/me/accounts",
                params={
                    "access_token": fb_token,
                    "fields": "id,name,access_token,instagram_business_account,connected_instagram_account"
                },
                timeout=20,
            ).json()
            for p in (pages_res.get("data") or []):
                pid    = p.get("id")
                ptoken = p.get("access_token")
                # Try instagram_business_account first, then connected_instagram_account
                ig_obj = p.get("instagram_business_account") or p.get("connected_instagram_account") or {}
                ig_id  = ig_obj.get("id")
                if ig_id:
                    ig_business_id   = ig_id
                    found_page_id    = pid
                    found_page_token = ptoken
                    print(f"📸 IG via /me/accounts pages: {ig_id}")
                    break
                # fallback: explicit call per page
                if pid and ptoken:
                    try:
                        pg_res = requests.get(
                            f"https://graph.facebook.com/v17.0/{pid}",
                            params={
                                "fields": "instagram_business_account,connected_instagram_account",
                                "access_token": ptoken,
                            },
                            timeout=15,
                        ).json()
                        ig_obj2 = pg_res.get("instagram_business_account") or pg_res.get("connected_instagram_account") or {}
                        ig_id2  = ig_obj2.get("id")
                        if ig_id2:
                            ig_business_id   = ig_id2
                            found_page_id    = pid
                            found_page_token = ptoken
                            print(f"📸 IG via explicit page call: {ig_id2}")
                            break
                    except Exception as pe:
                        print(f"Explicit page call error: {pe}")
        except Exception as e:
            print(f"Method 2 error: {e}")

    # ── Fetch username if not found yet
    if ig_business_id and not ig_username:
        try:
            uname_res = requests.get(
                f"https://graph.facebook.com/v17.0/{ig_business_id}",
                params={"fields": "id,username,name", "access_token": found_page_token or fb_token},
                timeout=15,
            ).json()
            ig_username = uname_res.get("username", "")
        except Exception:
            pass

    if ig_business_id:
        db.collection("users").document(user_id).update({
            "instagram_business_id":      ig_business_id,
            "instagram_access_token":     found_page_token or fb_token,
            "instagram_username":         ig_username or "",
            "facebook_page_id":           found_page_id,
            "facebook_page_access_token": found_page_token or fb_token,
        })
        return {
            "success":      True,
            "instagram":    True,
            "instagram_id": ig_business_id,
            "username":     ig_username,
            "message":      f"✅ Instagram @{ig_username} connected!",
        }
    else:
        return {
            "success":   False,
            "instagram": False,
            "message":   "❌ Instagram Business/Creator account পাওয়া যায়নি। নিশ্চিত করো: ১) Instagram Business/Creator account আছে, ২) Facebook Page-এর সাথে link করা আছে।",
        }


# ---------------------- USER CONNECTION STATUS ----------------------
@router.get("/user/connections")
def get_user_connections(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    """
    Returns which social accounts the authenticated user connected.
    """

    # Extract JWT
    token = credentials.credentials
    payload = decode_access_token(token)

    user_id = payload.get("uid")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Load Firestore user
    user_doc = db.collection("users").document(user_id).get()

    if not user_doc.exists:
        raise HTTPException(status_code=404, detail="User not found")

    data = user_doc.to_dict()

    return {
        "facebook":      bool(data.get("facebook_access_token") or data.get("facebook_page_access_token")),
        "facebook_page": bool(data.get("facebook_page_id")),
        # ✅ Instagram via FB page also stores instagram_business_id — check both
        "instagram":     bool(data.get("instagram_access_token") or data.get("instagram_business_id")),
        "twitter":       bool(data.get("twitter_access_token")),
        "linkedin":      bool(data.get("linkedin_access_token")),
    }


# ---------------------------------------------------------
# 🔴 FACEBOOK DISCONNECT — Remove ALL Facebook Data
# ---------------------------------------------------------
@router.post("/facebook/disconnect")
def facebook_disconnect(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    """
    Removes all stored Facebook tokens → user becomes disconnected.
    """

    # Decode JWT
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    try:
        user_ref = db.collection("users").document(user_id)

        # Remove all Facebook related fields
        user_ref.update({
            "facebook_access_token": firestore.DELETE_FIELD,
            "facebook_page_id": firestore.DELETE_FIELD,
            "facebook_page_access_token": firestore.DELETE_FIELD,
        })

        return {
            "success": True,
            "message": "Facebook disconnected successfully",
            "facebook": False,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to disconnect Facebook: {e}")


# ---------------------------------------------------------
# 🟣 INSTAGRAM DISCONNECT — Remove Instagram Data
# ---------------------------------------------------------
@router.post("/instagram/disconnect")
def instagram_disconnect(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    try:
        user_ref = db.collection("users").document(user_id)
        user_ref.update({
            "instagram_business_id": firestore.DELETE_FIELD,
            "instagram_access_token": firestore.DELETE_FIELD,
        })

        return {
            "success": True,
            "message": "Instagram disconnected successfully",
            "instagram": False,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to disconnect Instagram: {e}")


# ---------------------------------------------------------
# 💼 LINKEDIN DISCONNECT — Remove LinkedIn Data
# ---------------------------------------------------------
@router.post("/linkedin/disconnect")
def linkedin_disconnect(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    try:
        user_ref = db.collection("users").document(user_id)
        user_ref.update({
            "linkedin_access_token": firestore.DELETE_FIELD,
            "linkedin_author_urn": firestore.DELETE_FIELD,
            "linkedin_name": firestore.DELETE_FIELD,
            "linkedin_email": firestore.DELETE_FIELD,
            "linkedin_connected_at": firestore.DELETE_FIELD,
        })

        return {
            "success": True,
            "message": "LinkedIn disconnected successfully",
            "linkedin": False,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to disconnect LinkedIn: {e}")


# ---------------------------------------------------------
# 🐦 TWITTER DISCONNECT — Remove Twitter Data
# ---------------------------------------------------------
@router.post("/twitter/disconnect")
def twitter_disconnect(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")

    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    try:
        user_ref = db.collection("users").document(user_id)
        user_ref.update({
            "twitter_access_token": firestore.DELETE_FIELD,
            "twitter_refresh_token": firestore.DELETE_FIELD,
            "twitter_user_id": firestore.DELETE_FIELD,
            "twitter_username": firestore.DELETE_FIELD,
            "twitter_name": firestore.DELETE_FIELD,
            "twitter_connected_at": firestore.DELETE_FIELD,
        })

        return {
            "success": True,
            "message": "Twitter disconnected successfully",
            "twitter": False,
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to disconnect Twitter: {e}")


# ---------------------------------------------------------
# 👤 PROFILE — GET safe user profile fields
# ---------------------------------------------------------
@router.get("/user/profile")
def get_user_profile(
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    """
    Returns only safe profile fields (no tokens).
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_doc = db.collection("users").document(user_id).get()
    if not user_doc.exists:
        raise HTTPException(status_code=404, detail="User not found")

    data = user_doc.to_dict() or {}

    return {
        "uid":          user_id,
        "name":         data.get("name", ""),
        "email":        data.get("email", ""),
        "phone":        data.get("phone", ""),
        "dateOfBirth":  data.get("dateOfBirth", data.get("date_of_birth", "")),
        "profilePicUrl": data.get("photo_url", data.get("profilePicUrl", "")),
    }


# ---------------------------------------------------------
# ✏️ PROFILE — UPDATE name / phone / dateOfBirth
# ---------------------------------------------------------
from pydantic import BaseModel
from typing import Optional

class ProfileUpdateModel(BaseModel):
    name:        Optional[str] = None
    phone:       Optional[str] = None
    dateOfBirth: Optional[str] = None
    profilePicUrl: Optional[str] = None


@router.put("/user/profile")
def update_user_profile(
    data: ProfileUpdateModel,
    credentials: HTTPAuthorizationCredentials = Depends(auth_scheme)
):
    """
    Update user profile fields — name, phone, dateOfBirth, profilePicUrl.
    """
    token = credentials.credentials
    payload = decode_access_token(token)
    user_id = payload.get("uid")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Only include fields that are actually provided
    update_fields = {}
    if data.name        is not None: update_fields["name"]         = data.name
    if data.phone       is not None: update_fields["phone"]        = data.phone
    if data.dateOfBirth is not None: update_fields["dateOfBirth"]  = data.dateOfBirth
    if data.profilePicUrl is not None: update_fields["photo_url"] = data.profilePicUrl

    if not update_fields:
        raise HTTPException(status_code=400, detail="No fields provided to update")

    try:
        db.collection("users").document(user_id).update(update_fields)
        return {"success": True, "message": "Profile updated successfully", "updated": list(update_fields.keys())}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to update profile: {e}")

