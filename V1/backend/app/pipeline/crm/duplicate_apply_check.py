from datetime import datetime, timezone

from rapidfuzz import fuzz
from sqlalchemy.orm import Session

from app.db.models import ApplicationPipelineItem
from app.utils.fingerprint import normalize_text


def check_already_applied(
    db: Session,
    company: str,
    title: str,
    source_urls: list[str],
) -> tuple[bool, ApplicationPipelineItem | None, str]:
    norm_company = normalize_text(company)
    norm_title = normalize_text(title)
    items = db.query(ApplicationPipelineItem).filter(ApplicationPipelineItem.applied_at.isnot(None)).all()
    for item in items:
        snap = item.frozen_snapshot or {}
        snap_company = normalize_text(snap.get("company", ""))
        snap_title = normalize_text(snap.get("title", ""))
        title_score = fuzz.token_set_ratio(norm_title, snap_title)
        company_match = snap_company == norm_company or fuzz.ratio(norm_company, snap_company) >= 90
        snap_urls = set(snap.get("source_urls") or [])
        url_overlap = bool(snap_urls.intersection(set(source_urls)))
        if company_match and title_score >= 92:
            return True, item, "high_confidence_title_company_match"
        if url_overlap and company_match:
            return True, item, "source_url_overlap"
        if url_overlap and title_score >= 85:
            return True, item, "possible_duplicate_warn"
    return False, None, "no_match"


def reconcile_pipeline_after_dedup(db: Session, fingerprint_map: dict[str, str]) -> int:
    """Reassociate pipeline items when canonical_job_id changes after re-dedup."""
    updated = 0
    for item in db.query(ApplicationPipelineItem).all():
        new_fp = fingerprint_map.get(item.canonical_fingerprint, item.canonical_fingerprint)
        if new_fp != item.canonical_fingerprint:
            item.canonical_fingerprint = new_fp
            updated += 1
    db.commit()
    return updated
