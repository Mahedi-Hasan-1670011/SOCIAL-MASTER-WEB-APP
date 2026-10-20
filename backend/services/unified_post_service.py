# backend/services/unified_post_service.py

from typing import Dict, Any, List

from services.facebook import FacebookService
from services.twitter import TwitterService
from services.instagram import InstagramService
from services.linkedin import LinkedInService

facebook_service = FacebookService()
twitter_service = TwitterService()
instagram_service = InstagramService()
linkedin_service = LinkedInService()


def normalize_platforms(platforms: List[str]) -> List[str]:
    mapping = {
        "fb": "facebook",
        "facebook-page": "facebook",
        "facebook": "facebook",

        "ig": "instagram",
        "insta": "instagram",
        "instagram": "instagram",

        "tw": "twitter",
        "twitter": "twitter",

        "li": "linkedin",
        "linkedin": "linkedin",
    }

    return [mapping.get(p.strip().lower()) for p in platforms if mapping.get(p.strip().lower())]


def publish_to_platforms(
    platforms: List[str],
    content: str,
    media_bytes: bytes = None,
    user_tokens: dict = None,
) -> Dict[str, Any]:

    normalized = normalize_platforms(platforms)
    results = {}
    success_platforms = []

    for platform in normalized:
        try:

            # ---------------- FACEBOOK -----------------
            if platform == "facebook":
                page_id = (user_tokens or {}).get("facebook_page_id")
                token = (user_tokens or {}).get("facebook_token")

                if not page_id or not token:
                    results["facebook"] = {
                        "success": False,
                        "error": "Facebook not connected. Please connect Facebook in Settings."
                    }
                    continue

                if media_bytes:
                    res = facebook_service.post_image(
                        page_id=page_id,
                        caption=content,
                        image_bytes=media_bytes,
                        user_fb_token=token       # ✅ FIXED
                    )
                else:
                    res = facebook_service.post_text(
                        page_id=page_id,
                        message=content,
                        user_fb_token=token       # ✅ FIXED
                    )

                results["facebook"] = res
                if res.get("success"):
                    success_platforms.append("facebook")

            # ---------------- TWITTER -----------------
            elif platform == "twitter":
                if media_bytes:
                    res = twitter_service.post_image(content, media_bytes)
                else:
                    res = twitter_service.post_text(content)

                results["twitter"] = res
                if res.get("success"):
                    success_platforms.append("twitter")

            # ---------------- INSTAGRAM -----------------
            elif platform == "instagram":
                business_id = (user_tokens or {}).get("instagram_business_id")
                token = (user_tokens or {}).get("instagram_access_token")

                if not media_bytes:
                    results["instagram"] = {
                        "success": False,
                        "error": "Instagram requires an image."
                    }
                    continue

                res = instagram_service.post_image(
                    caption=content,
                    image_bytes=media_bytes,
                    business_id=business_id,
                    access_token=token
                )

                results["instagram"] = res
                if res.get("success"):
                    success_platforms.append("instagram")

            # ---------------- LINKEDIN -----------------
            elif platform == "linkedin":
                author_urn = (user_tokens or {}).get("linkedin_author_urn")
                token = (user_tokens or {}).get("linkedin_access_token")

                if media_bytes:
                    res = linkedin_service.post_image(
                        author_urn=author_urn,
                        caption=content,
                        image_bytes=media_bytes,
                        access_token=token
                    )
                else:
                    res = linkedin_service.post_text(
                        author_urn=author_urn,
                        message=content,
                        access_token=token
                    )

                results["linkedin"] = res
                if res.get("success"):
                    success_platforms.append("linkedin")

        except Exception as e:
            results[platform] = {"success": False, "error": str(e)}

    return {
        "success": len(success_platforms) > 0,
        "posted_to": success_platforms,
        "results": results
    }
