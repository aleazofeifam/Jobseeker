import re
from urllib.parse import urlparse

from app.pipeline.companies.validation import validate_slug

URL_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"job-boards\.greenhouse\.io/(?P<slug>[^/?#]+)", re.I), "greenhouse"),
    (re.compile(r"boards\.greenhouse\.io/(?P<slug>[^/?#]+)", re.I), "greenhouse"),
    (re.compile(r"boards-api\.greenhouse\.io/v1/boards/(?P<slug>[^/?#]+)", re.I), "greenhouse"),
    (re.compile(r"jobs\.eu\.lever\.co/(?P<slug>[^/?#]+)", re.I), "lever"),
    (re.compile(r"jobs\.lever\.co/(?P<slug>[^/?#]+)", re.I), "lever"),
    (re.compile(r"api\.eu\.lever\.co/v0/postings/(?P<slug>[^/?#]+)", re.I), "lever"),
    (re.compile(r"api\.lever\.co/v0/postings/(?P<slug>[^/?#]+)", re.I), "lever"),
    (re.compile(r"jobs\.ashbyhq\.com/(?P<slug>[^/?#]+)", re.I), "ashby"),
    (re.compile(r"api\.ashbyhq\.com/posting-api/job-board/(?P<slug>[^/?#]+)", re.I), "ashby"),
    (re.compile(r"(?P<slug>[a-z0-9-]+)\.ashbyhq\.com", re.I), "ashby"),
]

SUPPORTED_ATS = ("greenhouse", "lever", "ashby")


def slugify_name(name: str) -> str:
    slug = name.lower().strip()
    slug = re.sub(r"[^a-z0-9]+", "-", slug)
    return slug.strip("-")


def parse_careers_url(url: str) -> tuple[str, str] | None:
    if not url or not url.strip():
        return None
    normalized = url.strip()
    if not normalized.startswith(("http://", "https://")):
        normalized = f"https://{normalized}"
    host_path = urlparse(normalized).netloc + urlparse(normalized).path
    for pattern, ats in URL_PATTERNS:
        match = pattern.search(host_path) or pattern.search(normalized)
        if match:
            slug = match.group("slug").strip("/")
            if slug and slug not in ("jobs", "postings", "job-board"):
                return ats, slug
    return None


def slug_candidates(name: str, slug: str | None = None) -> list[str]:
    candidates: list[str] = []
    if slug:
        candidates.append(slug.strip().lower())
    base = slugify_name(name)
    for item in (base, base.replace("-", ""), name.lower().replace(" ", "")):
        if item and item not in candidates:
            candidates.append(item)
    return candidates


def discover_ats_info(
    name: str,
    *,
    careers_url: str | None = None,
    ats: str | None = None,
    slug: str | None = None,
) -> dict:
    """Resolve ATS + slug and optionally validate against the public board API."""
    resolved_ats: str | None = None
    resolved_slug: str | None = None
    source = "manual"

    if careers_url:
        parsed = parse_careers_url(careers_url)
        if parsed:
            resolved_ats, resolved_slug = parsed
            source = "url"

    if ats and slug:
        resolved_ats = ats.lower()
        resolved_slug = slug.strip().lower()
        source = "manual" if not careers_url else "url+manual"

    if not resolved_ats or not resolved_slug:
        for candidate in slug_candidates(name, slug):
            for candidate_ats in SUPPORTED_ATS if not ats else [ats.lower()]:
                ok, count, err = validate_slug(candidate_ats, candidate)
                if ok:
                    return {
                        "name": name,
                        "ats": candidate_ats,
                        "slug": candidate,
                        "source": "probe",
                        "validated": True,
                        "job_count": count,
                        "validation_error": None,
                    }
        return {
            "name": name,
            "ats": resolved_ats,
            "slug": resolved_slug,
            "source": source,
            "validated": False,
            "job_count": 0,
            "validation_error": "No se pudo detectar un board ATS válido. Proporciona la URL de careers o ATS + slug.",
        }

    ok, count, err = validate_slug(resolved_ats, resolved_slug)
    return {
        "name": name,
        "ats": resolved_ats,
        "slug": resolved_slug,
        "source": source,
        "validated": ok,
        "job_count": count,
        "validation_error": err,
    }
