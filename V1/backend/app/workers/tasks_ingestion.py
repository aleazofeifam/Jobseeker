from app.db.session import SessionLocal
from app.pipeline.ingestion.ats_crawler import crawl_ats_boards
from app.workers.celery_app import celery_app


@celery_app.task(name="app.workers.tasks_ingestion.crawl_ats_task")
def crawl_ats_task(ats: str | None = None) -> dict:
    db = SessionLocal()
    try:
        run = crawl_ats_boards(db, ats_filter=ats)
        return {"run_id": str(run.id), "jobs_ingested": run.jobs_ingested, "status": run.status}
    finally:
        db.close()
