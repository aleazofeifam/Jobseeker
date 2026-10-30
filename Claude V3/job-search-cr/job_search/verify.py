"""Verificación de vigencia: URL activa + detección de frases de cierre."""
from __future__ import annotations

import logging
import re
from typing import Optional

from job_search.http import HttpClient

log = logging.getLogger(__name__)

EXPIRED_PHRASES = re.compile(
    r"job (has )?expired|no longer (available|accepting)|position (has been )?(filled|closed)"
    r"|this (job|position|posting) is (closed|no longer)|vacante cerrada|ya no est[aá] disponible"
    r"|posting.{0,20}removed|role has been filled|applications? (are )?closed",
    re.I,
)
_APPLY_HINT = re.compile(r"apply|aplicar|postular|submit (your )?application", re.I)


def check_active(http: HttpClient, url: str, timeout_note: str = "") -> tuple[Optional[bool], str]:
    """→ (activa?, detalle). None = no se pudo comprobar (no confiar en snippets)."""
    try:
        resp = http.get(url)
    except Exception as exc:
        log.warning("Verificación falló para %s: %s", url, exc)
        return None, f"No se pudo comprobar ({exc.__class__.__name__})"
    if resp.status_code in (404, 410):
        return False, f"HTTP {resp.status_code}"
    if resp.status_code >= 400:
        return None, f"HTTP {resp.status_code} (no concluyente)"
    body = resp.text[:200_000]
    if EXPIRED_PHRASES.search(body):
        return False, "El texto de la página indica vacante cerrada/expirada"
    if _APPLY_HINT.search(body):
        return True, "Página responde y muestra opción de aplicar"
    return True, "Página responde (sin botón Apply detectable; revisar)"
