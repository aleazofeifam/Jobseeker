import hashlib
import re
import unicodedata


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    text = unicodedata.normalize("NFKD", value.lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^\w\s]", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def compute_canonical_fingerprint(
    company: str | None,
    title: str | None,
    country_code: str | None,
    city: str | None,
) -> str:
    parts = [
        normalize_text(company),
        normalize_text(title),
        (country_code or "").upper().strip(),
        normalize_text(city),
    ]
    payload = "|".join(parts)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
