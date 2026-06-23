# ADR-008: Scan async + resiliencia en ingestion

## Estado
Aceptado (2026-06-22)

## Contexto
Pruebas reales revelaron tres fallos operacionales:
1. `POST /career-ops/scan` bloqueaba HTTP 2+ min durante crawl síncrono.
2. Jobs con `location_raw` > 512 chars crasheaban todo el crawl Postgres.
3. Un job con embedding fallido o datos inválidos abortaba el batch.

## Decisión

### Scan no bloqueante
`scan_service.run_scan()` valida ATS y encola `crawl_company_task.delay()`. HTTP retorna `{ crawl: { status: "queued" } }` de inmediato.

### Truncado defensivo
`normalizer._clamp_str()` limita strings (ej. `location_raw` max 512) antes de persistir.

### Aislamiento por job
En `ats_crawler.py`, cada job se procesa en try/except:
- Error de normalización → log + skip job.
- Error de embedding → upsert job sin vector.

## Consecuencias
- **Positivo:** Crawls de 400+ jobs completan aunque algunos fallen.
- **Positivo:** UI scan responsive.
- **Negativo:** Jobs truncados pueden perder info de ubicación en cola.
- **Negativo:** Jobs sin embedding tienen score semántico 0 hasta re-embed.

## Archivos
- `career_ops/scan_service.py`
- `pipeline/normalizer.py`
- `pipeline/ingestion/ats_crawler.py`
- `workers/tasks_ingestion.py`
