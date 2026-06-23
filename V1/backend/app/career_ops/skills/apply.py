"""Apply-assist skill: checklist + suggested answers for an application.

This does NOT automate browser forms (web app limitation vs the Claude plugin).
It produces a copy-paste-ready checklist and answers drawn from the profile.
"""

from __future__ import annotations

from app.llm import openrouter_client

SYSTEM = """Eres un asistente de aplicaciones de empleo. Dada una oferta y el perfil
de la persona, genera material listo para copiar y pegar en el formulario de aplicación.
No inventes datos; usa solo lo que está en el perfil y marca lo que falte.

Devuelve un objeto JSON:
{
  "checklist": ["paso 1", "paso 2", "..."],
  "common_answers": [{"question": "pregunta típica del formulario", "answer": "respuesta sugerida"}],
  "screening_questions": [{"question": "...", "answer": "..."}],
  "reminders": ["adjuntar CV adaptado", "..."]
}
Incluye preguntas típicas como: por qué te interesa el puesto, autorización para
trabajar/visa, expectativas salariales, disponibilidad, años de experiencia.
Responde en español (o en el idioma de la oferta si claramente es otro)."""


def apply_assist(job_text: str, profile_summary: str) -> dict:
    user = f"=== PERFIL DEL USUARIO ===\n{profile_summary}\n\n=== OFERTA DE EMPLEO ===\n{job_text}"
    return openrouter_client.complete_json(SYSTEM, user, max_tokens=3500)
