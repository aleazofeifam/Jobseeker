"""Orquestación del pipeline: fetch → enriquecer → puntuar → verificar → persistir
→ deduplicar → exportar → alertar."""
from __future__ import annotations

import hashlib
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from job_search import alerts as alerts_mod
from job_search import exports as exports_mod
from job_search import scoring
from job_search.db import Database, JobRow, RunRow
from job_search.dedupe import mark_duplicates
from job_search.eligibility import evaluate as evaluate_eligibility
from job_search.geo import Geocoder, commute_category, detect_country, priority_zone
from job_search.http import HttpClient
from job_search.models import Eligibility, JobPosting, RawJob, Status, WorkplaceType
from job_search.normalize import (
    extract_languages, extract_seniority, extract_technologies, infer_contract_model,
    infer_workplace, match_role, normalize_title,
)
from job_search.settings import Settings, SourceConfig
from job_search.sources import build_source
from job_search.verify import check_active

log = logging.getLogger(__name__)

_TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term",
                    "utm_content", "gh_src", "lever-source", "ref", "src"}
_HARD_REJECT_HINTS = ("Restricción explícita", "reubicación", "enumera países")


def canonicalize_url(url: str) -> str:
    p = urlparse(url.strip())
    query = urlencode([(k, v) for k, v in parse_qsl(p.query) if k not in _TRACKING_PARAMS])
    return urlunparse((p.scheme or "https", p.netloc, p.path.rstrip("/"), "", query, ""))


def make_job_id(source: str, source_job_id: Optional[str], canonical_url: str) -> str:
    basis = f"{source}|{source_job_id}" if source_job_id else canonical_url
    return hashlib.sha1(basis.encode("utf-8")).hexdigest()[:24]


def enrich(raw: RawJob, src: SourceConfig, settings: Settings, geocoder: Geocoder) -> JobPosting:
    employer = raw.employer_name or src.employer or src.name
    canonical = canonicalize_url(raw.application_url)
    text_blob = f"{raw.title}\n{raw.location_text}\n{raw.description}\n{raw.requirements}"

    workplace = infer_workplace(raw.workplace_hint, raw.location_text, raw.description)
    if workplace == WorkplaceType.UNKNOWN and src.remote_source:
        workplace = WorkplaceType.REMOTE
    country = detect_country(f"{raw.location_text} {raw.remote_region_hint or ''}")
    lat, lon, dist = geocoder.resolve(raw.location_text, country)
    zone = priority_zone(raw.location_text) if country in (None, "Costa Rica") else None

    eligibility, elig_reason, remote_region = evaluate_eligibility(
        workplace, country, f"{raw.location_text} {raw.remote_region_hint or ''}", raw.description
    )

    technologies = extract_technologies(text_blob)
    seniority = extract_seniority(raw.title, raw.description)
    weights = settings.scoring

    role = scoring.role_score(raw.title, raw.description, weights)
    industry = scoring.industry_score(technologies, weights)
    seniority_pts = scoring.seniority_score(seniority, weights)
    location_pts = scoring.location_score(workplace, zone, eligibility, remote_region, weights)
    transfer = scoring.transfer_score(text_blob, weights)
    freshness = scoring.freshness_score(raw.posted_date, weights=weights)
    adjustments, _notes = scoring.bonuses_and_penalties(
        raw.title, raw.description, technologies, eligibility, raw.posted_date,
        verified_active=None, weights=weights,
    )
    total = scoring.total_score(
        role=role, industry=industry, seniority=seniority_pts, location=location_pts,
        transfer=transfer, freshness=freshness, adjustments=adjustments,
    )

    status = Status.ACTIVE
    rejection: Optional[str] = None
    if eligibility == Eligibility.NO and any(h in elig_reason for h in _HARD_REJECT_HINTS):
        status, rejection = Status.REJECTED, elig_reason
    elif eligibility == Eligibility.REVIEW:
        status = Status.REVIEW

    city = None
    if country == "Costa Rica" and raw.location_text:
        city = raw.location_text.split(",")[0].strip()[:100] or None

    return JobPosting(
        id=make_job_id(src.name, raw.source_job_id, canonical),
        source=src.name,
        source_type=src.source_type,
        employer_name=employer,
        legal_employer_or_eor=None,
        title=raw.title,
        normalized_title=normalize_title(raw.title),
        department=raw.department,
        seniority=seniority,
        employment_type=raw.employment_type,
        workplace_type=workplace,
        country=country,
        city=city,
        location_text=raw.location_text,
        latitude=lat, longitude=lon,
        distance_from_tres_rios_km=dist,
        estimated_commute_category=commute_category(dist, workplace),
        remote_region=remote_region or raw.remote_region_hint,
        costa_rica_eligible=eligibility,
        eligibility_reason=elig_reason,
        contractor_or_employee=infer_contract_model(text_blob, src.name),
        salary_min=raw.salary_min, salary_max=raw.salary_max,
        salary_currency=raw.salary_currency,
        compensation_period=raw.compensation_period,
        commission_or_ote=raw.commission_or_ote,
        description=raw.description[:12000],
        requirements=raw.requirements[:6000],
        technologies=technologies,
        language_requirements=extract_languages(text_blob),
        posted_date=raw.posted_date,
        closing_date=raw.closing_date,
        application_url=raw.application_url,
        canonical_url=canonical,
        source_job_id=raw.source_job_id,
        recruiter_name=raw.recruiter_name,
        recruiter_company=raw.recruiter_company
        or (src.employer if src.source_type in ("recruiter", "talent_network") else None),
        match_score=total,
        location_score=location_pts,
        role_score=role,
        industry_score=industry,
        seniority_score=seniority_pts,
        remote_eligibility_score={Eligibility.YES: 10, Eligibility.REVIEW: 5}.get(eligibility, 0),
        freshness_score=freshness,
        rejection_reason=rejection,
        status=status,
    )


