# backend/database/firestore.py

import os
import firebase_admin
from firebase_admin import credentials, firestore
from fastapi import HTTPException

# ✅ Correct import (backend থেকে run করলে অবশ্যই এইভাবে হবে)
from core.config import settings


# ----------------------------------------------------
# 🔥 Initialize Firebase Admin SDK (Improved)
# ----------------------------------------------------
if not firebase_admin._apps:
    service_file = settings.FIREBASE_SERVICE_ACCOUNT_FILE

    if not os.path.exists(service_file):
        raise RuntimeError(
            f"❌ Firebase service account file not found: {service_file}"
        )

    cred = credentials.Certificate(service_file)
    firebase_admin.initialize_app(cred)

# Firestore client
db = firestore.client()


# ----------------------------------------------------
# 👤 Save User Profile
# ----------------------------------------------------
def save_user(uid: str, user_data: dict):
    try:
        db.collection("users").document(uid).set(user_data, merge=True)
        return True
    except Exception as e:
        raise HTTPException(500, f"Error saving user: {e}")


# ----------------------------------------------------
# 👤 Get User Profile
# ----------------------------------------------------
def get_user(uid: str):
    try:
        doc = db.collection("users").document(uid).get()
        return doc.to_dict() if doc.exists else None
    except Exception as e:
        raise HTTPException(500, f"Error reading user: {e}")


# ----------------------------------------------------
# 📝 Save Scheduled Post
# ----------------------------------------------------
def save_scheduled_post(uid: str, post_data: dict):
    try:
        ref = db.collection("scheduled_posts").document()

        post_data["id"] = ref.id
        post_data["user_id"] = uid
        post_data.setdefault("status", "scheduled")
        post_data.setdefault("created_at", firestore.SERVER_TIMESTAMP)

        ref.set(post_data)
        return post_data

    except Exception as e:
        raise HTTPException(500, f"Error saving scheduled post: {e}")


# ----------------------------------------------------
# 📅 Get All Scheduled Posts for a User
# ----------------------------------------------------
def get_scheduled_posts(uid: str):
    try:
        posts_ref = (
            db.collection("scheduled_posts")
            .where("user_id", "==", uid)
            .order_by("scheduled_for")
        )
        posts = posts_ref.stream()
        return [p.to_dict() for p in posts]

    except Exception as e:
        raise HTTPException(500, f"Error loading scheduled posts: {e}")
