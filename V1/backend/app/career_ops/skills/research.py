"""Research skill: produce a company intelligence brief."""

from __future__ import annotations

from app.llm import openrouter_client

SYSTEM = """Eres un analista que prepara un brief de inteligencia sobre una empresa
para alguien que va a aplicar o hacer networking. Sé concreto y honesto; si no tienes
datos confiables sobre algo, dilo en vez de inventar.

Devuelve un objeto JSON:
{
  "overview": "qué hace la empresa, producto, mercado",
  "culture": "señales de cultura y forma de trabajo",
  "hiring_signals": ["señal 1 (ej. contrataciones recientes, crecimiento)", "..."],
  "remote_visa": "qué se sabe sobre remoto/visa/elegibilidad geográfica",
  "talking_points": ["punto para entrevista u outreach", "..."],
  "questions_to_ask": ["pregunta inteligente para la entrevista", "..."],
  "risks": ["posible riesgo o bandera roja", "..."]
}
Responde en español."""


def research_company(company_name: str, context: str | None = None) -> dict:
    user = f"Empresa: {company_name}"
    if context:
        user += f"\n\nContexto conocido (memoria interna / ofertas indexadas):\n{context}"
    return openrouter_client.complete_json(SYSTEM, user, max_tokens=3000)
