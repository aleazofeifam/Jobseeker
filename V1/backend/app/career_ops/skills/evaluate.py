"""Evaluate skill: full A-F job assessment scored 1.0-5.0 with archetypes."""

from __future__ import annotations

from app.career_ops.prompts import load_reference
from app.llm import openrouter_client


def grade_for_score(score: float) -> tuple[str, str]:
    if score >= 4.5:
        return "A", "Excellent Match"
    if score >= 3.5:
        return "B", "Good Match"
    if score >= 3.0:
        return "C", "Worth Considering"
    if score >= 2.0:
        return "D", "Weak Match"
    return "F", "Poor Match"


SYSTEM = """Eres un estratega de carrera evaluando una oferta de empleo contra el
perfil de una persona. Tu trabajo es dar una evaluación honesta y específica, nunca
inflada. Sigue el rúbrico de puntuación y los arquetipos de industria.

=== RÚBRICO DE PUNTUACIÓN ===
{rubric}

=== ARQUETIPOS ===
{archetypes}

Reglas:
- Nunca inventes experiencia que la persona no tiene. Para vacíos, sugiere encuadre honesto.
- Para industrias reguladas, aplica las reglas PASS/FAIL de credenciales.
- Calcula una puntuación final de 1.0 a 5.0 con las dimensiones ponderadas y ajustes por arquetipo.

Devuelve un objeto JSON con esta forma exacta:
{{
  "archetype": "arquetipo primario detectado",
  "score": 3.7,
  "summary": "un párrafo honesto: vale la pena o no, riesgo principal, mejor encuadre",
  "sections": {{
    "executive_summary": {{"archetype": "...", "domain": "...", "seniority": "...", "location": "...", "tldr": "..."}},
    "background_match": {{"requirements": [{{"requirement": "...", "match": "...", "strength": "Strong|Partial|Gap"}}], "gaps": ["..."], "mitigations": ["..."]}},
    "positioning": {{"target_level": "...", "your_level": "...", "strategy": "...", "notes": "..."}},
    "compensation": {{"jd_comp": "...", "your_target": "...", "market_estimate": "..."}},
    "tailoring_plan": {{"resume_changes": [{{"section": "...", "change": "...", "why": "..."}}], "linkedin_changes": [{{"section": "...", "change": "...", "why": "..."}}]}},
    "interview_prep": [{{"requirement": "...", "situation": "...", "task": "...", "action": "...", "result": "...", "reflection": "..."}}]
  }}
}}
La puntuación debe ser coherente con el rúbrico. Responde en español."""


def evaluate_job(job_text: str, profile_summary: str) -> dict:
    system = SYSTEM.format(
        rubric=load_reference("scoring-rubric"),
        archetypes=load_reference("archetypes"),
    )
    user = f"=== PERFIL DEL USUARIO ===\n{profile_summary}\n\n=== OFERTA DE EMPLEO ===\n{job_text}"
    result = openrouter_client.complete_json(system, user, max_tokens=4500)

    score = float(result.get("score", 0) or 0)
    score = max(1.0, min(5.0, score))
    grade, label = grade_for_score(score)
    result["score"] = round(score, 1)
    result["grade"] = grade
    result["label"] = label
    return result
