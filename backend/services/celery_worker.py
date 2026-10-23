# backend/services/celery_worker.py

from scheduler.run import celery_app

# This file ensures celery worker can run without import issues
__all__ = ['celery_app']
