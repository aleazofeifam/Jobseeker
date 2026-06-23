# ADR Index

Architecture Decision Records del proyecto V1. Formato ligero: contexto → decisión → consecuencias.

| ADR | Título | Fecha |
|-----|--------|-------|
| [ADR-001](./ADR-001-local-first-persistence.md) | Persistencia local-first | MVP |
| [ADR-002](./ADR-002-pgvector-semantic-search.md) | pgvector + BGE-M3 | MVP |
| [ADR-003](./ADR-003-canonical-fingerprint-crm.md) | Fingerprint CRM | MVP |
| [ADR-004](./ADR-004-event-sourced-pipeline.md) | Event-sourced pipeline | MVP |
| [ADR-005](./ADR-005-career-ops-openrouter.md) | Career Ops via OpenRouter | 2026-06-22 |
| [ADR-006](./ADR-006-create-all-vs-alembic.md) | create_all vs Alembic | MVP |
| [ADR-007](./ADR-007-celery-async-boundaries.md) | Límites async Celery | MVP |
| [ADR-008](./ADR-008-scan-async-ingestion-resilience.md) | Scan async + ingestion resilience | 2026-06-22 |

## Cómo añadir un ADR

1. Crear `ADR-00N-titulo-kebab-case.md` en esta carpeta.
2. Incluir secciones: Estado, Contexto, Decisión, Consecuencias.
3. Actualizar esta tabla índice.
4. Referenciar desde `01-ARCHITECTURE.md` si aplica.
