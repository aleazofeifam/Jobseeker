import hashlib

def compute_canonical_fingerprint(
    normalized_company: str,
    normalized_title: str,
    country_code: str,
    city: str | None,
) -> str:
    """
    Computes a stable and deterministic hash.
    Same company + title + location = same fingerprint.
    """
    parts = [
        normalized_company.strip().lower() if normalized_company else "",
        normalized_title.strip().lower() if normalized_title else "",
        country_code.strip().upper() if country_code else "",
        (city or "").strip().lower(),
    ]
    raw = "|".join(parts)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]
