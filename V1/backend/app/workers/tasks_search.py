import uuid

from app.db.session import SessionLocal
from app.pipeline.orchestrator import execute_search
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks_search.execute_search_task")
def execute_search_task(search_id: str) -> None:
    db = SessionLocal()
    try:
        execute_search(db, uuid.UUID(search_id))
    finally:
        db.close()
