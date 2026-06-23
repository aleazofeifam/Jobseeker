"""Compare skill: side-by-side comparison + recommendation across opportunities."""

from __future__ import annotations

from app.llm import openrouter_client

SYSTEM = """Eres un estratega de carrera comparando varias oportunidades de empleo
lado a lado. Usa los datos provistos (incluyendo evaluaciones previas si existen).
No inventes datos; básate en lo que se entrega.

Devuelve un objeto JSON:
{
  "dimensions": ["Score", "Arquetipo", "Seniority", "Ubicación", "Compensación", "Mejor match", "Mayor brecha", "Estado"],
  "rows": [
    {"label": "Empresa: Rol", "values": {"Score": "3.7/5", "Arquetipo": "...", "...": "..."}}
  ],
  "pros_cons": [{"label": "Empresa: Rol", "pros": ["..."], "cons": ["..."]}],
  "recommendation": {
    "best_overall": "Empresa: Rol — por qué",
    "best_growth": "Empresa: Rol — por qué",
    "safest": "Empresa: Rol — por qué",
    "note": "si los puntajes están dentro de 0.3, dilo"
  }
}
Responde en español."""


def compare_jobs(opportunities_block: str, profile_summary: str) -> dict:
    user = f"=== PERFIL DEL USUARIO ===\n{profile_summary}\n\n=== OPORTUNIDADES ===\n{opportunities_block}"
    return openrouter_client.complete_json(SYSTEM, user, max_tokens=4000)
