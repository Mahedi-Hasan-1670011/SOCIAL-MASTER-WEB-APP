# backend/api/logs.py

from fastapi import APIRouter, Depends, HTTPException, Header
from firebase_admin import firestore
from database.firestore import db
from core.token_utils import decode_access_token

router = APIRouter(prefix="/logs", tags=["Logs"])

COLLECTION_LOGS = "post_logs"


def get_current_user(authorization: str = Header(...)) -> str:
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid token format")

    payload = decode_access_token(token)
    uid = payload.get("uid")
    if not uid:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    return uid


@router.get("/{post_id}")
def get_post_logs(post_id: str, user_id: str = Depends(get_current_user)):
    """
    Read logs from collection: post_logs
    Filter: post_id + user_id
    Order by: logged_at ASC
    """

    logs_ref = (
        db.collection(COLLECTION_LOGS)
        .where("post_id", "==", post_id)
        .where("user_id", "==", user_id)
        .order_by("logged_at", direction=firestore.Query.ASCENDING)
    )

    logs = []
    for d in logs_ref.stream():
        row = d.to_dict() or {}
        row["id"] = d.id
        logs.append(row)

    return {"success": True, "post_id": post_id, "logs": logs}
