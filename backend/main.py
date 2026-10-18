# backend/main.py

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from apscheduler.schedulers.background import BackgroundScheduler

# Routers
from api.login_routes import router as login_router
from api.posts import router as posts_router
from api.scheduler import router as scheduler_router
from api.analytics import router as analytics_router
from api.social_post import router as social_post_router
from api.connection_routes import router as connections_router
from api.linkedin_auth import router as linkedin_router
from api.twitter_auth import router as twitter_router
from api.logs import router as logs_router

# Scheduler task
from services.post_tasks import check_scheduled_posts


# ---------------------------------------------------
# ⏰ APScheduler — runs check_scheduled_posts every minute
# ---------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    scheduler = BackgroundScheduler(timezone="UTC")
    scheduler.add_job(check_scheduled_posts, "interval", minutes=1, id="check_scheduled_posts")
    scheduler.start()
    print("[OK] APScheduler started - checking scheduled posts every minute")
    yield
    scheduler.shutdown(wait=False)
    print("[STOP] APScheduler stopped")


# ---------------------------------------------------
# ✨ FastAPI App Instance
# ---------------------------------------------------
app = FastAPI(
    title="SocialMaster Backend",
    version="1.0",
    description="Backend API for Social Media Automation App",
    lifespan=lifespan,
)

# ---------------------------------------------------
# 🔥 CORS — FINAL DEV CONFIG (Allows All)
# ---------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],          # Allow ALL domains (dev)
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------
# 🔌 ROUTERS
# ---------------------------------------------------
app.include_router(login_router, prefix="/api/auth")
app.include_router(connections_router, prefix="/api/auth")
app.include_router(linkedin_router, prefix="/api/auth")
app.include_router(twitter_router, prefix="/api/auth")
app.include_router(posts_router, prefix="/api")
app.include_router(scheduler_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(social_post_router, prefix="/api")
app.include_router(logs_router, prefix="/api")


# ---------------------------------------------------
# Root Route
# ---------------------------------------------------
@app.get("/")
def root():
    return {"message": "SocialMaster Backend Running Successfully 🚀"}

# ---------------------------------------------------
# 📘 Custom OpenAPI (Authentication Support)
# ---------------------------------------------------
def custom_openapi():
    if app.openapi_schema:
        return app.openapi_schema

    schema = get_openapi(
        title="SocialMaster Backend",
        version="1.0",
        description="Backend API for Social Media Automation App",
        routes=app.routes,
    )

    # Add JWT auth scheme
    schema["components"]["securitySchemes"] = {
        "BearerAuth": {
            "type": "http",
            "scheme": "bearer",
            "bearerFormat": "JWT",
        }
    }

    PUBLIC_PATHS = [
        "/",
        "/api/auth/login",
        "/api/auth/register",
    ]

    for path, methods in schema["paths"].items():
        for method in methods.values():
            if path not in PUBLIC_PATHS:
                method.setdefault("security", [{"BearerAuth": []}])

    app.openapi_schema = schema
    return app.openapi_schema


app.openapi = custom_openapi
