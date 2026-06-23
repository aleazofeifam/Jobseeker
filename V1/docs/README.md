# Documentación V1 — Buscador de Empleo

> **Audiencia:** desarrolladores humanos y LLMs que retomen el proyecto sin contexto previo.
> **Versión activa:** `V1/` (no confundir con `V2/` en el repo padre, que es un fork experimental con UI distinta).

## Punto de entrada recomendado para un LLM

1. Lee **[00-OVERVIEW.md](./00-OVERVIEW.md)** — qué es el proyecto, stack, flujos principales.
2. Lee **[01-ARCHITECTURE.md](./01-ARCHITECTURE.md)** — cómo encajan backend, frontend, Celery, Postgres.
3. Consulta **[07-FILE-MAP.md](./07-FILE-MAP.md)** — dónde está cada pieza de código.
4. Para continuar desarrollo: **[GAP-MASTER.md](./GAP-MASTER.md)** — gaps abiertos priorizados.
5. Para decisiones de diseño: **[adr/](./adr/)** — Architecture Decision Records.

## Índice de documentos

| Documento | Contenido |
|-----------|-----------|
| [00-OVERVIEW.md](./00-OVERVIEW.md) | Visión, stack, flujos end-to-end, límites del MVP |
| [01-ARCHITECTURE.md](./01-ARCHITECTURE.md) | Diagramas, capas, pipeline de búsqueda, ingestion, CRM |
| [02-DATA-MODEL.md](./02-DATA-MODEL.md) | 22 tablas SQLAlchemy, relaciones, campos clave |
| [03-API-REFERENCE.md](./03-API-REFERENCE.md) | 47 endpoints REST con payloads y respuestas |
| [04-CAREER-OPS.md](./04-CAREER-OPS.md) | Módulo IA: skills, OpenRouter, prompts, flujo usuario |
| [05-OPERATIONS.md](./05-OPERATIONS.md) | Docker, env vars, comandos, troubleshooting |
| [06-GLOSSARY.md](./06-GLOSSARY.md) | Términos de dominio (fingerprint, frozen_snapshot, etc.) |
| [07-FILE-MAP.md](./07-FILE-MAP.md) | Mapa del codebase archivo por archivo |
| [08-CONVENTIONS.md](./08-CONVENTIONS.md) | Convenciones de código y patrones del proyecto |
| [GAP-MASTER.md](./GAP-MASTER.md) | Estado completado, gaps P0–P3, plan de próxima sesión |
| [adr/](./adr/) | Decisiones arquitectónicas (ADR-001 … ADR-008) |

## Documentos en la raíz de V1 (fuera de `docs/`)

| Archivo | Propósito |
|---------|-----------|
| `../README.md` | Quickstart humano (comandos make, persistencia) |
| `../ATTRIBUTION.md` | Atribución MIT del career-ops-plugin |
| `../Makefile` | Atajos: setup, init-db, seed, test, backup |
| `../.env.example` | Variables de entorno documentadas |
| `../docker-compose.yml` | Orquestación de 6 servicios |

## URLs locales (con Docker levantado)

| Servicio | URL |
|----------|-----|
| Frontend | http://localhost:3000 |
| API FastAPI | http://localhost:8000 |
| OpenAPI / Swagger | http://localhost:8000/docs |
| Postgres | localhost:5433 |
| Redis | localhost:6380 |

## Regla para LLMs que implementen features

- **No editar** archivos en `.cursor/plans/` — son planes de sesión, no spec activa.
- **Fuente de verdad de gaps:** `docs/GAP-MASTER.md`.
- **Fuente de verdad de API:** `docs/03-API-REFERENCE.md` + código en `backend/app/api/routes/`.
- **Cambios de schema:** modelos en `backend/app/db/models/__init__.py` + `make init-db` (usa `create_all`, no Alembic activo).
- **Career Ops requiere** `OPENROUTER_API_KEY` en `.env` para skills generativas.
