from celery import Celery
from celery.schedules import crontab

from app.config import get_settings

settings = get_settings()

celery_app = Celery("jobsearch", broker=settings.redis_url, backend=settings.redis_url)
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    beat_schedule={
        "crawl-ats-boards": {
            "task": "app.workers.tasks_ingestion.crawl_ats_task",
            "schedule": crontab(hour=f"*/{max(int(settings.celery_beat_ats_hours), 1)}"),
        },
    },
)

celery_app.autodiscover_tasks(["app.workers"])

# Register task modules (not named tasks.py)
import app.workers.tasks_search  # noqa: E402, F401
import app.workers.tasks_ingestion  # noqa: E402, F401
import app.workers.tasks_career_ops  # noqa: E402, F401
