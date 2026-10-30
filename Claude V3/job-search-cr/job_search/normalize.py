"""Normalización de títulos, seniority, modalidad, tecnologías e idiomas."""
from __future__ import annotations

import re
import unicodedata
from typing import Optional

from job_search.models import WorkplaceType

# ── utilidades básicas ────────────────────────────────────────
_LEVEL_TOKENS = re.compile(r"\b(i{1,3}v?|iv|v|1|2|3|4|5|sr\.?|jr\.?|senior|junior)\b", re.I)
_PUNCT = re.compile(r"[^\w\s]", re.U)
_WS = re.compile(r"\s+")


def strip_accents(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c))


def normalize_text(text: str) -> str:
    text = strip_accents(text.lower())
    text = _PUNCT.sub(" ", text)
    return _WS.sub(" ", text).strip()


_MODALITY_TOKENS = re.compile(
    r"\b(remote|remoto|hybrid|hibrido|onsite|on site|in office|home office"
    r"|work from home|teletrabajo|wfh)\b")


def normalize_title(title: str) -> str:
    t = normalize_text(title)
    t = _LEVEL_TOKENS.sub(" ", t)
    t = _MODALITY_TOKENS.sub(" ", t)
    return _WS.sub(" ", t).strip()


def normalize_company(name: str) -> str:
    t = normalize_text(name)
    t = re.sub(r"\b(inc|llc|ltd|corp|corporation|sa|s a|labs|technologies|technology|software)\b", " ", t)
    return _WS.sub(" ", t).strip()


# ── roles objetivo ────────────────────────────────────────────
# tier 1 → coincidencia directa con el perfil (rol objetivo)
# tier 2 → familia cercana (ventas/CS/GTM) sin título exacto
ROLE_TIER1: list[str] = [
    "enterprise account executive", "strategic account executive", "account executive",
    "regional sales manager", "sales manager", "country manager", "sales director",
    "head of sales", "director of sales", "customer success director", "customer success manager",
    "customer experience director", "account director", "strategic account manager",
    "partner sales manager", "channel sales manager", "cloud sales", "data ai sales",
    "business development director", "commercial director", "revenue operations",
    "sales operations", "renewals manager", "customer support director",
    "contact center director", "site director", "operations director",
    "territory manager",
    "gerente de ventas", "director comercial", "gerente regional",
    "gerente de servicio al cliente", "director de experiencia del cliente",
    "gerente de cuentas", "gerente de exito del cliente",
]
ROLE_TIER2: list[str] = [
    "enterprise sales", "strategic sales", "strategic account", "account management",
    "partner sales", "channel sales", "alliances", "business development",
    "client success", "client services", "professional services sales", "go to market",
    "gtm", "solutions sales", "customer success", "customer experience", "renewals",
    "sales lead", "sales leader", "regional sales", "field sales",
    "account manager", "sales executive", "key account",
]

_NEGATIVE_ENTRY = re.compile(
    r"\b(sdr|bdr|sales development representative|business development representative"
    r"|intern|internship|trainee|entry level|junior|practicante)\b", re.I)
_MGMT_HINT = re.compile(
    r"\b(manager|director|head|lead|gerente|jefe|manage a team|people manager"
    r"|team of|direct reports|liderar (un )?equipo)\b", re.I)


def match_role(title: str, description: str = "") -> tuple[Optional[str], int]:
    """Devuelve (rol canónico, tier). tier: 1 exacto, 2 familia, 0 sin match."""
    nt = normalize_title(title)
    for canon in ROLE_TIER1:
        if canon in nt:
            return canon, 1
    for canon in ROLE_TIER2:
        if canon in nt:
            return canon, 2
    nd = normalize_text(description[:4000])
    for canon in ROLE_TIER1:
        if canon in nd:
            return canon, 2
    return None, 0


def is_entry_level(title: str, description: str = "") -> bool:
    """SDR/BDR/entry sin responsabilidad gerencial → penalización fuerte."""
    text = f"{title}\n{description[:2000]}"
    return bool(_NEGATIVE_ENTRY.search(text)) and not _MGMT_HINT.search(title)


# ── seniority ─────────────────────────────────────────────────
def extract_seniority(title: str, description: str = "") -> Optional[str]:
    t = normalize_text(title)
    if re.search(r"\b(vp|vice president|chief|cro|cco)\b", t):
        return "vp+"
    if re.search(r"\b(director|head|country manager|regional|strategic|director[a]?)\b", t):
        return "director"
    if re.search(r"\bsenior manager\b|\bsr manager\b", t):
        return "senior manager"
    if re.search(r"\b(manager|gerente|jefe)\b", t):
        return "manager"
    if re.search(r"\b(enterprise|principal|senior|sr)\b", t):
        return "senior"
    if re.search(r"\b(senior|enterprise)\b", normalize_text(description[:1500])):
        return "senior"
    return None