def should_skip(raw: RawJob, settings: Settings) -> bool:
    """Filtro temprano de relevancia para fuentes de alto volumen."""
    if raw.title.startswith("[REVISIÓN MANUAL]"):
        return False
    _, tier = match_role(raw.title, "")
    if tier > 0:
        return False
    title = raw.title.lower()
    if any(k.lower() in title for k in settings.keywords.titles):
        return False
    _, tier_desc = match_role("", raw.description[:3000])
    return tier_desc == 0


@dataclass
class RunResult:
    fetched: dict[str, int] = field(default_factory=dict)
    errors: dict[str, str] = field(default_factory=dict)
    skipped_irrelevant: int = 0
    new_jobs: list[JobPosting] = field(default_factory=list)
    total_active: int = 0
    expired: int = 0
    dry_run: bool = False
    jobs_preview: list[JobPosting] = field(default_factory=list)


def row_to_job(row: JobRow) -> JobPosting:
    return JobPosting(
        id=row.id, source=row.source, source_type=row.source_type,
        employer_name=row.employer_name, legal_employer_or_eor=row.legal_employer_or_eor,
        title=row.title, normalized_title=row.normalized_title, department=row.department,
        seniority=row.seniority, employment_type=row.employment_type,
        workplace_type=row.workplace_type, country=row.country, city=row.city,
        location_text=row.location_text or "", latitude=row.latitude, longitude=row.longitude,
        distance_from_tres_rios_km=row.distance_from_tres_rios_km,
        estimated_commute_category=row.estimated_commute_category,
        remote_region=row.remote_region, costa_rica_eligible=row.costa_rica_eligible,
        eligibility_reason=row.eligibility_reason or "",
        contractor_or_employee=row.contractor_or_employee or "unknown",
        salary_min=row.salary_min, salary_max=row.salary_max,
        salary_currency=row.salary_currency, compensation_period=row.compensation_period,
        commission_or_ote=row.commission_or_ote, description=row.description or "",
        requirements=row.requirements or "",
        technologies=[t for t in (row.technologies or "").split("; ") if t],
        language_requirements=[t for t in (row.language_requirements or "").split("; ") if t],
        posted_date=row.posted_date, closing_date=row.closing_date,
        first_seen=row.first_seen, last_seen=row.last_seen,
        application_url=row.application_url, canonical_url=row.canonical_url,
        source_job_id=row.source_job_id, recruiter_name=row.recruiter_name,
        recruiter_company=row.recruiter_company, match_score=row.match_score,
        location_score=row.location_score, role_score=row.role_score,
        industry_score=row.industry_score, seniority_score=row.seniority_score,
        remote_eligibility_score=row.remote_eligibility_score,
        freshness_score=row.freshness_score, rejection_reason=row.rejection_reason,
        status=row.status,
    )


