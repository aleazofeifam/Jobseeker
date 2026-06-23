# 08 — Convenciones de código

Patrones observados en el codebase. **Seguir estos estilos** al añadir código para mantener coherencia.

## Backend Python

### Estructura de módulos
- **Routes delgadas:** validación HTTP + delegación a `pipeline/` o `career_ops/runner.py`.
- **Lógica de negocio** en `pipeline/` o `career_ops/skills/`, no en routes.
- **ORM models** centralizados en un solo archivo: `db/models/__init__.py`.

### FastAPI
```python
router = APIRouter(prefix="/api/foo", tags=["foo"])

@router.post("")
def create(payload: FooCreate, db: Session = Depends(get_db)):
    ...
```

- Schemas Pydantic en route file o `api/schemas/__init__.py`.
- Errores de dominio → `HTTPException(404/400, detail=...)`.
- ValueError de servicios → capturar y re-lanzar como HTTPException.

### SQLAlchemy
- Session via `Depends(get_db)`.
- UUIDs: `uuid.uuid4()` al crear.
- JSONB para datos flexibles (structured profile, frozen_snapshot, brief).
- Commits explícitos en servicios; routes no hacen commit salvo CRUD simple.

### Celery tasks
```python
@celery_app.task
def my_task(arg: str):
    db = SessionLocal()
    try:
        runner.run_something(db, uuid.UUID(arg))
    finally:
        db.close()
```
- Tasks llaman las mismas funciones `runner.run_*` que endpoints sync.
- `.delay()` desde routes para async; retornar `{ status: "queued" }`.

### Enums
Definir en `utils/enums.py` como `str, Enum` — persistir como string en DB.

### Config
- `config.py` con `pydantic-settings` + `@lru_cache get_settings()`.
- Nunca hardcodear secrets; leer de env.

### Tests
- Unit: mock LLM y conectores (`CONNECTOR_MOCK_MODE=true`).
- Integration marker: `@pytest.mark.integration`.
- Fixtures DB en conftest si necesario.

## Frontend TypeScript

### App Router Next.js
- Páginas interactivas: `"use client"` al inicio.
- Una página por ruta en `src/app/{route}/page.tsx`.

### API client
- **Todas** las llamadas HTTP van por `lib/api-client.ts`.
- Añadir función + tipos al client antes de usar en componentes.
- Base URL: `process.env.NEXT_PUBLIC_API_URL`.

### Componentes
- `components/career-ops/` — UI Career Ops reutilizable.
- Props tipadas; evitar `any` (ESLint `no-explicit-any` activo).
- Estado local con `useState` / `useEffect`; no hay state manager global.

### Polling async
Patrón en búsqueda y Career Ops async:
```typescript
const poll = setInterval(async () => {
  const data = await getSearch(id);
  if (data.status === "complete") clearInterval(poll);
}, 1500);
```

## Naming

| Concepto | Convención |
|----------|------------|
| API paths | kebab-case: `/career-ops/tailor-resume` |
| DB tables | snake_case plural: `job_evaluations` |
| Python modules | snake_case |
| React components | PascalCase |
| Kanban slugs | kebab-case: `recruiter-contacted` |
| Env vars | UPPER_SNAKE_CASE |

## Errores y resiliencia

- **Ingestion:** try/except por job individual — no abortar crawl completo.
- **Embeddings:** try/except en upsert — job se guarda sin vector si falla.
- **Scan:** nunca bloquear HTTP — encolar Celery.
- **Búsqueda:** cap jobs a embed; status `failed` con `error_summary`.

## Documentación

- Docs para LLMs en `docs/` — actualizar al cambiar arquitectura o gaps.
- `GAP-MASTER.md` en docs es fuente de verdad de pendientes.
- ADRs en `docs/adr/` para decisiones irreversibles.
- No crear markdown no solicitado fuera de `docs/`.

## Git / commits

- No commitear `.env`, `./data/`, `./backups/`.
- Solo commit cuando el usuario lo pida explícitamente.

## Docker

- Backend/worker comparten imagen Python.
- Frontend requiere rebuild tras cambios (no volume mount en prod compose).
- Puertos host: 5433, 6380, 8000, 3000.

## Career Ops / LLM

- Siempre chequear `openrouter_client.is_configured()` antes de llamar LLM.
- Prompts de referencia en `.md` — no inline strings largos en skills.
- `complete_json` para respuestas estructuradas; validar keys esperadas.
- Atribución MIT en `ATTRIBUTION.md` — no eliminar.
