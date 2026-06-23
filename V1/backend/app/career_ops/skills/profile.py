"""Profile skill: parse a pasted resume into the structured profile schema."""

from __future__ import annotations

from app.career_ops.prompts import load_reference
from app.llm import openrouter_client

SYSTEM = """Eres un asistente de carrera que estructura el currículum de una persona.
Recibirás el texto crudo de un CV y debes devolver un objeto JSON que siga EXACTAMENTE
el esquema de perfil documentado abajo. Extrae únicamente información presente en el CV;
nunca inventes experiencia, fechas ni métricas. Si un campo no aparece, déjalo vacío o
con un valor por defecto razonable.

Esquema de perfil:
{schema}

Devuelve un objeto JSON con estas claves de nivel superior:
- structured: el perfil completo siguiendo el esquema (identity, current, target, skills,
  credentials, narrative, work_history, education, compensation, proof_points, portfolio, persona)
- name: nombre de la persona
- archetype: uno de los 15 arquetipos de carrera si es evidente, si no null
- target_roles: lista de títulos objetivo (deriva de target.primary_role + secondary_roles)
"""


def parse_resume(raw_resume: str, extra_context: str | None = None) -> dict:
    """Use the LLM to turn a raw resume into the structured profile dict."""
    schema = load_reference("profile-schema")
    system = SYSTEM.format(schema=schema)
    user = f"Texto del CV:\n\n{raw_resume}"
    if extra_context:
        user += f"\n\nContexto adicional del usuario:\n{extra_context}"
    return openrouter_client.complete_json(system, user, max_tokens=4000)
