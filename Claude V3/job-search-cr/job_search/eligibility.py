"""Elegibilidad para residentes en Costa Rica: yes / no / review + razón."""
from __future__ import annotations

import re
from typing import Optional

from job_search.models import Eligibility, WorkplaceType

# ── rechazos automáticos ──────────────────────────────────────
REJECT_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("US only", re.compile(r"\bus[- ]?only\b|\bunited states only\b|\bu\.s\.? only\b", re.I)),
    ("Debe residir en EE. UU.", re.compile(
        r"must (currently )?(reside|be (located|based)) (in|within) the (united states|u\.?s\.?a?\.?)", re.I)),
    ("Requiere autorización de trabajo en EE. UU.", re.compile(
        r"(us|u\.s\.?) work authorization|authorized to work in the (us|u\.s|united states)"
        r"|eligible to work in the (us|united states)", re.I)),
    ("Canada only", re.compile(r"\bcanada only\b|must (reside|be located) in canada", re.I)),
    ("Europe only", re.compile(r"\beurope only\b|\bemea only\b|must (reside|be located) in (europe|the eu)\b", re.I)),
    ("Mexico only", re.compile(r"\bmexico only\b|\bsolo m[eé]xico\b|must (reside|be located) in mexico", re.I)),
    ("Brazil only", re.compile(r"\bbrazil only\b|\bsomente brasil\b|must (reside|be located) in brazil", re.I)),
    ("Colombia only", re.compile(r"\bcolombia only\b|\bsolo colombia\b", re.I)),
    ("Argentina only", re.compile(r"\bargentina only\b|\bsolo argentina\b", re.I)),
    ("Chile only", re.compile(r"\bchile only\b|\bsolo chile\b", re.I)),
]
_RELOCATION = re.compile(r"\brelocat(e|ion)\b|\breubicaci[oó]n\b|\bwilling to relocate\b", re.I)

# ── regiones remotas aceptadas → etiqueta remote_region ───────
REMOTE_REGION_PATTERNS: list[tuple[str, re.Pattern[str], Eligibility]] = [
    ("Costa Rica", re.compile(r"\bcosta rica\b", re.I), Eligibility.YES),
    ("Central America", re.compile(r"\bcentral america\b|\bcentroam[eé]rica\b", re.I), Eligibility.YES),
    ("LATAM", re.compile(r"\blatam\b|\blatin america\b|\blatinoam[eé]rica\b|\bspanish latam\b", re.I),
     Eligibility.REVIEW),
    ("Americas", re.compile(r"\bamericas\b|\bnorth and south america\b", re.I), Eligibility.REVIEW),
    ("Worldwide", re.compile(r"\bworldwide\b|\banywhere\b|\bglobal(ly)?( remote)?\b|\binternational remote\b", re.I),
     Eligibility.YES),
    ("GMT-6 overlap", re.compile(r"gmt[- ]?6|utc[- ]?6|\bcst\b.{0,25}(overlap|hours)|\best\b.{0,25}(overlap|hours)"
                                 r"|us business hours", re.I), Eligibility.YES),
]

_CR_TOKEN = re.compile(r"\bcosta rica\b", re.I)
_COUNTRY_LIST_HINT = re.compile(
    r"(open to|available in|eligible (countries|locations)|hiring in|based in)[:\s]"
    r"([^.\n]{0,220})", re.I)


def _country_list_includes_cr(text: str) -> Optional[bool]:
    """Si el aviso enumera países, ¿incluye a Costa Rica? None si no hay lista."""
    m = _COUNTRY_LIST_HINT.search(text)
    if not m:
        return None
    fragment = m.group(2)
    if not re.search(r",|/| or | y ", fragment):
        return None  # no parece una enumeración
    return bool(_CR_TOKEN.search(fragment))


def evaluate(
    workplace: WorkplaceType,
    country: Optional[str],
    location_text: str,
    description: str,
) -> tuple[Eligibility, str, Optional[str]]:
    """→ (elegibilidad, razón, remote_region)."""
    blob = f"{location_text}\n{description[:6000]}"

    # 1) rechazos duros por texto
    for reason, rx in REJECT_PATTERNS:
        if rx.search(blob):
            return Eligibility.NO, f"Restricción explícita: {reason}", None
    if _RELOCATION.search(blob) and not _CR_TOKEN.search(blob):
        return Eligibility.NO, "Requiere reubicación fuera de Costa Rica", None

    # 2) presencial / híbrido: debe ser en Costa Rica
    if workplace in (WorkplaceType.ONSITE, WorkplaceType.HYBRID):
        if country == "Costa Rica" or _CR_TOKEN.search(location_text):
            return Eligibility.YES, "Presencial/híbrido en Costa Rica", None
        if country is None:
            return Eligibility.REVIEW, "Presencial/híbrido con país sin identificar", None
        return Eligibility.NO, f"Presencial/híbrido fuera de Costa Rica ({country})", None

    # 3) remoto: clasificar región
    if workplace == WorkplaceType.REMOTE:
        if _CR_TOKEN.search(blob):
            return Eligibility.YES, "Remoto elegible desde Costa Rica", "Costa Rica"
        listed = _country_list_includes_cr(blob)
        if listed is True:
            return Eligibility.YES, "Costa Rica aparece en la lista de países elegibles", "Costa Rica"
        if listed is False:
            return Eligibility.NO, "El aviso enumera países elegibles y Costa Rica no está incluida", None
        for region, rx, verdict in REMOTE_REGION_PATTERNS:
            if rx.search(blob):
                reason = (
                    f"Remoto {region}"
                    if verdict == Eligibility.YES
                    else f"Remoto {region}: no enumera países, revisar elegibilidad para Costa Rica"
                )
                return verdict, reason, region
        if country in (None, "Costa Rica"):
            return Eligibility.REVIEW, "Remoto sin región especificada", None
        return Eligibility.REVIEW, f"Remoto anclado a {country}; confirmar si acepta Costa Rica", None

    # 4) modalidad desconocida
    if country == "Costa Rica":
        return Eligibility.YES, "Ubicado en Costa Rica (modalidad por confirmar)", None
    if country is None:
        return Eligibility.REVIEW, "Ubicación y modalidad sin datos suficientes", None
    return Eligibility.REVIEW, f"Publicado en {country} sin indicar modalidad remota", None
