import re

COUNTRY_ALIASES: dict[str, str] = {
    "usa": "US",
    "us": "US",
    "u.s.": "US",
    "u.s.a.": "US",
    "united states": "US",
    "united states of america": "US",
    "uk": "GB",
    "u.k.": "GB",
    "united kingdom": "GB",
    "england": "GB",
    "great britain": "GB",
    "deutschland": "DE",
    "germany": "DE",
    "espana": "ES",
    "españa": "ES",
    "spain": "ES",
    "france": "FR",
    "netherlands": "NL",
    "holland": "NL",
    "ireland": "IE",
    "portugal": "PT",
    "switzerland": "CH",
    "schweiz": "CH",
    "sweden": "SE",
    "denmark": "DK",
    "norway": "NO",
    "finland": "FI",
    "poland": "PL",
    "belgium": "BE",
    "austria": "AT",
    "canada": "CA",
    "remote": "",
}


def normalize_country_code(raw: str | None) -> str | None:
    if not raw:
        return None
    key = raw.strip().lower()
    if key in COUNTRY_ALIASES:
        code = COUNTRY_ALIASES[key]
        return code or None
    if len(key) == 2 and key.isalpha():
        return key.upper()
    return None


def extract_country_from_location(location: str | None) -> str | None:
    if not location:
        return None
    parts = [p.strip() for p in re.split(r"[,/|]", location) if p.strip()]
    for part in reversed(parts):
        code = normalize_country_code(part)
        if code:
            return code
    return normalize_country_code(location)
