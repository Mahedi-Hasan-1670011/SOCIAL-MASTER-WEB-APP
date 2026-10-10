from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


# ----------------------------------------------------
# 👤 User Model
# ----------------------------------------------------
class User(BaseModel):
    uid: str
    name: str
    email: str
    photo_url: Optional[str] = None
    created_at: Optional[str] = None


# ----------------------------------------------------
# 📝 Scheduled Post (For Celery scheduled tasks)
# ----------------------------------------------------
class ScheduledPost(BaseModel):
    id: Optional[str] = None
    user_id: str
    content: str
    platforms: List[str]
    media_name: Optional[str] = None

    # Firestore stores Timestamp or string — keep flexible
    scheduled_for: str

    status: str = "scheduled"
    created_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat()
    )


# ----------------------------------------------------
# 📢 Published Post Logs
# ----------------------------------------------------
class PublishedPost(BaseModel):
    id: Optional[str] = None
    user_id: str
    platform: str
    content: str
    published_at: str

    likes: int = 0
    comments: int = 0
    shares: int = 0

    status: str = "published"


# ----------------------------------------------------
# 🔗 Connected Social Account
# ----------------------------------------------------
class SocialAccount(BaseModel):
    platform: str                   # twitter / facebook / instagram / linkedin
    handle: str                     # @username or page name
    access_token: str
    refresh_token: Optional[str] = None
    expires_in: Optional[int] = None
    status: str = "active"
