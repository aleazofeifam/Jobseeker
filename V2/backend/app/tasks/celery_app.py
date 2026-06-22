from celery import Celery
from app.config import settings

celery_app = Celery(
    "jobsearch_tasks",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
    include=["app.tasks.ingestion_task"]
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    broker_connection_retry_on_startup=True,
)

# Optional: define beat schedule here or dynamically
celery_app.conf.beat_schedule = {
    'ingest-all-ats-every-6-hours': {
        'task': 'app.tasks.ingestion_task.ingest_all_ats',
        'schedule': settings.ATS_INGEST_INTERVAL_HOURS * 3600.0,
    },
}
