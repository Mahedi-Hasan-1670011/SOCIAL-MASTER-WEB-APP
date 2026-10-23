# backend/scheduler/run.py

from celery import Celery
from celery.schedules import crontab

# --------------------------------------
# Create Celery App
# --------------------------------------
celery_app = Celery(
    "socialmaster",
    broker="redis://localhost:6379/0",
    backend="redis://localhost:6379/0",
)

# ✅ Ensure tasks are registered (explicit include)
celery_app.conf.include = ["services.post_tasks"]

# --------------------------------------
# IMPORTANT: Import tasks using full absolute path
# --------------------------------------
import services.post_tasks  # DO NOT REMOVE OR CHANGE

# --------------------------------------
# Celery Beat Schedule
# --------------------------------------
celery_app.conf.update(
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "check-scheduled-posts-every-minute": {
            "task": "services.post_tasks.check_scheduled_posts",
            "schedule": crontab(minute="*"),
        },
    },
)
