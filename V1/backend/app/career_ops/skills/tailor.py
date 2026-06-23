"""Tailor-resume skill: generate an ATS-optimized resume for a specific job."""

from __future__ import annotations

from app.career_ops.prompts import load_reference
from app.llm import openrouter_client

SYSTEM = """Eres un experto en CVs optimizados para ATS. Genera un currículum en
Markdown adaptado a una oferta específica usando SOLO la información real del perfil.
Sigue estrictamente las reglas ATS.

=== REGLAS ATS ===
{ats_rules}

Nunca inventes experiencia, fechas ni métricas. Si falta un número, deja un marcador
claro como "[añade tu métrica]". Refleja el lenguaje exacto de la oferta. El idioma del
CV debe coincidir con el de la oferta.

Devuelve un objeto JSON:
{{
  "content_md": "el CV completo en Markdown, una sola columna, secciones estándar",
  "keywords_matched": ["palabra clave 1", "..."],
  "summary_preview": "2 líneas del resumen profesional",
  "notes": "qué énfasis se hizo y qué debe completar el usuario"
}}"""


def tailor_resume(job_text: str, profile_summary: str, base_resume: str | None = None) -> dict:
    system = SYSTEM.format(ats_rules=load_reference("ats-rules"))
    user = f"=== PERFIL DEL USUARIO ===\n{profile_summary}\n\n=== OFERTA DE EMPLEO ===\n{job_text}"
    if base_resume:
        user += f"\n\n=== CV BASE A ADAPTAR ===\n{base_resume}"
    return openrouter_client.complete_json(system, user, max_tokens=4500)