# ── modalidad de trabajo ──────────────────────────────────────
_REMOTE = re.compile(r"\b(remote|remoto|teletrabajo|home\s*office|work from home|anywhere|distributed)\b", re.I)
_HYBRID = re.compile(r"\b(hybrid|hibrido|híbrido|flex(ible)? work)\b", re.I)
_ONSITE = re.compile(r"\b(on[- ]?site|onsite|presencial|in[- ]office|office[- ]based)\b", re.I)


def infer_workplace(hint: Optional[str], location_text: str, description: str = "") -> WorkplaceType:
    if hint:
        h = hint.strip().lower()
        if h in {"remote", "remoto"}:
            return WorkplaceType.REMOTE
        if h in {"hybrid", "hibrido", "híbrido"}:
            return WorkplaceType.HYBRID
        if h in {"onsite", "on-site", "presencial", "in-office"}:
            return WorkplaceType.ONSITE
    blob = f"{location_text}\n{description[:2500]}"
    if _HYBRID.search(blob):
        return WorkplaceType.HYBRID
    if _REMOTE.search(blob):
        return WorkplaceType.REMOTE
    if _ONSITE.search(blob):
        return WorkplaceType.ONSITE
    loc = location_text.strip().lower()
    if loc and ("costa rica" in loc or "," in loc):
        return WorkplaceType.ONSITE  # ciudad/país concreto sin señal remota
    return WorkplaceType.UNKNOWN


# ── tecnologías / industrias ──────────────────────────────────
TECH_PATTERNS: dict[str, str] = {
    "azure": r"\bazure\b|\bmicrosoft cloud\b",
    "microsoft": r"\bmicrosoft\b|\bm365\b|\bdynamics\b",
    "databricks": r"\bdatabricks\b",
    "lakehouse": r"\blakehouse\b|\bdelta lake\b",
    "spark": r"\bspark\b",
    "snowflake": r"\bsnowflake\b",
    "aws": r"\baws\b|\bamazon web services\b",
    "gcp": r"\bgoogle cloud\b|\bgcp\b",
    "salesforce": r"\bsalesforce\b",
    "oracle": r"\boracle\b",
    "sap": r"\bsap\b",
    "servicenow": r"\bservicenow\b",
    "cloud": r"\bcloud\b|\bnube\b",
    "saas": r"\bsaas\b",
    "enterprise software": r"\benterprise software\b",
    "data platform": r"\bdata platform\b|\bplataforma de datos\b",
    "data warehouse": r"\bdata warehouse\b",
    "data lakehouse": r"\bdata lakehouse\b",
    "analytics": r"\banalytics\b|\banal[ií]tica\b",
    "artificial intelligence": r"\bartificial intelligence\b|\bmachine learning\b|\b\bai\b",
    "generative ai": r"\bgenerative ai\b|\bgen\s?ai\b|\bllm\b",
    "cybersecurity": r"\bcyber\s?security\b|\bciberseguridad\b|\bsecurity\b",
    "observability": r"\bobservability\b",
    "devops": r"\bdevops\b",
    "database": r"\bdatabase\b|\bbase de datos\b",
    "crm": r"\bcrm\b",
    "erp": r"\berp\b",
    "fintech": r"\bfintech\b",
    "digital transformation": r"\bdigital transformation\b|\btransformaci[oó]n digital\b",
    "customer experience technology": r"\bcx platform\b|\bcustomer experience (technology|platform)\b",
}
_TECH_COMPILED = {k: re.compile(v, re.I) for k, v in TECH_PATTERNS.items()}


def extract_technologies(text: str) -> list[str]:
    found = [name for name, rx in _TECH_COMPILED.items() if rx.search(text)]
    return sorted(found)


# ── idiomas ───────────────────────────────────────────────────
_LANGS = {
    "english": re.compile(r"\benglish\b|\bingl[eé]s\b", re.I),
    "spanish": re.compile(r"\bspanish\b|\bespa[nñ]ol\b", re.I),
    "portuguese": re.compile(r"\bportuguese\b|\bportugu[eé]s\b", re.I),
}


def extract_languages(text: str) -> list[str]:
    return sorted(name for name, rx in _LANGS.items() if rx.search(text))


# ── EOR / contractor ──────────────────────────────────────────
_EOR = re.compile(
    r"\b(employer of record|eor)\b|\bvia (deel|remote\.com|oyster|globalization partners|velocity global|multiplier)\b",
    re.I,
)
_CONTRACTOR = re.compile(
    r"\b(independent contractor|contractor agreement|b2b contract|1099|contrato por servicios"
    r"|servicios profesionales|freelance contract)\b", re.I)


def infer_contract_model(text: str, source_name: str = "") -> str:
    s = source_name.lower()
    if s in {"deel", "remote_com", "oyster", "oysterhr"} or _EOR.search(text):
        return "eor_probable"
    if _CONTRACTOR.search(text):
        return "contractor"
    return "unknown"
