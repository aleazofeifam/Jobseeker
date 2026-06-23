# GAP Master — Buscador de Empleo V1

> **Documentación completa en [`docs/GAP-MASTER.md`](./docs/GAP-MASTER.md)** — este archivo es un puntero rápido.

## Retomar el proyecto

```bash
cd "/Users/aleazofeifam/Documents/Buscador de trabajo/V1"
docker compose up -d && make init-db
# Docs: docs/README.md  |  Gaps: docs/GAP-MASTER.md
```

## Estado resumido (2026-06-22)

- **V1 activo:** búsqueda semántica + CRM Kanban + Career Ops IA (OpenRouter)
- **Probado:** crawl Datadog (~400 jobs), búsqueda 75 resultados, UI completa HTTP 200
- **Pendiente operacional:** `OPENROUTER_API_KEY` en `.env` para skills IA
- **P0 gap:** UI edición de empresa (PATCH API existe)

## Docs para LLMs

| Documento | Contenido |
|-----------|-----------|
| [docs/README.md](./docs/README.md) | Índice maestro |
| [docs/00-OVERVIEW.md](./docs/00-OVERVIEW.md) | Visión y flujos |
| [docs/GAP-MASTER.md](./docs/GAP-MASTER.md) | Gaps y plan (fuente de verdad) |
| [docs/adr/](./docs/adr/) | Decisiones arquitectónicas |

Ver índice completo en [`docs/README.md`](./docs/README.md).
