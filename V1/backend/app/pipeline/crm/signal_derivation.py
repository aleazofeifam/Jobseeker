"""Auto-derive company-level signals from observed jobs.

The user can set company signals manually, but we also infer them from the jobs
we have seen for a company. User-set signals always win; inferred signals only
fill gaps (source stays "inferred" so the UI can show provenance).
"""
from sqlalchemy.orm import Session

from app.db.models import CompanyMemory, Job
from app.utils.enums import EligibilityFlag, RemoteScope, SignalSource, SignalValue, TriState
from app.utils.fingerprint import normalize_text

MIN_JOBS_FOR_SIGNAL = 3
DOMINANCE_RATIO = 0.6


def derive_company_signals(db: Session, company: str) -> CompanyMemory | None:
    norm = normalize_text(company)
    memory = db.query(CompanyMemory).filter(CompanyMemory.canonical_company_name == norm).first()
    if not memory:
        return None

    jobs = db.query(Job).filter(Job.normalized_company == norm, Job.is_stale.is_(False)).all()
    if len(jobs) < MIN_JOBS_FOR_SIGNAL:
        return memory

    total = len(jobs)
    us_only = sum(1 for j in jobs if j.remote_scope == RemoteScope.US_ONLY)
    accessible = sum(
        1
        for j in jobs
        if j.remote_scope == RemoteScope.WORLDWIDE or j.eligibility_flag == EligibilityFlag.ACCESSIBLE
    )
    visa_yes = sum(1 for j in jobs if j.visa_sponsorship == TriState.YES)
    visa_no = sum(1 for j in jobs if j.visa_sponsorship == TriState.NO)

    # Only overwrite inferred signals, never user-set ones.
    if memory.remote_from_abroad_signal_source != SignalSource.USER:
        if us_only / total >= DOMINANCE_RATIO:
            memory.remote_from_abroad_signal = SignalValue.NEGATIVE
            memory.remote_from_abroad_signal_source = SignalSource.INFERRED
        elif accessible / total >= DOMINANCE_RATIO:
            memory.remote_from_abroad_signal = SignalValue.POSITIVE
            memory.remote_from_abroad_signal_source = SignalSource.INFERRED

    if memory.sponsorship_signal_source != SignalSource.USER:
        if visa_yes > visa_no and visa_yes / total >= 0.3:
            memory.sponsorship_signal = SignalValue.POSITIVE
            memory.sponsorship_signal_source = SignalSource.INFERRED
        elif visa_no > visa_yes and visa_no / total >= 0.3:
            memory.sponsorship_signal = SignalValue.NEGATIVE
            memory.sponsorship_signal_source = SignalSource.INFERRED

    db.commit()
    return memory


def derive_signals_for_companies(db: Session, companies: list[str]) -> int:
    seen: set[str] = set()
    updated = 0
    for company in companies:
        norm = normalize_text(company)
        if norm in seen:
            continue
        seen.add(norm)
        if derive_company_signals(db, company):
            updated += 1
    return updated
