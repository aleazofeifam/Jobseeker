import uuid

from app.db.models import Search
from app.db.session import SessionLocal
from app.pipeline.orchestrator import execute_search
from app.utils.enums import SearchStatus
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks_search.execute_search_task")
def execute_search_task(search_id: str) -> None:
    db = SessionLocal()
    sid = uuid.UUID(search_id)
    try:
        execute_search(db, sid)
    except Exception as exc:
        search = db.get(Search, sid)
        if search:
            search.status = SearchStatus.FAILED
            search.error_summary = str(exc)[:500]
            db.commit()
        raise
    finally:
        db.close()
