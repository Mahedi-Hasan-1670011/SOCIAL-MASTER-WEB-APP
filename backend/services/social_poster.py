from services.facebook import FacebookService
from services.twitter import TwitterService
from services.instagram import InstagramService
from services.linkedin import LinkedInService


class SocialPoster:

    def __init__(self):
        self.facebook = FacebookService()
        self.twitter = TwitterService()
        self.instagram = InstagramService()
        self.linkedin = LinkedInService()

    # ----------------------------------------------------
    # 🔥 Unified posting to all platforms
    # ----------------------------------------------------
    def publish(self, platforms, content, media_bytes=None, user_tokens=None):
        results = {}

        for platform in platforms:
            platform = platform.lower()

            # ---------------- FACEBOOK ----------------
            if platform == "facebook":
                page_id = (user_tokens or {}).get("facebook_page_id")
                token = (user_tokens or {}).get("facebook_token")

                if media_bytes:
                    results["facebook"] = self.facebook.post_image(
                        page_id=page_id or "mock_page_id",
                        caption=content,
                        image_bytes=media_bytes,
                        user_fb_token=token    # fixed
                    )
                else:
                    results["facebook"] = self.facebook.post_text(
                        page_id=page_id or "mock_page_id",
                        message=content,
                        user_fb_token=token     # fixed
                    )

            # ---------------- TWITTER ----------------
            elif platform == "twitter":
                tw_token = (user_tokens or {}).get("twitter_access_token")

                if media_bytes:
                    results["twitter"] = self.twitter.post_image(
                        text=content,
                        image_bytes=media_bytes,
                        token=tw_token
                    )
                else:
                    results["twitter"] = self.twitter.post_text(
                        text=content,
                        token=tw_token
                    )

            # ---------------- INSTAGRAM ----------------
            elif platform == "instagram":
                business_id = (user_tokens or {}).get("instagram_business_id")
                token = (user_tokens or {}).get("instagram_access_token")

                if not media_bytes:
                    results["instagram"] = {
                        "success": False,
                        "error": "Instagram requires an image."
                    }
                else:
                    results["instagram"] = self.instagram.post_image(
                        caption=content,
                        image_bytes=media_bytes,
                        business_id=business_id,
                        access_token=token
                    )

            # ---------------- LINKEDIN ----------------
            elif platform == "linkedin":
                author = (user_tokens or {}).get("linkedin_author_urn")
                token = (user_tokens or {}).get("linkedin_access_token")

                if media_bytes:
                    results["linkedin"] = self.linkedin.post_image(
                        author_urn=author or "urn:li:person:mock",
                        caption=content,
                        image_bytes=media_bytes,
                        access_token=token
                    )
                else:
                    results["linkedin"] = self.linkedin.post_text(
                        author_urn=author or "urn:li:person:mock",
                        message=content,
                        access_token=token
                    )

            # ---------------- UNKNOWN ----------------
            else:
                results[platform] = {
                    "success": False,
                    "error": "Unsupported platform"
                }

        return results
