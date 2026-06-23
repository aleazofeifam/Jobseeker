# ADR-007: Límites async con Celery

## Estado
Aceptado

## Contexto
Búsquedas, crawls ATS y skills Career Ops pueden tardar minutos. HTTP síncrono bloquearía el cliente y causaría timeouts.

## Decisión
| Operación | Async | Task |
|-----------|-------|------|
| Búsqueda completa | Sí | `execute_search_task` |
| Crawl ATS masivo | Sí | `crawl_ats_task` |
| Crawl empresa | Sí | `crawl_company_task` |
| Career Ops evaluate/triage/tailor/research | Opcional | `*_task` con `async_mode: true` |
| Career Ops scan validate | No | Respuesta inmediata; crawl encolado |
| CRUD pipeline/profile | No | Rápido |

Frontend hace polling (1–1.5s) a GET endpoints hasta status terminal.

## Consecuencias
- **Positivo:** API responsive; worker puede reiniciarse sin perder cola (Redis).
- **Negativo:** Complejidad polling en UI; estados partial/failed a manejar.
- **Negativo:** Worker OOM mata tasks — requiere caps (ver ADR-002, orchestrator MAX_EMBED=75).

## Implementación
`workers/celery_app.py`, `tasks_search.py`, `tasks_ingestion.py`, `tasks_career_ops.py`
