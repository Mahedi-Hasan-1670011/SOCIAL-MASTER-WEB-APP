# backend/core/config.py

from pydantic_settings import BaseSettings
from pydantic import Field

class Settings(BaseSettings):
    PROJECT_NAME: str = "SocialMaster Backend"
    VERSION: str = "1.0.0"

    # ------------ Firebase ------------
    FIREBASE_SERVICE_ACCOUNT_FILE: str = Field(
        default="serviceAccountKey.json",
        description="Path to Firebase Admin SDK JSON"
    )

    # ------------ JWT ------------
    JWT_SECRET_KEY: str = Field(
        default="CHANGE_ME_NOW_32_CHAR_MINIMUM_RANDOM",
        min_length=32
    )
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

    # ------------ Facebook ------------
    FACEBOOK_PAGE_ID: str | None = None
    FACEBOOK_ACCESS_TOKEN: str | None = None
     # ------------ FACEBOOK OAUTH (LOGIN) ------------
    FB_APP_ID: str | None = None
    FB_APP_SECRET: str | None = None
    FB_REDIRECT_URI: str | None = None
    FB_SCOPE: str = "public_profile,email,pages_manage_posts,pages_read_engagement,pages_show_list,pages_read_user_content,pages_manage_metadata,instagram_basic,instagram_manage_insights,instagram_content_publish,instagram_manage_comments"

    # ------------ Instagram ------------
    INSTAGRAM_BUSINESS_ID: str | None = None
    INSTAGRAM_ACCESS_TOKEN: str | None = None

    # ------------ Twitter ------------
    TWITTER_BEARER_TOKEN: str | None = None
    TWITTER_API_KEY: str | None = None
    TWITTER_API_SECRET: str | None = None
    TWITTER_ACCESS_TOKEN: str | None = None
    TWITTER_ACCESS_SECRET: str | None = None

    # ------------ LinkedIn ------------
    LINKEDIN_CLIENT_ID: str | None = None
    LINKEDIN_CLIENT_SECRET: str | None = None
    LINKEDIN_ACCESS_TOKEN: str | None = None
    LINKEDIN_AUTHOR_URN: str | None = None

    class Config:
        env_file = ".env"   # backend/.env
        extra = "ignore"

settings = Settings()
