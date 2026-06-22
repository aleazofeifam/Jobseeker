from datetime import datetime, timezone
from urllib.parse import urlparse, urlunparse

from rapidfuzz import fuzz

from app.connectors.types import NormalizedJobData

APPLY_URL_PRIORITY = {"greenhouse": 5, "lever": 4, "ashby": 3, "remotive": 2, "arbeitnow": 2, "jobspy": 1}


def _to_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def canonicalize_url(url: str | None) -> str | None:
    if not url:
        return None
    parsed = urlparse(url.strip())
    clean = parsed._replace(query="", fragment="")
    return urlunparse(clean).rstrip("/")


def pick_best_apply_url(records: list[dict]) -> str | None:
    best = None
    best_score = -1
    for rec in records:
        source = rec.get("source", "")
        url = rec.get("apply_url") or rec.get("source_url")
        score = APPLY_URL_PRIORITY.get(source, 0)
        if url and score >= best_score:
            best = url
            best_score = score
    return best


def dedupe_jobs(jobs: list[NormalizedJobData]) -> list[NormalizedJobData]:
    canonical: dict[str, NormalizedJobData] = {}
    url_index: dict[str, str] = {}
    group_counter = 0

    for job in jobs:
        canon_url = canonicalize_url(job.apply_url or job.source_url)
        if canon_url and canon_url in url_index:
            merge_into(canonical[url_index[canon_url]], job)
            continue

        fp = job.canonical_fingerprint
        if fp in canonical:
            merge_into(canonical[fp], job)
            if canon_url:
                url_index[canon_url] = fp
            continue

        for existing_fp, existing in list(canonical.items()):
            score = fuzz.token_set_ratio(
                f"{job.normalized_title} {job.normalized_company} {job.city}",
                f"{existing.normalized_title} {existing.normalized_company} {existing.city}",
            )
            if score >= 88:
                merge_into(existing, job)
                if canon_url:
                    url_index[canon_url] = existing_fp
                break
        else:
            group_counter += 1
            job.duplicate_group_id = f"grp-{group_counter}"  # type: ignore[attr-defined]
            canonical[fp] = job
            if canon_url:
                url_index[canon_url] = fp

    return list(canonical.values())


def merge_into(target: NormalizedJobData, incoming: NormalizedJobData) -> None:
    target.source_records.extend(incoming.source_records)
    if len(incoming.description_clean or "") > len(target.description_clean or ""):
        target.description = incoming.description
        target.description_clean = incoming.description_clean
        target.description_summary = incoming.description_summary
    inc_dt = _to_utc(incoming.posted_at)
    tgt_dt = _to_utc(target.posted_at)
    if inc_dt and (not tgt_dt or inc_dt > tgt_dt):
        target.posted_at = incoming.posted_at
    best_apply = pick_best_apply_url(target.source_records)
    if best_apply:
        target.apply_url = best_apply
    merged_sources = {r.get("source") for r in target.source_records}
    target.source = sorted(merged_sources)[0] if merged_sources else target.source
