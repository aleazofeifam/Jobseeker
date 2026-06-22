import re

from app.utils.enums import EligibilityFlag, Provenance, RemoteScope, TriState

US_ONLY_PATTERNS = [
    r"us only",
    r"united states only",
    r"must be located in the u\.?s\.?",
    r"authorized to work in the u\.?s\.?",
    r"no visa sponsorship",
]
EU_AUTH_PATTERNS = [
    r"eu work authorization",
    r"right to work in (the )?eu",
    r"eligible to work in (the )?europe",
    r"work permit.*eu",
]
VISA_YES_PATTERNS = [r"visa sponsorship", r"will sponsor", r"sponsorship available"]
RELOCATION_PATTERNS = [r"relocation", r"relocating assistance", r"moving assistance"]
WORLDWIDE_PATTERNS = [r"worldwide", r"work from anywhere", r"global remote", r"anywhere in the world"]


def _match_any(text: str, patterns: list[str]) -> bool:
    return any(re.search(p, text, re.I) for p in patterns)


def infer_eligibility_fields(description: str, location: str, remote_type: str) -> dict:
    text = f"{description} {location}".lower()
    provenance: dict[str, str] = {}

    visa = TriState.UNKNOWN
    if re.search(r"no visa sponsorship|without sponsorship|not provide sponsorship", text, re.I):
        visa = TriState.NO
        provenance["visa_sponsorship"] = Provenance.INFERRED
    elif _match_any(text, VISA_YES_PATTERNS):
        visa = TriState.YES
        provenance["visa_sponsorship"] = Provenance.INFERRED

    relocation = TriState.YES if _match_any(text, RELOCATION_PATTERNS) else TriState.UNKNOWN
    if relocation == TriState.YES:
        provenance["relocation_support"] = Provenance.INFERRED

    remote_scope = RemoteScope.UNKNOWN
    if _match_any(text, WORLDWIDE_PATTERNS):
        remote_scope = RemoteScope.WORLDWIDE
    elif _match_any(text, US_ONLY_PATTERNS):
        remote_scope = RemoteScope.US_ONLY
    elif _match_any(text, EU_AUTH_PATTERNS):
        remote_scope = RemoteScope.REGION_EU
    elif remote_type == "remote":
        remote_scope = RemoteScope.COUNTRY_ONLY
    provenance["remote_scope"] = Provenance.INFERRED

    eligibility = EligibilityFlag.UNKNOWN
    if remote_scope == RemoteScope.WORLDWIDE or visa == TriState.YES:
        eligibility = EligibilityFlag.ACCESSIBLE
    elif remote_scope == RemoteScope.US_ONLY:
        eligibility = EligibilityFlag.US_ONLY
    elif remote_scope == RemoteScope.REGION_EU or _match_any(text, EU_AUTH_PATTERNS):
        eligibility = EligibilityFlag.EU_AUTH_REQUIRED
    elif visa == TriState.NO:
        eligibility = EligibilityFlag.SPONSORSHIP_UNLIKELY
    provenance["eligibility_flag"] = Provenance.INFERRED

    return {
        "visa_sponsorship": visa,
        "relocation_support": relocation,
        "remote_scope": remote_scope,
        "eligibility_flag": eligibility,
        "field_provenance": provenance,
    }
