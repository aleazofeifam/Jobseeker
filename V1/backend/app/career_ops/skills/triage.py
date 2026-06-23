"""Triage skill: fast quick-score of many jobs to find evaluation candidates."""

from __future__ import annotations

from app.llm import openrouter_client

SYSTEM = """Eres un asistente de carrera haciendo un triage RÁPIDO de una lista de
ofertas de empleo contra el perfil de una persona. Esto NO es una evaluación completa:
solo un chequeo de fit veloz en 3 dimensiones por oferta.

Para cada oferta puntúa de 0 a 5:
- title_fit: qué tan bien el título encaja con los roles objetivo
- requirements_fit: cuántos requisitos coinciden (si hay descripción)
- logistics_fit: ubicación, seniority, rango salarial, elegibilidad/visa

quick_score = promedio de las tres (0.0 a 5.0).
recommendation: "evaluate" si quick_score >= 3.5, "maybe" si 2.5-3.4, "skip" si < 2.5.

Devuelve un objeto JSON: {"results": [{"id": "<id de la oferta>", "title_fit": n,
"requirements_fit": n, "logistics_fit": n, "quick_score": n, "recommendation": "...",
"reason": "una línea explicando el fit"}]}. Sé honesto, no infles. Responde en español."""


def triage_jobs(jobs_block: str, profile_summary: str) -> dict:
    user = f"=== PERFIL DEL USUARIO ===\n{profile_summary}\n\n=== OFERTAS A TRIAR ===\n{jobs_block}"
    return openrouter_client.complete_json(SYSTEM, user, max_tokens=4000)
