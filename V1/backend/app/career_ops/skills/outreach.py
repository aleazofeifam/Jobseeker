"""Outreach skill: draft personalized networking / recruiter messages."""

from __future__ import annotations

from app.llm import openrouter_client

CHANNEL_LIMITS = {
    "linkedin_connection": "máximo 300 caracteres (límite duro)",
    "linkedin_message": "100-200 palabras",
    "email": "100-150 palabras",
    "follow_up": "50-75 palabras",
}

SYSTEM = """Eres un experto en outreach para búsqueda de empleo. Redacta un mensaje
personalizado con estructura de 3 partes: (1) Hook sobre ELLOS/la empresa, no sobre ti;
(2) Proof: una cosa cuantificable y relevante sobre el candidato; (3) Proposal: una
pregunta o pedido de baja presión.

Reglas:
- Nunca tergiverses el perfil ni inventes una conexión que no existe.
- Nada de adulación vacía ni plantillas genéricas: incluye algo específico.
- Respeta el límite de longitud del canal indicado.

Devuelve un objeto JSON:
{
  "message": "el mensaje formateado",
  "char_count": 0,
  "tone": "Professional|Warm|Direct",
  "variations_offered": ["ajustar tono", "otro canal", "follow-up"]
}
Responde en el idioma que el usuario indique (por defecto español)."""


def draft_outreach(
    company_name: str,
    profile_summary: str,
    *,
    channel: str = "linkedin_message",
    tone: str = "Professional",
    contact: str | None = None,
    research_context: str | None = None,
    language: str = "español",
) -> dict:
    limit = CHANNEL_LIMITS.get(channel, "100-200 palabras")
    user = (
        f"Empresa objetivo: {company_name}\n"
        f"Canal: {channel} ({limit})\n"
        f"Tono deseado: {tone}\n"
        f"Idioma: {language}\n"
    )
    if contact:
        user += f"Contacto: {contact}\n"
    if research_context:
        user += f"\nContexto/investigación de la empresa:\n{research_context}\n"
    user += f"\n=== PERFIL DEL USUARIO ===\n{profile_summary}"
    return openrouter_client.complete_json(SYSTEM, user, max_tokens=1500)
