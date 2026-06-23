# ADR-005: Career Ops via OpenRouter (no Claude Code nativo)

## Estado
Aceptado

## Contexto
Se integró [career-ops-plugin](https://github.com/andrew-shwetzer/career-ops-plugin) (MIT) que originalmente usa Claude Code. V1 es una app web FastAPI, no un plugin de IDE.

## Decisión
- Reemplazar invocaciones nativas por HTTP a **OpenRouter** chat completions.
- Cliente único: `llm/openrouter_client.py` con `complete` y `complete_json`.
- Prompts MIT portados a `career_ops/prompts/*.md`.
- Modelo default: `openai/gpt-4o-mini` (configurable).

## Consecuencias
- **Positivo:** Funciona en Docker sin Claude Code; modelo intercambiable.
- **Positivo:** Skills comparten runner sync/async con Celery.
- **Negativo:** Requiere API key externa; coste por uso.
- **Negativo:** Sin web search ni browser tools del plugin original.

## Alternativas rechazadas
- Anthropic API directa — OpenRouter unifica modelos.
- LLM local (Ollama) — calidad JSON inconsistente para evaluate/triage.

## Atribución
Ver `ATTRIBUTION.md`.