def select_sources(settings: Settings, source_filter: list[str] | None,
                   remote_only: bool) -> list[SourceConfig]:
    sources = [s for s in settings.sources if s.enabled]
    if source_filter:
        wanted = {s.lower() for s in source_filter}
        sources = [s for s in settings.sources if s.name.lower() in wanted]
        missing = wanted - {s.name.lower() for s in sources}
        if missing:
            log.warning("Fuentes no encontradas en config: %s", ", ".join(sorted(missing)))
    if remote_only:
        sources = [s for s in sources if s.remote_source]
    return sources


def run_pipeline(
    settings: Settings,
    *,
    source_filter: list[str] | None = None,
    remote_only: bool = False,
    near_tres_rios: bool = False,
    dry_run: bool = False,
    max_pages: int = 5,
    do_verify: Optional[bool] = None,
) -> RunResult:
    result = RunResult(dry_run=dry_run)
    db = Database(settings.db_path)
    http = HttpClient(settings.http)
    geocoder = Geocoder(settings.geo, db.geo_cache_get, db.geo_cache_set)
    now = datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)

    sources = select_sources(settings, source_filter, remote_only)
    if not sources:
        log.warning("No hay fuentes habilitadas que coincidan con los filtros.")
        return result

    enriched: list[JobPosting] = []
    for src in sources:
        try:
            connector = build_source(src, http, db.ats_get, db.ats_set)
            raws = connector.fetch(max_pages=max_pages)
            kept: list[JobPosting] = []
            for raw in raws:
                if should_skip(raw, settings):
                    result.skipped_irrelevant += 1
                    continue
                kept.append(enrich(raw, src, settings, geocoder))
            result.fetched[src.name] = len(kept)
            enriched.extend(kept)
            log.info("%s: %d vacantes relevantes (%d descartadas por irrelevancia)",
                     src.name, len(kept), len(raws) - len(kept))
        except Exception as exc:
            result.errors[src.name] = str(exc)
            log.error("Fuente '%s' falló y se omite: %s", src.name, exc)

    # verificación de vigencia (limitada, priorizando mejores scores)
    verify_on = settings.verify.enabled if do_verify is None else do_verify
    if verify_on and not dry_run:
        candidates = sorted(
            (j for j in enriched if j.status in (Status.ACTIVE.value, Status.REVIEW.value,
                                                 Status.ACTIVE, Status.REVIEW)),
            key=lambda j: j.match_score, reverse=True,
        )[: settings.verify.max_checks_per_run]
        penalty = int(settings.scoring.get("penalty", {}).get("not_verifiable",
                      scoring.DEFAULT_WEIGHTS["penalty"]["not_verifiable"]))
        for job in candidates:
            active, detail = check_active(http, job.application_url)
            if active is False:
                job.status = Status.EXPIRED
                job.rejection_reason = f"Expirada: {detail}"
            elif active is None:
                job.match_score = max(0, job.match_score + penalty)
                job.eligibility_reason = f"{job.eligibility_reason} | Vigencia: {detail}"

    if dry_run:
        result.jobs_preview = sorted(enriched, key=lambda j: j.match_score, reverse=True)
        http.close()
        return result

    # persistencia
    with db.session() as s:
        run = RunRow(started_at=now, sources=",".join(x.name for x in sources))
        s.add(run)
        seen_ids: set[str] = set()
        for job in enriched:
            is_new = db.upsert_job(s, job, now)
            seen_ids.add(job.id)
            if is_new:
                result.new_jobs.append(job)
        fetched_ok = [x.name for x in sources if x.name not in result.errors]
        result.expired = db.mark_missing(s, fetched_ok, seen_ids, now)
        s.commit()

        # deduplicación sobre el conjunto vigente completo
        rows = s.query(JobRow).filter(JobRow.status.in_(["active", "review"])).all()
        jobs_all = [row_to_job(r) for r in rows]
        mark_duplicates(jobs_all)
        by_id = {j.id: j for j in jobs_all}
        for r in rows:
            j = by_id[r.id]
            r.status = str(j.status)
            r.rejection_reason = j.rejection_reason
        run.new_jobs = len(result.new_jobs)
        result.total_active = sum(1 for r in rows if r.status == "active")
        run.total_active = result.total_active
        s.commit()

    # exportaciones + reporte
    exports_mod.export_all(settings, db, near_focus=near_tres_rios, remote_focus=remote_only)
    exports_mod.write_report(settings, db, run_started=now, new_jobs=result.new_jobs,
                             expired_count=result.expired)

    # alertas
    try:
        alerts_mod.send_alerts(settings, result.new_jobs)
    except Exception as exc:
        log.error("Envío de alertas falló: %s", exc)

    http.close()
    return result
