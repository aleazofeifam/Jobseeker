from datetime import datetime, timezone

import httpx
from sqlalchemy.orm import Session

from app.db.models import TargetCompany

ATS_URLS = {
    "greenhouse": "https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",
    "lever": "https://api.lever.co/v0/postings/{slug}?mode=json",
    "lever_eu": "https://api.eu.lever.co/v0/postings/{slug}?mode=json",
    "ashby": "https://api.ashbyhq.com/posting-api/job-board/{slug}",
}


def _count_jobs(ats: str, data: object) -> int:
    if ats == "lever":
        return len(data) if isinstance(data, list) else 0
    if isinstance(data, dict):
        return len(data.get("jobs", []))
    return 0


def validate_slug(ats: str, slug: str) -> tuple[bool, int, str | None]:
    if ats == "lever":
        for key in ("lever", "lever_eu"):
            ok, count, err = _validate_url(ATS_URLS[key].format(slug=slug), ats)
            if ok:
                return ok, count, err
        return False, 0, err

    template = ATS_URLS.get(ats)
    if not template:
        return False, 0, f"Unknown ATS: {ats}"
    return _validate_url(template.format(slug=slug), ats)


def _validate_url(url: str, ats: str) -> tuple[bool, int, str | None]:
    try:
        with httpx.Client(timeout=20.0, follow_redirects=True) as client:
            resp = client.get(url)
        if resp.status_code >= 400:
            return False, 0, f"HTTP {resp.status_code}"
        data = resp.json()
        return True, _count_jobs(ats, data), None
    except Exception as exc:
        return False, 0, str(exc)


def apply_validation_result(
    company: TargetCompany,
    ok: bool,
    count: int,
    err: str | None,
    *,
    deactivate_on_failure: bool = False,
) -> dict:
    company.last_validated_at = datetime.now(timezone.utc)
    if ok:
        company.verified = True
        company.validation_error = None
        company.job_count_last_seen = count
        company.active = True
    else:
        company.verified = False
        company.validation_error = err
        if deactivate_on_failure:
            company.active = False
    return {"ok": ok, "count": count, "error": err}


def validate_company_record(
    company: TargetCompany,
    *,
    deactivate_on_failure: bool = False,
) -> dict:
    ok, count, err = validate_slug(company.ats, company.slug)
    result = apply_validation_result(
        company, ok, count, err, deactivate_on_failure=deactivate_on_failure
    )
    result["name"] = company.name
    result["slug"] = company.slug
    result["ats"] = company.ats
    return result


def validate_all(db: Session, limit: int | None = None, deactivate_on_failure: bool = True) -> dict:
    companies = db.query(TargetCompany).filter(TargetCompany.active.is_(True)).all()
    if limit:
        companies = companies[:limit]
    results = {"validated": 0, "failed": 0, "details": []}
    for company in companies:
        detail = validate_company_record(company, deactivate_on_failure=deactivate_on_failure)
        if detail["ok"]:
            results["validated"] += 1
        else:
            results["failed"] += 1
        results["details"].append(detail)
    db.commit()
    return results
