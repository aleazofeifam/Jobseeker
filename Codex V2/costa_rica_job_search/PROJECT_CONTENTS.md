# Project contents, file by file

This document contains the complete text of every source, configuration, test, workflow and documentation file in the project. Binary build artifacts in `dist/` are intentionally omitted.

## `.env.example`

```text
# Never commit the real .env file.
JOB_SEARCH_CONTACT=your-email@example.com

# Optional geocoding
GOOGLE_MAPS_API_KEY=

# Optional SMTP alerts
SMTP_HOST=
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
ALERT_EMAIL_FROM=
ALERT_EMAIL_TO=

# Optional Slack alert
SLACK_WEBHOOK_URL=

# Optional Telegram alert
TELEGRAM_BOT_TOKEN=
TELEGRAM_CHAT_ID=

```

## `.github/workflows/daily-job-search.yml`

```yaml
name: Daily job search

on:
  workflow_dispatch:
  schedule:
    # 06:30 Costa Rica (UTC-6) every day.
    - cron: "30 12 * * *"

permissions:
  contents: read

jobs:
  run-search:
    runs-on: ubuntu-latest
    timeout-minutes: 45
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: pip
      - name: Install
        run: pip install -e .
      - name: Run monitor
        env:
          SMTP_HOST: ${{ secrets.SMTP_HOST }}
          SMTP_PORT: ${{ secrets.SMTP_PORT }}
          SMTP_USERNAME: ${{ secrets.SMTP_USERNAME }}
          SMTP_PASSWORD: ${{ secrets.SMTP_PASSWORD }}
          ALERT_EMAIL_FROM: ${{ secrets.ALERT_EMAIL_FROM }}
          ALERT_EMAIL_TO: ${{ secrets.ALERT_EMAIL_TO }}
          SLACK_WEBHOOK_URL: ${{ secrets.SLACK_WEBHOOK_URL }}
          TELEGRAM_BOT_TOKEN: ${{ secrets.TELEGRAM_BOT_TOKEN }}
          TELEGRAM_CHAT_ID: ${{ secrets.TELEGRAM_CHAT_ID }}
        run: python -m job_search run --max-pages 3
      - name: Upload outputs
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: job-search-output-${{ github.run_number }}
          path: output/
          if-no-files-found: warn
          retention-days: 30

```

## `.gitignore`

```text
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.mypy_cache/
.ruff_cache/
.env
output/
data/geocode_cache.json
playwright-report/
.DS_Store

```

## `Dockerfile`

```dockerfile
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN useradd --create-home --uid 10001 appuser
COPY pyproject.toml README.md config.yaml /app/
COPY job_search /app/job_search
RUN pip install --upgrade pip && pip install .

RUN mkdir -p /app/output /app/data && chown -R appuser:appuser /app
USER appuser

ENTRYPOINT ["python", "-m", "job_search"]
CMD ["run", "--max-pages", "2"]

```

## `LICENSE`

```text
MIT License

Copyright (c) 2026

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

```

## `README.md`

```markdown
# Monitor de oportunidades laborales para Costa Rica

Aplicación local en Python 3.12 para buscar, normalizar, clasificar, deduplicar, verificar y monitorear vacantes senior de ventas enterprise, liderazgo comercial, customer success, customer experience y operaciones. El perfil de búsqueda está orientado a una persona residente en Tres Ríos, La Unión, Cartago, con experiencia en Microsoft, Databricks, cloud, data, AI, SaaS y gestión de equipos.

La aplicación **no aplica automáticamente**, no carga currículos, no usa cookies personales y no ejecuta acciones en LinkedIn. Para LinkedIn genera únicamente consultas Boolean y URLs que el usuario abre manualmente.

## Capacidades principales

- 80 fuentes preconfiguradas: empresas con operaciones en Costa Rica, compañías remote-first, recruiters, talent networks y portales remotos.
- Adaptadores estructurados para Greenhouse, Lever, Ashby, SmartRecruiters, Workday, Remote OK, RSS y JSON-LD `JobPosting`.
- Descubrimiento automático del ATS mediante enlaces y patrones públicos encontrados en la página de carreras.
- Playwright opcional y desactivado por defecto. Solo se utiliza cuando una fuente se marca explícitamente con `use_playwright: true` y no existe una alternativa estructurada.
- Normalización con Pydantic, persistencia SQLite mediante SQLAlchemy, exportación con pandas y reportes HTML.
- Scoring de 0 a 100 con desglose por rol, industria, seniority, ubicación, transferibilidad y frescura.
- Clasificación de elegibilidad para Costa Rica: `yes`, `no` o `review`.
- Distancias geográficas desde Tres Ríos, sin presentar tiempos de manejo no verificados.
- Deduplificación que prioriza el portal oficial de la empresa y conserva fuentes secundarias y URLs alternas.
- Verificación de vigencia por URL, mensajes de cierre y presencia de indicadores de aplicación.
- Expiración por desaparición solamente después de dos ejecuciones consecutivas exitosas de la misma fuente.
- Alertas opcionales por correo, Slack webhook y Telegram.
- Workflow diario para GitHub Actions y ejecución mediante Docker.

## Estructura del proyecto

```text
costa_rica_job_search/
├── .github/workflows/daily-job-search.yml
├── examples/jobs_sample.csv
├── job_search/
│   ├── sources/
│   │   ├── ashby.py
│   │   ├── base.py
│   │   ├── common.py
│   │   ├── greenhouse.py
│   │   ├── jsonld.py
│   │   ├── lever.py
│   │   ├── playwright_source.py
│   │   ├── registry.py
│   │   ├── remoteok.py
│   │   ├── rss.py
│   │   ├── smartrecruiters.py
│   │   └── workday.py
│   ├── alerts.py
│   ├── cli.py
│   ├── config.py
│   ├── db.py
│   ├── dedupe.py
│   ├── eligibility.py
│   ├── exporting.py
│   ├── http.py
│   ├── linkedin.py
│   ├── location.py
│   ├── logging_setup.py
│   ├── models.py
│   ├── normalization.py
│   ├── pipeline.py
│   ├── reporting.py
│   ├── scoring.py
│   ├── text.py
│   └── verification.py
├── tests/
├── .env.example
├── config.yaml
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
├── requirements.txt
└── README.md
```

## Requisitos

- Python 3.12.
- Acceso a Internet para consultar las fuentes.
- Respeto de los términos de servicio, `robots.txt` y límites de cada portal.
- Para Playwright: Chromium instalado por el comando de Playwright.

## Instalación local

### Opción recomendada: `pyproject.toml`

```bash
cd costa_rica_job_search
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
```

En Windows PowerShell:

```powershell
cd costa_rica_job_search
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev]"
Copy-Item .env.example .env
```

### Instalación con `requirements.txt`

```bash
pip install -r requirements.txt
```

### Playwright opcional

No se instala en la ruta estándar. Solo debe habilitarse para una fuente que realmente lo necesite y cuyo uso esté permitido.

```bash
pip install -e ".[browser]"
playwright install chromium
```

Después, en la fuente específica de `config.yaml`:

```yaml
- name: example_dynamic_source
  employer_name: Example
  url: https://example.com/careers
  source_type: employer
  ats: auto
  use_playwright: true
```

## Uso

### Ejecución completa

```bash
python -m job_search run
```

### Ejecutar una sola fuente

```bash
python -m job_search run --source snowflake
```

El filtro acepta el nombre de la fuente o parte del nombre de la empresa.

### Mostrar únicamente la vista remota

```bash
python -m job_search run --remote-only
```

La aplicación sigue persistiendo la extracción completa para no dañar el historial; el indicador controla la vista mostrada al finalizar.

### Mostrar únicamente resultados cercanos a Tres Ríos

```bash
python -m job_search run --near-tres-rios
```

### Dry run

Obtiene, normaliza, clasifica y verifica sin escribir SQLite, CSV, reportes ni alertas.

```bash
python -m job_search run --dry-run --max-pages 1
```

### Limitar paginación

```bash
python -m job_search run --max-pages 2
```

### Regenerar CSV desde SQLite

```bash
python -m job_search export
```

### Regenerar reporte HTML

```bash
python -m job_search report
```

### Probar una fuente

```bash
python -m job_search test-source elevenlabs --max-pages 1 --limit 10
```

Si la fuente no responde, cambia su ATS, bloquea robots o presenta un error de red, el comando devuelve un mensaje legible y código de salida distinto de cero.

### Consultas Boolean para LinkedIn

```bash
python -m job_search linkedin
python -m job_search linkedin --urls
```

Las URLs generadas son para apertura manual. La aplicación no consulta ni extrae datos privados de LinkedIn.

> El ejecutable acepta accidentalmente guiones tipográficos `–` o `—` copiados de documentos y los normaliza a `--`. Para scripts y automatizaciones conviene usar siempre el guion ASCII estándar.

## Archivos generados

Por defecto se crean en `output/`:

- `jobs_all.csv`
- `jobs_high_priority.csv`
- `jobs_remote_cr_eligible.csv`
- `jobs_near_tres_rios.csv`
- `jobs_recruiters.csv`
- `jobs_review_required.csv`
- `jobs.sqlite`
- `report.html`

Los CSV se escriben en UTF-8 y conservan URLs completas. Los campos sin información se muestran como `no publicado`.

## Modelo de datos

`job_search/models.py` contiene el modelo Pydantic `JobPosting`. Incluye todos los campos solicitados y agrega solamente campos operativos para:

- `transferability_score`
- `verification_status`
- `verification_checked_at`
- `secondary_sources`
- `alternate_urls`

El campo `raw` conserva temporalmente el objeto original dentro de la ejecución, pero se excluye de CSV y SQLite para evitar almacenar volúmenes innecesarios o datos no normalizados.

## Scoring

El cálculo base usa:

| Componente | Máximo |
|---|---:|
| Coincidencia con rol | 30 |
| Cloud, data, AI, SaaS, analytics o cybersecurity | 20 |
| Seniority | 15 |
| Ubicación y modalidad | 15 |
| Transferibilidad Microsoft/Databricks/enterprise | 10 |
| Frescura | 10 |

Las bonificaciones y penalizaciones configuradas se aplican después. El resultado final se limita al rango de 0 a 100. Una vacante expirada o explícitamente `US only` obtiene 0 y queda rechazada o expirada.

Los puntajes parciales se exportan para que el usuario pueda auditar por qué una vacante obtuvo su resultado.

## Elegibilidad para Costa Rica

La lógica usa tres estados:

- `yes`: la publicación menciona Costa Rica, una ubicación local aceptada o una política remota inequívocamente compatible.
- `review`: menciona `LATAM`, `Latin America`, `Americas`, `Worldwide` o remoto sin detallar países. No se descarta automáticamente.
- `no`: existe una restricción incompatible, por ejemplo `US only`, `US work authorization required`, país único no aceptado o reubicación obligatoria fuera de Costa Rica.

La aplicación no interpreta `Americas` como permiso confirmado; lo marca para revisión manual.

## Distancia desde Tres Ríos

El sistema usa un catálogo local de centroides aproximados para las ubicaciones prioritarias y calcula distancia geográfica con Haversine. Opcionalmente puede geocodificar ubicaciones desconocidas mediante Nominatim o Google Geocoding.

Categorías:

- `Muy cerca`: hasta 12 km.
- `Cerca`: más de 12 y hasta 22 km.
- `Moderado`: más de 22 y hasta 35 km.
- `Lejos`: más de 35 km.
- `Remote`: no requiere traslado.

No se presentan tiempos de conducción. Una duración real requiere una API de rutas o tráfico y debe considerarse separadamente.

### Activar Nominatim

```yaml
geocoding:
  enabled: true
  provider: nominatim
  nominatim_user_agent: costa-rica-job-search-your-name
```

Nominatim debe utilizarse con bajo volumen, caché y un `User-Agent` identificable. El proyecto guarda resultados en `data/geocode_cache.json`.

### Activar Google Geocoding

```yaml
geocoding:
  enabled: true
  provider: google
  google_api_key_env: GOOGLE_MAPS_API_KEY
```

En `.env`:

```dotenv
GOOGLE_MAPS_API_KEY=...
```

## Deduplificación

El proceso agrupa por empresa normalizada y evalúa:

1. Identificador público del ATS.
2. Título normalizado.
3. Ubicación normalizada.
4. Similitud del contenido de la descripción.
5. URL canónica.

La similitud de contenido usa comparación de tokens determinística con RapidFuzz. No descarga modelos de embeddings ni envía descripciones a un servicio externo.

Cuando dos publicaciones representan la misma vacante:

- `employer` tiene prioridad sobre `recruiter`, `talent_network` y `job_board`.
- La fuente secundaria se conserva en `secondary_sources`.
- Sus enlaces se conservan en `alternate_urls`.
- Datos faltantes, como compensación, pueden completarse desde la fuente secundaria sin reemplazar la fuente oficial.

## Verificación de vigencia

Por cada vacante seleccionada para verificación:

- Se abre la URL pública sin cookies personales.
- Se comprueba el código HTTP y la redirección final.
- Se buscan mensajes de cierre o expiración.
- Se buscan indicadores de aplicación como `Apply now` o `Submit application`.
- Se registra el momento de verificación.

Si la página responde, pero no permite confirmar un formulario activo, se marca `unverified` en lugar de inventar vigencia. Esto puede aplicar una penalización de scoring.

Una vacante que desaparece de una fuente no se expira inmediatamente. SQLite mantiene `consecutive_misses`; se marca expirada solamente después de dos ejecuciones consecutivas **exitosas** de esa fuente. Si la fuente completa falla, no se incrementan ausencias.

## Adaptadores ATS

### Greenhouse

```yaml
- name: example
  employer_name: Example
  url: https://job-boards.greenhouse.io/example
  source_type: employer
  ats: greenhouse
  board_token: example
```

Endpoint utilizado:

```text
https://boards-api.greenhouse.io/v1/boards/{board_token}/jobs?content=true
```

### Lever

```yaml
- name: example
  employer_name: Example
  url: https://jobs.lever.co/example
  source_type: employer
  ats: lever
  board_token: example
```

Endpoint público utilizado:

```text
https://api.lever.co/v0/postings/{board_token}?mode=json
```

Existe fallback a `postings-api.lever.co`.

### Ashby

```yaml
- name: example
  employer_name: Example
  url: https://jobs.ashbyhq.com/example
  source_type: employer
  ats: ashby
  board_token: example
```

Endpoint utilizado:

```text
https://api.ashbyhq.com/posting-api/job-board/{board_token}?includeCompensation=true
```

### SmartRecruiters

```yaml
- name: example
  employer_name: Example
  url: https://careers.smartrecruiters.com/Example
  source_type: employer
  ats: smartrecruiters
  company_id: Example
```

El adaptador pagina `/postings` y consulta el detalle público de cada publicación.

### Workday

```yaml
- name: example
  employer_name: Example
  url: https://example.wd5.myworkdayjobs.com/External
  source_type: employer
  ats: workday
```

El adaptador intenta inferir el endpoint CXS común. Cuando la inferencia no funciona, se configura explícitamente:

```yaml
  api_url: https://example.wd5.myworkdayjobs.com/wday/cxs/example/External/jobs
```

Los endpoints internos de Workday no constituyen una garantía contractual pública y pueden cambiar por tenant. Mantenga este adaptador aislado y pruebe cada fuente después de cambios del portal.

### JSON-LD

```yaml
- name: example
  employer_name: Example
  url: https://example.com/careers
  source_type: employer
  ats: jsonld
```

Solo extrae objetos públicos `JobPosting` presentes en `application/ld+json`. Si una página de listado no publica cada vacante en JSON-LD, puede devolver cero resultados sin que esto signifique que no existan vacantes.

## Añadir una empresa nueva

### Caso 1: ATS conocido

1. Abra la página pública de carreras.
2. Identifique el ATS por el dominio o inspeccionando enlaces públicos.
3. Agregue una entrada a `search.sources` en `config.yaml`.
4. Ejecute:

```bash
python -m job_search test-source nueva_fuente --max-pages 1
```

5. Revise título, ubicación, URL, identificador y descripción.
6. Solo después habilite la fuente en la ejecución diaria.

### Caso 2: ATS desconocido

Use inicialmente:

```yaml
- name: nueva_fuente
  employer_name: Nueva Empresa
  url: https://empresa.example/careers
  source_type: employer
  ats: auto
  enabled: true
  rate_limit_per_second: 0.3
```

`auto` intenta detectar Greenhouse, Lever, Ashby, SmartRecruiters o Workday. Si no los encuentra, usa JSON-LD. No realiza crawling ilimitado ni intenta eludir mecanismos anti-bot.

### Añadir un adaptador nuevo

1. Cree `job_search/sources/nuevo_ats.py`.
2. Herede de `BaseSource`.
3. Implemente `async fetch(self, max_pages: int) -> list[JobPosting]`.
4. Devuelva objetos `JobPosting`; no devuelva diccionarios sin validar.
5. Registre la clase en `ADAPTERS` dentro de `job_search/sources/registry.py`.
6. Añada una regla de detección únicamente si existe una señal pública estable.
7. Cree fixtures unitarios con respuestas JSON o HTML simuladas.
8. Ejecute `pytest`, `ruff check .` y `mypy job_search`.

## Alertas

Las alertas están desactivadas por defecto.

En `config.yaml`:

```yaml
alerts:
  enabled: true
  min_score: 75
  email_enabled: true
  slack_enabled: false
  telegram_enabled: false
```

La alerta se evalúa únicamente para registros nuevos insertados en SQLite. Se envía cuando se cumple al menos una condición:

- Score mayor o igual al umbral.
- Empresa dentro de `priority_employers`.
- Remoto confirmado para Costa Rica.
- Recruiter o talent network con un título objetivo.

### Correo

Configure `.env`:

```dotenv
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=...
SMTP_PASSWORD=...
ALERT_EMAIL_FROM=...
ALERT_EMAIL_TO=...
```

### Slack

```dotenv
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/...
```

### Telegram

```dotenv
TELEGRAM_BOT_TOKEN=...
TELEGRAM_CHAT_ID=...
```

## Ejecución diaria

### GitHub Actions

El workflow incluido se ejecuta diariamente a las 12:30 UTC, equivalente a las 06:30 de Costa Rica. También admite `workflow_dispatch`.

1. Suba el repositorio a GitHub.
2. Cree los secretos necesarios en `Settings > Secrets and variables > Actions`.
3. Active las alertas deseadas en `config.yaml`.
4. Ejecute manualmente el workflow la primera vez.
5. Descargue el artifact `job-search-output-*` para revisar CSV, SQLite y HTML.

La base SQLite dentro de un artifact no persiste automáticamente entre ejecuciones independientes de GitHub Actions. Para historial continuo en GitHub, use una de estas opciones:

- Restaurar y guardar `output/jobs.sqlite` mediante un cache con una llave controlada.
- Publicar SQLite en un almacenamiento privado.
- Ejecutar diariamente en una máquina local, NAS o servidor persistente.

No se incluye una subida automática a almacenamiento externo porque requeriría credenciales y una decisión explícita del usuario.

### Cron local en macOS o Linux

Ejemplo a las 06:30:

```cron
30 6 * * * cd /ruta/costa_rica_job_search && /ruta/costa_rica_job_search/.venv/bin/python -m job_search run >> /ruta/costa_rica_job_search/output/cron.log 2>&1
```

Use rutas absolutas. Verifique que la máquina tenga acceso a Internet y no esté suspendida.

### Docker

```bash
cp .env.example .env
mkdir -p output data
docker compose build
docker compose run --rm job-search
```

Probar una sola fuente:

```bash
docker compose run --rm job-search test-source elevenlabs --max-pages 1
```

## Pruebas y calidad

```bash
pytest
ruff check .
mypy job_search
```

Las pruebas cubren:

- Normalización de títulos, empresas, fechas y URLs.
- Elegibilidad de Costa Rica y rechazo `US only`.
- Scoring y penalizaciones.
- Deduplificación y prioridad de fuente oficial.
- Distancias y categorías.
- Adaptadores Greenhouse, Lever y Ashby con respuestas simuladas.

## Limitaciones legales y técnicas

1. **Términos de servicio:** que una URL sea pública no implica que todo método de extracción esté permitido. Revise los términos de cada portal antes de habilitarlo a escala.
2. **Robots:** el adaptador genérico y RSS consultan `robots.txt`. Las APIs públicas ATS se tratan como endpoints estructurados destinados a job boards, pero también deben respetarse sus condiciones y límites.
3. **Cambios del ATS:** Workday, Oracle, SuccessFactors y portales propietarios pueden modificar endpoints, tokens, campos o mecanismos de sesión sin previo aviso.
4. **JavaScript:** una página que no exponga JSON, RSS, API o JSON-LD puede requerir Playwright. El proyecto no lo activa automáticamente para evitar carga innecesaria y conflictos de cumplimiento.
5. **CAPTCHA y anti-bot:** el sistema no los resuelve ni los evade. La fuente se registra como fallida y las demás continúan.
6. **Recruiters cerrados:** algunas talent networks requieren cuenta para ver oportunidades. El sistema no inicia sesión ni usa cookies personales; esas fuentes pueden producir cero resultados.
7. **Elegibilidad remota:** `LATAM`, `Americas` o `Worldwide` no garantizan que Costa Rica esté incluida. Se clasifican para revisión cuando no existe confirmación explícita.
8. **Employer of Record:** la detección de EOR o contractor es heurística y se basa en lenguaje publicado. La entidad contractual real debe verificarse con el recruiter o la empresa.
9. **Salarios:** no se estiman ni convierten. Cuando el portal no publica compensación, se muestra `no publicado`.
10. **Ubicaciones:** no se inventan. Los centroides locales solo sirven para calcular distancia cuando el texto identifica un lugar conocido.
11. **Vigencia:** una página HTTP 200 puede conservar una vacante cerrada; por eso se inspecciona el contenido. Aun así, la verificación final debe hacerse antes de aplicar.
12. **GitHub Actions:** los runners no conservan archivos entre ejecuciones salvo que se configure persistencia.
13. **LinkedIn:** no se extraen perfiles, publicaciones privadas ni resultados autenticados. Solo se generan búsquedas manuales.
14. **No asesoría legal:** las categorías de contratación, EOR y contractor son señales operativas, no una interpretación jurídica del contrato.

## Recomendaciones para reducir falsos positivos

- Mantenga títulos objetivos específicos y revise periódicamente los resultados con score entre 60 y 75.
- Añada frases negativas particulares detectadas en vacantes irrelevantes, sin usar términos excesivamente amplios.
- Configure manualmente `board_token`, `company_id` o `api_url` cuando la autodetección sea inestable.
- Desactive fuentes que solo publiquen categorías irrelevantes o requieran autenticación.
- No considere `Americas` o `LATAM` como confirmación; conserve `review` hasta verificar países.
- Revise `role_score` e `industry_score` por separado. Un score alto por tecnología no debe compensar un rol claramente técnico.
- Mantenga la penalización de programación y manufactura, pero audite títulos híbridos como `Sales Engineer`, que pueden ser comerciales y requerir tratamiento específico.
- Cree una lista adicional de empresas objetivo y una lista de compañías excluidas según la estrategia de carrera.
- Revise vacantes antiguas que se republican con el mismo identificador; el sistema conserva `first_seen` y actualiza `last_seen`.
- Ejecute `test-source` después de cualquier cambio importante del portal o cuando una fuente devuelva cero resultados varios días.

## Referencias técnicas de ATS

- Greenhouse Job Board API: `https://developers.greenhouse.io/job-board.html`
- Lever Postings API repository: `https://github.com/lever/postings-api`
- Ashby Public Job Posting API: `https://developers.ashbyhq.com/docs/public-job-posting-api`
- SmartRecruiters Posting API: `https://developers.smartrecruiters.com/docs/posting-api`

Estas referencias documentan los endpoints estructurados principales. Las páginas de carreras individuales, board tokens y tenants pueden cambiar; `config.yaml` debe tratarse como configuración operativa mantenible, no como un catálogo inmutable.

```

## `VALIDATION.md`

```markdown
# Validation report

The project was validated with the following checks:

```text
pytest -q
22 passed

ruff check .
All checks passed

mypy job_search
Success: no issues found in 33 source files

python -m pip wheel . --no-deps
Built costa_rica_job_search-1.0.0-py3-none-any.whl
```

A deterministic runtime smoke test also created and read:

- SQLite persistence.
- Six CSV exports.
- An HTML report containing a synthetic job.

## Environment note

The available validation runtime used Python 3.13.5. Python 3.12 was not installed in the execution environment. The project explicitly declares `>=3.12,<3.14`, uses no Python 3.13-only language features, and the supplied Dockerfile is based on `python:3.12-slim`.

## Network note

A live Remote OK diagnostic was attempted, but this sandbox could not resolve public DNS. The CLI returned a controlled source error instead of crashing the full pipeline. Live source behavior must be verified from a normal network using `python -m job_search test-source <source>` because career portals and ATS configurations change independently of the application.

```

## `config.yaml`

```yaml
http:
  timeout_seconds: 25
  connect_timeout_seconds: 10
  retries: 3
  backoff_base_seconds: 1
  concurrency: 8
  user_agent: 'CostaRicaJobSearch/1.0 (+personal local job monitoring; contact: set JOB_SEARCH_CONTACT in .env)'
  respect_robots_txt: true
geocoding:
  enabled: false
  provider: nominatim
  google_api_key_env: GOOGLE_MAPS_API_KEY
  nominatim_user_agent: costa-rica-job-search-local
  cache_file: data/geocode_cache.json
verification:
  enabled: true
  max_jobs_per_source: 60
  require_apply_indicator: true
  consecutive_misses_to_expire: 2
alerts:
  enabled: false
  min_score: 75
  email_enabled: false
  slack_enabled: false
  telegram_enabled: false
  priority_employers:
  - Microsoft
  - Amazon
  - AWS
  - Snowflake
  - Cisco
  - Databricks
  - SentinelOne
  - Workday
  - Cohesity
  - ElevenLabs
  - GitLab
  - Grafana Labs
paths:
  database: output/jobs.sqlite
  output_dir: output
  report_file: output/report.html
scoring:
  role_weight: 30
  industry_weight: 20
  seniority_weight: 15
  location_weight: 15
  transferability_weight: 10
  freshness_weight: 10
  high_priority_threshold: 75
search:
  positive_role_keywords:
  - enterprise sales
  - strategic sales
  - strategic account
  - account executive
  - account director
  - sales director
  - sales manager
  - regional sales
  - country manager
  - head of sales
  - customer success
  - customer experience
  - customer service director
  - support director
  - account management
  - partner sales
  - channel sales
  - alliances
  - business development
  - commercial director
  - revenue operations
  - sales operations
  - renewals
  - client success
  - client services
  - professional services sales
  - go-to-market
  - GTM
  - solutions sales
  - cloud sales
  - data sales
  - AI sales
  - gerente de ventas
  - director comercial
  - gerente regional
  - gerente de servicio al cliente
  - director de experiencia del cliente
  - gerente de cuentas
  - gerente de éxito del cliente
  technology_keywords:
  - cloud
  - SaaS
  - enterprise software
  - data platform
  - analytics
  - artificial intelligence
  - generative AI
  - cybersecurity
  - observability
  - DevOps
  - database
  - data warehouse
  - data lakehouse
  - CRM
  - ERP
  - fintech
  - digital transformation
  - customer experience technology
  - Microsoft Azure
  - Databricks
  - lakehouse
  - Spark
  - Snowflake
  - AWS
  - Google Cloud
  - Salesforce
  - Oracle
  - SAP
  - ServiceNow
  priority_1_locations:
  - Tres Ríos
  - La Unión
  - Curridabat
  - San Pedro
  - Montes de Oca
  - Cartago
  - Zona Franca La Lima
  - Calle Blancos
  - Goicoechea
  - Moravia
  priority_2_locations:
  - San José
  - Sabana
  - Rohrmoser
  - Escazú
  - Santa Ana
  - Costa Rica híbrido
  - Costa Rica remoto
  - Offsite Costa Rica
  priority_3_locations:
  - Heredia
  - Belén
  - Barreal
  - San Francisco de Heredia
  - America Free Zone
  - La Aurora
  - Lagunilla
  accepted_remote_regions:
  - Costa Rica
  - Remote Costa Rica
  - LATAM
  - Latin America
  - Spanish LATAM
  - Americas
  - Central America
  - Worldwide
  - Global remote
  - International remote
  - Remote with GMT-6 overlap
  - Remote with EST
  - Remote with CST
  - US business hours
  rejected_location_phrases:
  - US only
  - United States only
  - Must reside in the United States
  - US work authorization required
  - Canada only
  - Europe only
  - EMEA only
  - Mexico only
  - Brazil only
  - Colombia only
  - Argentina only
  - Chile only
  sources:
  - name: amazon
    employer_name: Amazon / AWS
    url: https://www.amazon.jobs/en/locations/costa-rica
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: microsoft
    employer_name: Microsoft
    url: https://jobs.careers.microsoft.com/global/en/search?q=&lc=Costa%20Rica
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: snowflake
    employer_name: Snowflake
    url: https://careers.snowflake.com/us/en/search-results
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: cisco
    employer_name: Cisco
    url: https://jobs.cisco.com/jobs/SearchJobs/?21178=%5B169482%5D&21178_format=6020&listFilterMode=1
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: oracle
    employer_name: Oracle
    url: https://careers.oracle.com/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: sap
    employer_name: SAP
    url: https://jobs.sap.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: databricks
    employer_name: Databricks
    url: https://www.databricks.com/company/careers/open-positions
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: ibm
    employer_name: IBM
    url: https://www.ibm.com/careers/search
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: redhat
    employer_name: Red Hat
    url: https://redhat.wd5.myworkdayjobs.com/jobs
    source_type: employer
    ats: workday
    enabled: true
    rate_limit_per_second: 0.4
  - name: hpe
    employer_name: HPE
    url: https://careers.hpe.com/us/en/search-results
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: cohesity
    employer_name: Cohesity
    url: https://careers.cohesity.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: sentinelone
    employer_name: SentinelOne
    url: https://www.sentinelone.com/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: workday
    employer_name: Workday
    url: https://workday.wd5.myworkdayjobs.com/Workday
    source_type: employer
    ats: workday
    enabled: true
    rate_limit_per_second: 0.4
  - name: equifax
    employer_name: Equifax
    url: https://careers.equifax.com/en/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: experian
    employer_name: Experian
    url: https://jobs.experian.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: accenture
    employer_name: Accenture
    url: https://www.accenture.com/cr-en/careers/jobsearch
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: gft
    employer_name: GFT
    url: https://www.gft.com/int/en/career
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: hcltech
    employer_name: HCLTech
    url: https://www.hcltech.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: dxc
    employer_name: DXC Technology
    url: https://careers.dxc.com/global/en/search-results
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: kyndryl
    employer_name: Kyndryl
    url: https://www.kyndryl.com/us/en/careers/search-jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: nttdata
    employer_name: NTT DATA
    url: https://careers.nttdata.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: foundever
    employer_name: Foundever
    url: https://jobs.foundever.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: concentrix
    employer_name: Concentrix
    url: https://jobs.concentrix.com/global/en/search-results
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: boston_scientific
    employer_name: Boston Scientific
    url: https://jobs.bostonscientific.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: aligntech
    employer_name: Align Technology
    url: https://jobs.aligntech.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: edwards
    employer_name: Edwards Lifesciences
    url: https://www.edwards.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: coloplast
    employer_name: Coloplast
    url: https://careers.coloplast.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: zollner
    employer_name: Zollner Elektronik
    url: https://www.zollner-electronics.com/en/career/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: heraeus
    employer_name: Heraeus
    url: https://jobs.heraeus.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: penumbra
    employer_name: Penumbra
    url: https://www.penumbrainc.com/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: smith_nephew
    employer_name: Smith+Nephew
    url: https://www.smith-nephew.com/en/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: moodys
    employer_name: Moody’s
    url: https://careers.moodys.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: fiserv
    employer_name: Fiserv
    url: https://www.careers.fiserv.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: western_union
    employer_name: Western Union
    url: https://careers.westernunion.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: tradestation
    employer_name: TradeStation
    url: https://careers.tradestation.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: smarsh
    employer_name: Smarsh
    url: https://www.smarsh.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: intel
    employer_name: Intel
    url: https://jobs.intel.com/en/search-jobs/Costa%20Rica/599/2/3624060/10/9/50/2
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: elevenlabs
    employer_name: ElevenLabs
    url: https://elevenlabs.io/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: gitlab
    employer_name: GitLab
    url: https://about.gitlab.com/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: automattic
    employer_name: Automattic
    url: https://automattic.com/work-with-us/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: canonical
    employer_name: Canonical
    url: https://canonical.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: grafana
    employer_name: Grafana Labs
    url: https://grafana.com/about/careers/open-positions/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: zapier
    employer_name: Zapier
    url: https://zapier.com/jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: deel
    employer_name: Deel
    url: https://www.deel.com/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: remote_com
    employer_name: Remote
    url: https://remote.com/openings
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: oyster
    employer_name: Oyster HR
    url: https://www.oysterhr.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: docker
    employer_name: Docker
    url: https://www.docker.com/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: elastic
    employer_name: Elastic
    url: https://jobs.elastic.co/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: cloudflare
    employer_name: Cloudflare
    url: https://www.cloudflare.com/careers/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: hubspot
    employer_name: HubSpot
    url: https://www.hubspot.com/careers/jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: twilio
    employer_name: Twilio
    url: https://www.twilio.com/en-us/company/jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: atlassian
    employer_name: Atlassian
    url: https://www.atlassian.com/company/careers/all-jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: doit
    employer_name: DoiT
    url: https://careers.doit.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: aiven
    employer_name: Aiven
    url: https://aiven.io/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: confluent
    employer_name: Confluent
    url: https://careers.confluent.io/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: mongodb
    employer_name: MongoDB
    url: https://www.mongodb.com/company/careers/jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: redis
    employer_name: Redis
    url: https://redis.io/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: dbt_labs
    employer_name: dbt Labs
    url: https://www.getdbt.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: snyk
    employer_name: Snyk
    url: https://snyk.io/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: datadog
    employer_name: Datadog
    url: https://careers.datadoghq.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: collibra
    employer_name: Collibra
    url: https://www.collibra.com/company/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: fivetran
    employer_name: Fivetran
    url: https://www.fivetran.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: airbyte
    employer_name: Airbyte
    url: https://airbyte.com/company/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: near
    employer_name: Near
    url: https://www.hirewithnear.com/find-a-job
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: hirelatam
    employer_name: HireLATAM
    url: https://hirelatam.com/jobs
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: somewhere
    employer_name: Somewhere
    url: https://jobs.somewhere.com/
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: crossover
    employer_name: Crossover
    url: https://www.crossover.com/jobs
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: bairesdev
    employer_name: BairesDev
    url: https://jobs.bairesdev.com/
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: andela
    employer_name: Andela
    url: https://www.andela.com/for-talent
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: turing
    employer_name: Turing
    url: https://www.turing.com/jobs
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: revelo
    employer_name: Revelo
    url: https://careers.revelo.com/
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: tecla
    employer_name: TECLA
    url: https://www.tecla.io/
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: terminal
    employer_name: Terminal
    url: https://www.terminal.io/talent
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: toptal
    employer_name: Toptal
    url: https://www.toptal.com/talent/apply
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: braintrust
    employer_name: Braintrust
    url: https://www.usebraintrust.com/talent
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: wellfound
    employer_name: Wellfound
    url: https://wellfound.com/jobs
    source_type: job_board
    ats: auto
    enabled: true
    rate_limit_per_second: 0.25
  - name: himalayas
    employer_name: Himalayas
    url: https://himalayas.app/jobs
    source_type: job_board
    ats: auto
    enabled: true
    rate_limit_per_second: 0.25
  - name: weworkremotely
    employer_name: We Work Remotely
    url: https://weworkremotely.com/remote-jobs.rss
    source_type: job_board
    ats: rss
    enabled: true
    rate_limit_per_second: 0.25
    api_url: https://weworkremotely.com/remote-jobs.rss
  - name: remoteok
    employer_name: Remote OK
    url: https://remoteok.com/
    source_type: job_board
    ats: remoteok
    enabled: true
    rate_limit_per_second: 0.25
    api_url: https://remoteok.com/api
  - name: jobgether
    employer_name: Jobgether
    url: https://jobgether.com/
    source_type: job_board
    ats: auto
    enabled: true
    rate_limit_per_second: 0.25

```

## `docker-compose.yml`

```yaml
services:
  job-search:
    build: .
    env_file:
      - .env
    volumes:
      - ./config.yaml:/app/config.yaml:ro
      - ./output:/app/output
      - ./data:/app/data
    command: ["run", "--max-pages", "2"]

```

## `examples/jobs_sample.csv`

```csv
id,source,source_type,employer_name,legal_employer_or_eor,title,normalized_title,department,seniority,employment_type,workplace_type,country,city,location_text,latitude,longitude,distance_from_tres_rios_km,estimated_commute_category,remote_region,costa_rica_eligible,eligibility_reason,contractor_or_employee,salary_min,salary_max,salary_currency,compensation_period,commission_or_ote,description,requirements,technologies,language_requirements,posted_date,closing_date,first_seen,last_seen,application_url,canonical_url,source_job_id,recruiter_name,recruiter_company,match_score,location_score,role_score,industry_score,seniority_score,remote_eligibility_score,transferability_score,freshness_score,rejection_reason,status,verification_status,verification_checked_at,secondary_sources,alternate_urls
no publicado,example_employer,employer,Example Data Cloud,no publicado,"Regional Sales Director, LATAM",regional sales director,Sales,director,Full-time,remote,no publicado,no publicado,Remote - Latin America,no publicado,no publicado,no publicado,Remote,latin america,review,"Remoto regional (latin america) sin lista inequívoca de países",employee,no publicado,no publicado,no publicado,no publicado,OTE published in posting,"Synthetic example: lead enterprise data platform sales across LATAM.","Spanish and English; enterprise sales leadership.","cloud; Databricks; data platform","English; Spanish",2026-07-15,no publicado,2026-07-17T12:00:00Z,2026-07-17T12:00:00Z,https://example.com/jobs/123,https://example.com/jobs/123,EX-123,no publicado,no publicado,91,7,30,20,15,7,10,10,no publicado,review,active,2026-07-17T12:05:00Z,no publicado,no publicado

```

## `job_search/__init__.py`

```python
"""Costa Rica senior commercial job search and monitoring application."""

__version__ = "1.0.0"

```

## `job_search/__main__.py`

```python
from __future__ import annotations

import sys

from .cli import main


def normalize_dashes(arguments: list[str]) -> list[str]:
    # Accept commands copied from rich-text documents using en/em dashes.
    return [argument.replace("—", "--", 1).replace("–", "--", 1) if argument.startswith(("—", "–")) else argument for argument in arguments]


if __name__ == "__main__":
    raise SystemExit(main(normalize_dashes(sys.argv[1:])))

```

## `job_search/alerts.py`

```python
from __future__ import annotations

import logging
import os
import smtplib
from email.message import EmailMessage

import httpx

from .config import AppConfig
from .models import Eligibility, JobPosting, SourceType, WorkplaceType
from .text import fold_text

logger = logging.getLogger(__name__)

TRIGGER_TITLES = ["sales manager", "account executive", "account director", "customer success director"]


def should_alert(job: JobPosting, config: AppConfig) -> bool:
    employer = fold_text(job.employer_name)
    title = fold_text(job.title)
    if job.match_score >= config.alerts.min_score:
        return True
    if any(fold_text(name) in employer for name in config.alerts.priority_employers):
        return True
    if job.workplace_type == WorkplaceType.REMOTE and job.costa_rica_eligible == Eligibility.YES:
        return True
    if job.source_type in {SourceType.RECRUITER, SourceType.TALENT_NETWORK} and any(term in title for term in TRIGGER_TITLES):
        return True
    return False


def _message(jobs: list[JobPosting]) -> str:
    lines = ["Nuevas oportunidades laborales relevantes:", ""]
    for job in sorted(jobs, key=lambda item: item.match_score, reverse=True)[:25]:
        lines.append(f"- {job.match_score:.1f} | {job.title} | {job.employer_name or 'no publicado'} | {job.location_text or 'no publicado'}")
        lines.append(f"  {job.application_url}")
    return "\n".join(lines)


def send_email(text: str) -> None:
    host = os.getenv("SMTP_HOST")
    recipient = os.getenv("ALERT_EMAIL_TO")
    sender = os.getenv("ALERT_EMAIL_FROM")
    if not host or not recipient or not sender:
        raise RuntimeError("SMTP_HOST, ALERT_EMAIL_TO and ALERT_EMAIL_FROM are required")
    port = int(os.getenv("SMTP_PORT", "587"))
    message = EmailMessage()
    message["Subject"] = "Nuevas oportunidades laborales relevantes"
    message["From"] = sender
    message["To"] = recipient
    message.set_content(text)
    with smtplib.SMTP(host, port, timeout=20) as smtp:
        smtp.starttls()
        username = os.getenv("SMTP_USERNAME")
        password = os.getenv("SMTP_PASSWORD")
        if username and password:
            smtp.login(username, password)
        smtp.send_message(message)


def send_slack(text: str) -> None:
    webhook = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook:
        raise RuntimeError("SLACK_WEBHOOK_URL is required")
    response = httpx.post(webhook, json={"text": text}, timeout=20)
    response.raise_for_status()


def send_telegram(text: str) -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        raise RuntimeError("TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID are required")
    response = httpx.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text, "disable_web_page_preview": True},
        timeout=20,
    )
    response.raise_for_status()


def send_alerts(jobs: list[JobPosting], config: AppConfig) -> list[JobPosting]:
    if not config.alerts.enabled:
        return []
    selected = [job for job in jobs if should_alert(job, config)]
    if not selected:
        return []
    text = _message(selected)
    channels = [
        (config.alerts.email_enabled, send_email, "email"),
        (config.alerts.slack_enabled, send_slack, "slack"),
        (config.alerts.telegram_enabled, send_telegram, "telegram"),
    ]
    for enabled, sender, name in channels:
        if not enabled:
            continue
        try:
            sender(text)
        except Exception as exc:
            logger.error("alert_channel_failed", extra={"channel": name, "error": str(exc)})
    return selected

```

## `job_search/cli.py`

```python
from __future__ import annotations

import argparse
import asyncio
import json
import sys

from dotenv import load_dotenv

from .config import load_config
from .db import Database
from .exporting import export_jobs
from .linkedin import linkedin_queries, linkedin_search_urls
from .logging_setup import configure_logging
from .models import JobPosting
from .pipeline import run_pipeline, test_source
from .reporting import generate_report


def _common_parser(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", default="config.yaml", help="Ruta al archivo config.yaml")
    parser.add_argument("--log-level", default="INFO")
    parser.add_argument("--plain-logs", action="store_true", help="Usar logs legibles en lugar de JSON")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m job_search", description="Monitor de oportunidades laborales para Costa Rica")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run = subparsers.add_parser("run", help="Ejecutar extracción, scoring, persistencia y reportes")
    _common_parser(run)
    run.add_argument("--source", help="Ejecutar solamente una fuente por nombre o empresa")
    run.add_argument("--remote-only", action="store_true")
    run.add_argument("--near-tres-rios", action="store_true")
    run.add_argument("--dry-run", action="store_true")
    run.add_argument("--max-pages", type=int, default=3)

    export = subparsers.add_parser("export", help="Regenerar archivos CSV desde SQLite")
    _common_parser(export)

    report = subparsers.add_parser("report", help="Regenerar report.html desde SQLite")
    _common_parser(report)

    test = subparsers.add_parser("test-source", help="Probar una sola fuente sin persistir")
    _common_parser(test)
    test.add_argument("source")
    test.add_argument("--max-pages", type=int, default=1)
    test.add_argument("--limit", type=int, default=10)

    linkedin = subparsers.add_parser("linkedin", help="Generar búsquedas Boolean manuales para LinkedIn")
    _common_parser(linkedin)
    linkedin.add_argument("--urls", action="store_true", help="Mostrar URLs listas para abrir")

    return parser


def _print_jobs(jobs: list[JobPosting], limit: int = 20) -> None:
    for job in sorted(jobs, key=lambda item: item.match_score, reverse=True)[:limit]:
        print(f"{job.match_score:5.1f} | {job.status.value:8} | {job.title} | {job.employer_name or 'no publicado'}")
        print(f"        {job.location_text or 'no publicado'} | {job.costa_rica_eligible.value} | {job.application_url}")


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    args = build_parser().parse_args(argv)
    configure_logging(args.log_level, json_logs=not args.plain_logs)
    config = load_config(args.config)

    if args.command == "run":
        result = asyncio.run(
            run_pipeline(
                config,
                source_filter=args.source,
                remote_only=args.remote_only,
                near_tres_rios=args.near_tres_rios,
                dry_run=args.dry_run,
                max_pages=max(1, args.max_pages),
            )
        )
        print(json.dumps(result.summary.model_dump(mode="json"), indent=2, ensure_ascii=False))
        print("\nResultados principales:")
        _print_jobs(result.view_jobs)
        if result.output_files:
            print("\nArchivos generados:")
            for name, output_path in result.output_files.items():
                print(f"- {name}: {output_path}")
        return 0 if result.summary.sources_succeeded else 2

    if args.command == "export":
        database = Database(config.paths.database)
        files = export_jobs(database.load_jobs(include_expired=True), config)
        for name, export_path in files.items():
            print(f"{name}: {export_path}")
        return 0

    if args.command == "report":
        database = Database(config.paths.database)
        run_id = database.latest_run_id()
        report_path = generate_report(
            database.load_jobs(include_expired=True),
            config,
            new_jobs=database.new_jobs_in_run(run_id) if run_id else [],
            expired_jobs=database.expired_in_run(run_id) if run_id else [],
        )
        print(report_path)
        return 0

    if args.command == "test-source":
        try:
            jobs = asyncio.run(test_source(config, args.source, max_pages=max(1, args.max_pages)))
        except Exception as exc:
            print(f"La fuente no pudo probarse: {exc}", file=sys.stderr)
            return 2
        _print_jobs(jobs, limit=max(1, args.limit))
        print(f"Total: {len(jobs)}")
        return 0

    if args.command == "linkedin":
        data = linkedin_search_urls() if args.urls else linkedin_queries()
        for name, value in data.items():
            print(f"\n[{name}]\n{value}")
        return 0

    return 1

```

## `job_search/config.py`

```python
from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import BaseModel, Field, model_validator

from .models import SourceType


class SourceConfig(BaseModel):
    name: str
    url: str
    source_type: SourceType = SourceType.EMPLOYER
    employer_name: str | None = None
    ats: str = "auto"
    board_token: str | None = None
    company_id: str | None = None
    api_url: str | None = None
    enabled: bool = True
    use_playwright: bool = False
    rate_limit_per_second: float = 0.5
    max_pages: int | None = None
    headers: dict[str, str] = Field(default_factory=dict)


class HttpConfig(BaseModel):
    timeout_seconds: float = 25.0
    connect_timeout_seconds: float = 10.0
    retries: int = 3
    backoff_base_seconds: float = 1.0
    concurrency: int = 8
    user_agent: str = (
        "CostaRicaJobSearch/1.0 (+local personal job monitoring; respectful rate limits)"
    )
    respect_robots_txt: bool = True


class GeocodingConfig(BaseModel):
    enabled: bool = False
    provider: Literal["nominatim", "google"] = "nominatim"
    google_api_key_env: str = "GOOGLE_MAPS_API_KEY"
    nominatim_user_agent: str = "costa-rica-job-search-local"
    cache_file: str = "data/geocode_cache.json"


class VerificationConfig(BaseModel):
    enabled: bool = True
    max_jobs_per_source: int = 60
    require_apply_indicator: bool = True
    consecutive_misses_to_expire: int = 2


class AlertConfig(BaseModel):
    enabled: bool = False
    min_score: float = 75.0
    email_enabled: bool = False
    slack_enabled: bool = False
    telegram_enabled: bool = False
    priority_employers: list[str] = Field(default_factory=list)


class PathsConfig(BaseModel):
    database: str = "output/jobs.sqlite"
    output_dir: str = "output"
    report_file: str = "output/report.html"


class ScoringConfig(BaseModel):
    role_weight: float = 30
    industry_weight: float = 20
    seniority_weight: float = 15
    location_weight: float = 15
    transferability_weight: float = 10
    freshness_weight: float = 10
    high_priority_threshold: float = 75


class SearchConfig(BaseModel):
    positive_role_keywords: list[str]
    technology_keywords: list[str]
    priority_1_locations: list[str]
    priority_2_locations: list[str]
    priority_3_locations: list[str]
    accepted_remote_regions: list[str]
    rejected_location_phrases: list[str]
    sources: list[SourceConfig]


class AppConfig(BaseModel):
    http: HttpConfig = Field(default_factory=HttpConfig)
    geocoding: GeocodingConfig = Field(default_factory=GeocodingConfig)
    verification: VerificationConfig = Field(default_factory=VerificationConfig)
    alerts: AlertConfig = Field(default_factory=AlertConfig)
    paths: PathsConfig = Field(default_factory=PathsConfig)
    scoring: ScoringConfig = Field(default_factory=ScoringConfig)
    search: SearchConfig

    @model_validator(mode="after")
    def unique_source_names(self) -> "AppConfig":
        names = [source.name.lower() for source in self.search.sources]
        if len(names) != len(set(names)):
            raise ValueError("Source names in config.yaml must be unique")
        return self


def load_config(path: str | Path = "config.yaml") -> AppConfig:
    config_path = Path(path)
    if not config_path.exists():
        package_default = Path(__file__).resolve().parent / "default_config.yaml"
        if package_default.exists():
            config_path = package_default
        else:
            raise FileNotFoundError(f"Configuration file not found: {path}")
    with config_path.open("r", encoding="utf-8") as handle:
        raw: dict[str, Any] = yaml.safe_load(handle)
    return AppConfig.model_validate(raw)

```

## `job_search/db.py`

```python
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from sqlalchemy import DateTime, Float, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from .dedupe import stable_job_key
from .models import JobPosting, JobStatus, RunSummary


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class RunRecord(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    summary_json: Mapped[str | None] = mapped_column(Text)


class JobRecord(Base):
    __tablename__ = "jobs"

    key: Mapped[str] = mapped_column(String(64), primary_key=True)
    source: Mapped[str] = mapped_column(String(200), index=True)
    source_type: Mapped[str] = mapped_column(String(30), index=True)
    employer_name: Mapped[str | None] = mapped_column(String(300), index=True)
    title: Mapped[str] = mapped_column(String(500), index=True)
    normalized_title: Mapped[str | None] = mapped_column(String(500), index=True)
    location_text: Mapped[str | None] = mapped_column(String(500), index=True)
    workplace_type: Mapped[str] = mapped_column(String(30), index=True)
    costa_rica_eligible: Mapped[str] = mapped_column(String(20), index=True)
    status: Mapped[str] = mapped_column(String(20), index=True)
    match_score: Mapped[float] = mapped_column(Float, default=0, index=True)
    canonical_url: Mapped[str | None] = mapped_column(Text)
    source_job_id: Mapped[str | None] = mapped_column(String(300), index=True)
    first_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    last_seen: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_run_id: Mapped[str] = mapped_column(String(36), index=True)
    last_run_id: Mapped[str] = mapped_column(String(36), index=True)
    consecutive_misses: Mapped[int] = mapped_column(Integer, default=0)
    alert_sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class Database:
    def __init__(self, path: str) -> None:
        db_path = Path(path)
        db_path.parent.mkdir(parents=True, exist_ok=True)
        self.engine = create_engine(f"sqlite:///{db_path}", future=True)
        Base.metadata.create_all(self.engine)

    def start_run(self) -> RunSummary:
        run_id = str(uuid.uuid4())
        started = utcnow()
        with Session(self.engine) as session:
            session.add(RunRecord(id=run_id, started_at=started))
            session.commit()
        return RunSummary(run_id=run_id, started_at=started)

    def finish_run(self, summary: RunSummary) -> None:
        summary.finished_at = summary.finished_at or utcnow()
        with Session(self.engine) as session:
            record = session.get(RunRecord, summary.run_id)
            if record:
                record.finished_at = summary.finished_at
                record.summary_json = summary.model_dump_json()
            session.commit()

    def upsert_jobs(self, run_id: str, jobs: Iterable[JobPosting]) -> list[str]:
        new_keys: list[str] = []
        now = utcnow()
        with Session(self.engine) as session:
            for job in jobs:
                key = stable_job_key(job)
                record = session.get(JobRecord, key)
                if record is None:
                    new_keys.append(key)
                    record = JobRecord(
                        key=key,
                        source=job.source,
                        source_type=job.source_type.value,
                        employer_name=job.employer_name,
                        title=job.title,
                        normalized_title=job.normalized_title,
                        location_text=job.location_text,
                        workplace_type=job.workplace_type.value,
                        costa_rica_eligible=job.costa_rica_eligible.value,
                        status=job.status.value,
                        match_score=job.match_score,
                        canonical_url=job.canonical_url,
                        source_job_id=job.source_job_id,
                        first_seen=job.first_seen,
                        last_seen=now,
                        created_run_id=run_id,
                        last_run_id=run_id,
                        consecutive_misses=0,
                        payload_json=job.model_dump_json(exclude={"raw"}),
                        updated_at=now,
                    )
                    session.add(record)
                else:
                    job.first_seen = record.first_seen.replace(tzinfo=timezone.utc) if record.first_seen.tzinfo is None else record.first_seen
                    job.last_seen = now
                    record.source = job.source
                    record.source_type = job.source_type.value
                    record.employer_name = job.employer_name
                    record.title = job.title
                    record.normalized_title = job.normalized_title
                    record.location_text = job.location_text
                    record.workplace_type = job.workplace_type.value
                    record.costa_rica_eligible = job.costa_rica_eligible.value
                    record.status = job.status.value
                    record.match_score = job.match_score
                    record.canonical_url = job.canonical_url
                    record.source_job_id = job.source_job_id
                    record.last_seen = now
                    record.last_run_id = run_id
                    record.consecutive_misses = 0
                    record.payload_json = job.model_dump_json(exclude={"raw"})
                    record.updated_at = now
            session.commit()
        return new_keys

    def mark_missing(self, run_id: str, successful_sources: Iterable[str], threshold: int) -> list[str]:
        source_set = set(successful_sources)
        expired: list[str] = []
        if not source_set:
            return expired
        now = utcnow()
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.source.in_(source_set), JobRecord.last_run_id != run_id)).all()
            for record in records:
                record.consecutive_misses += 1
                record.updated_at = now
                if record.consecutive_misses >= threshold and record.status != JobStatus.EXPIRED.value:
                    record.status = JobStatus.EXPIRED.value
                    payload = json.loads(record.payload_json)
                    payload["status"] = JobStatus.EXPIRED.value
                    payload["verification_status"] = "missing_two_runs"
                    payload["rejection_reason"] = "La vacante desapareció en ejecuciones consecutivas"
                    record.payload_json = json.dumps(payload, ensure_ascii=False, default=str)
                    expired.append(record.key)
            session.commit()
        return expired

    def load_jobs(self, *, include_expired: bool = True) -> list[JobPosting]:
        with Session(self.engine) as session:
            statement = select(JobRecord)
            if not include_expired:
                statement = statement.where(JobRecord.status != JobStatus.EXPIRED.value)
            records = session.scalars(statement.order_by(JobRecord.match_score.desc())).all()
            jobs: list[JobPosting] = []
            for record in records:
                try:
                    jobs.append(JobPosting.model_validate_json(record.payload_json))
                except Exception:
                    continue
            return jobs

    def load_jobs_by_keys(self, keys: Iterable[str]) -> list[JobPosting]:
        key_list = list(keys)
        if not key_list:
            return []
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.key.in_(key_list))).all()
            return [JobPosting.model_validate_json(record.payload_json) for record in records]

    def jobs_seen_in_run(self, run_id: str) -> list[JobPosting]:
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.last_run_id == run_id)).all()
            return [JobPosting.model_validate_json(record.payload_json) for record in records]


    def new_jobs_in_run(self, run_id: str) -> list[JobPosting]:
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.created_run_id == run_id)).all()
            return [JobPosting.model_validate_json(record.payload_json) for record in records]

    def expired_in_run(self, run_id: str) -> list[JobPosting]:
        run = None
        with Session(self.engine) as session:
            run = session.get(RunRecord, run_id)
            if not run:
                return []
            records = session.scalars(
                select(JobRecord).where(
                    JobRecord.status == JobStatus.EXPIRED.value,
                    JobRecord.updated_at >= run.started_at,
                )
            ).all()
            return [JobPosting.model_validate_json(record.payload_json) for record in records]


    def latest_run_id(self) -> str | None:
        with Session(self.engine) as session:
            record = session.scalars(select(RunRecord).order_by(RunRecord.started_at.desc()).limit(1)).first()
            return record.id if record else None

    def mark_alerted(self, keys: Iterable[str]) -> None:
        key_list = list(keys)
        if not key_list:
            return
        with Session(self.engine) as session:
            records = session.scalars(select(JobRecord).where(JobRecord.key.in_(key_list))).all()
            now = utcnow()
            for record in records:
                record.alert_sent_at = now
            session.commit()

```

## `job_search/dedupe.py`

```python
from __future__ import annotations

import hashlib
from collections import defaultdict

from rapidfuzz import fuzz

from .models import JobPosting, SourceType
from .text import fold_text, normalize_company

SOURCE_PRIORITY = {
    SourceType.EMPLOYER: 4,
    SourceType.RECRUITER: 3,
    SourceType.TALENT_NETWORK: 2,
    SourceType.JOB_BOARD: 1,
}


def stable_job_key(job: JobPosting) -> str:
    employer = normalize_company(job.employer_name)
    title = job.normalized_title or fold_text(job.title)
    location = fold_text(job.location_text)
    if job.source_job_id and employer:
        raw = f"ats:{employer}:{fold_text(job.source_job_id)}"
    else:
        raw = f"job:{employer}:{title}:{location}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _description_similarity(left: JobPosting, right: JobPosting) -> float:
    left_text = fold_text((left.description or "")[:6000])
    right_text = fold_text((right.description or "")[:6000])
    if not left_text or not right_text:
        return 0.0
    return float(fuzz.token_set_ratio(left_text, right_text))


def _same_job(left: JobPosting, right: JobPosting) -> bool:
    if normalize_company(left.employer_name) != normalize_company(right.employer_name):
        return False
    if left.source_job_id and right.source_job_id and fold_text(left.source_job_id) == fold_text(right.source_job_id):
        return True
    title_similarity = fuzz.token_set_ratio(left.normalized_title or left.title, right.normalized_title or right.title)
    location_similarity = fuzz.token_set_ratio(left.location_text or "", right.location_text or "")
    description_similarity = _description_similarity(left, right)
    return title_similarity >= 92 and (location_similarity >= 78 or not left.location_text or not right.location_text) and description_similarity >= 75


def _prefer(left: JobPosting, right: JobPosting) -> tuple[JobPosting, JobPosting]:
    left_rank = SOURCE_PRIORITY[left.source_type]
    right_rank = SOURCE_PRIORITY[right.source_type]
    if right_rank > left_rank:
        return right, left
    if left_rank == right_rank:
        left_quality = bool(left.description) + bool(left.posted_date) + bool(left.location_text)
        right_quality = bool(right.description) + bool(right.posted_date) + bool(right.location_text)
        if right_quality > left_quality:
            return right, left
    return left, right


def _merge(primary: JobPosting, secondary: JobPosting) -> JobPosting:
    if secondary.source not in primary.secondary_sources:
        primary.secondary_sources.append(secondary.source)
    for url in [secondary.canonical_url, secondary.application_url]:
        if url and url not in primary.alternate_urls and url not in {primary.canonical_url, primary.application_url}:
            primary.alternate_urls.append(url)
    for tech in secondary.technologies:
        if tech not in primary.technologies:
            primary.technologies.append(tech)
    if not primary.salary_min and secondary.salary_min:
        primary.salary_min = secondary.salary_min
        primary.salary_max = secondary.salary_max
        primary.salary_currency = secondary.salary_currency
        primary.compensation_period = secondary.compensation_period
    if not primary.recruiter_company and secondary.source_type != SourceType.EMPLOYER:
        primary.recruiter_company = secondary.recruiter_company or secondary.source
    return primary


def deduplicate_jobs(jobs: list[JobPosting]) -> list[JobPosting]:
    groups: dict[str, list[JobPosting]] = defaultdict(list)
    for job in jobs:
        groups[normalize_company(job.employer_name)].append(job)

    deduplicated: list[JobPosting] = []
    for company_jobs in groups.values():
        company_output: list[JobPosting] = []
        for candidate in company_jobs:
            duplicate_index = next((index for index, existing in enumerate(company_output) if _same_job(existing, candidate)), None)
            if duplicate_index is None:
                company_output.append(candidate)
                continue
            preferred, secondary = _prefer(company_output[duplicate_index], candidate)
            company_output[duplicate_index] = _merge(preferred, secondary)
        deduplicated.extend(company_output)
    return deduplicated

```

## `job_search/default_config.yaml`

```yaml
http:
  timeout_seconds: 25
  connect_timeout_seconds: 10
  retries: 3
  backoff_base_seconds: 1
  concurrency: 8
  user_agent: 'CostaRicaJobSearch/1.0 (+personal local job monitoring; contact: set JOB_SEARCH_CONTACT in .env)'
  respect_robots_txt: true
geocoding:
  enabled: false
  provider: nominatim
  google_api_key_env: GOOGLE_MAPS_API_KEY
  nominatim_user_agent: costa-rica-job-search-local
  cache_file: data/geocode_cache.json
verification:
  enabled: true
  max_jobs_per_source: 60
  require_apply_indicator: true
  consecutive_misses_to_expire: 2
alerts:
  enabled: false
  min_score: 75
  email_enabled: false
  slack_enabled: false
  telegram_enabled: false
  priority_employers:
  - Microsoft
  - Amazon
  - AWS
  - Snowflake
  - Cisco
  - Databricks
  - SentinelOne
  - Workday
  - Cohesity
  - ElevenLabs
  - GitLab
  - Grafana Labs
paths:
  database: output/jobs.sqlite
  output_dir: output
  report_file: output/report.html
scoring:
  role_weight: 30
  industry_weight: 20
  seniority_weight: 15
  location_weight: 15
  transferability_weight: 10
  freshness_weight: 10
  high_priority_threshold: 75
search:
  positive_role_keywords:
  - enterprise sales
  - strategic sales
  - strategic account
  - account executive
  - account director
  - sales director
  - sales manager
  - regional sales
  - country manager
  - head of sales
  - customer success
  - customer experience
  - customer service director
  - support director
  - account management
  - partner sales
  - channel sales
  - alliances
  - business development
  - commercial director
  - revenue operations
  - sales operations
  - renewals
  - client success
  - client services
  - professional services sales
  - go-to-market
  - GTM
  - solutions sales
  - cloud sales
  - data sales
  - AI sales
  - gerente de ventas
  - director comercial
  - gerente regional
  - gerente de servicio al cliente
  - director de experiencia del cliente
  - gerente de cuentas
  - gerente de éxito del cliente
  technology_keywords:
  - cloud
  - SaaS
  - enterprise software
  - data platform
  - analytics
  - artificial intelligence
  - generative AI
  - cybersecurity
  - observability
  - DevOps
  - database
  - data warehouse
  - data lakehouse
  - CRM
  - ERP
  - fintech
  - digital transformation
  - customer experience technology
  - Microsoft Azure
  - Databricks
  - lakehouse
  - Spark
  - Snowflake
  - AWS
  - Google Cloud
  - Salesforce
  - Oracle
  - SAP
  - ServiceNow
  priority_1_locations:
  - Tres Ríos
  - La Unión
  - Curridabat
  - San Pedro
  - Montes de Oca
  - Cartago
  - Zona Franca La Lima
  - Calle Blancos
  - Goicoechea
  - Moravia
  priority_2_locations:
  - San José
  - Sabana
  - Rohrmoser
  - Escazú
  - Santa Ana
  - Costa Rica híbrido
  - Costa Rica remoto
  - Offsite Costa Rica
  priority_3_locations:
  - Heredia
  - Belén
  - Barreal
  - San Francisco de Heredia
  - America Free Zone
  - La Aurora
  - Lagunilla
  accepted_remote_regions:
  - Costa Rica
  - Remote Costa Rica
  - LATAM
  - Latin America
  - Spanish LATAM
  - Americas
  - Central America
  - Worldwide
  - Global remote
  - International remote
  - Remote with GMT-6 overlap
  - Remote with EST
  - Remote with CST
  - US business hours
  rejected_location_phrases:
  - US only
  - United States only
  - Must reside in the United States
  - US work authorization required
  - Canada only
  - Europe only
  - EMEA only
  - Mexico only
  - Brazil only
  - Colombia only
  - Argentina only
  - Chile only
  sources:
  - name: amazon
    employer_name: Amazon / AWS
    url: https://www.amazon.jobs/en/locations/costa-rica
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: microsoft
    employer_name: Microsoft
    url: https://jobs.careers.microsoft.com/global/en/search?q=&lc=Costa%20Rica
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: snowflake
    employer_name: Snowflake
    url: https://careers.snowflake.com/us/en/search-results
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: cisco
    employer_name: Cisco
    url: https://jobs.cisco.com/jobs/SearchJobs/?21178=%5B169482%5D&21178_format=6020&listFilterMode=1
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: oracle
    employer_name: Oracle
    url: https://careers.oracle.com/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: sap
    employer_name: SAP
    url: https://jobs.sap.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: databricks
    employer_name: Databricks
    url: https://www.databricks.com/company/careers/open-positions
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: ibm
    employer_name: IBM
    url: https://www.ibm.com/careers/search
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: redhat
    employer_name: Red Hat
    url: https://redhat.wd5.myworkdayjobs.com/jobs
    source_type: employer
    ats: workday
    enabled: true
    rate_limit_per_second: 0.4
  - name: hpe
    employer_name: HPE
    url: https://careers.hpe.com/us/en/search-results
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: cohesity
    employer_name: Cohesity
    url: https://careers.cohesity.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: sentinelone
    employer_name: SentinelOne
    url: https://www.sentinelone.com/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: workday
    employer_name: Workday
    url: https://workday.wd5.myworkdayjobs.com/Workday
    source_type: employer
    ats: workday
    enabled: true
    rate_limit_per_second: 0.4
  - name: equifax
    employer_name: Equifax
    url: https://careers.equifax.com/en/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: experian
    employer_name: Experian
    url: https://jobs.experian.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: accenture
    employer_name: Accenture
    url: https://www.accenture.com/cr-en/careers/jobsearch
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: gft
    employer_name: GFT
    url: https://www.gft.com/int/en/career
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: hcltech
    employer_name: HCLTech
    url: https://www.hcltech.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: dxc
    employer_name: DXC Technology
    url: https://careers.dxc.com/global/en/search-results
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: kyndryl
    employer_name: Kyndryl
    url: https://www.kyndryl.com/us/en/careers/search-jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: nttdata
    employer_name: NTT DATA
    url: https://careers.nttdata.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: foundever
    employer_name: Foundever
    url: https://jobs.foundever.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: concentrix
    employer_name: Concentrix
    url: https://jobs.concentrix.com/global/en/search-results
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: boston_scientific
    employer_name: Boston Scientific
    url: https://jobs.bostonscientific.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: aligntech
    employer_name: Align Technology
    url: https://jobs.aligntech.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: edwards
    employer_name: Edwards Lifesciences
    url: https://www.edwards.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: coloplast
    employer_name: Coloplast
    url: https://careers.coloplast.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: zollner
    employer_name: Zollner Elektronik
    url: https://www.zollner-electronics.com/en/career/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: heraeus
    employer_name: Heraeus
    url: https://jobs.heraeus.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: penumbra
    employer_name: Penumbra
    url: https://www.penumbrainc.com/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: smith_nephew
    employer_name: Smith+Nephew
    url: https://www.smith-nephew.com/en/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: moodys
    employer_name: Moody’s
    url: https://careers.moodys.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: fiserv
    employer_name: Fiserv
    url: https://www.careers.fiserv.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: western_union
    employer_name: Western Union
    url: https://careers.westernunion.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: tradestation
    employer_name: TradeStation
    url: https://careers.tradestation.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: smarsh
    employer_name: Smarsh
    url: https://www.smarsh.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: intel
    employer_name: Intel
    url: https://jobs.intel.com/en/search-jobs/Costa%20Rica/599/2/3624060/10/9/50/2
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: elevenlabs
    employer_name: ElevenLabs
    url: https://elevenlabs.io/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: gitlab
    employer_name: GitLab
    url: https://about.gitlab.com/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: automattic
    employer_name: Automattic
    url: https://automattic.com/work-with-us/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: canonical
    employer_name: Canonical
    url: https://canonical.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: grafana
    employer_name: Grafana Labs
    url: https://grafana.com/about/careers/open-positions/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: zapier
    employer_name: Zapier
    url: https://zapier.com/jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: deel
    employer_name: Deel
    url: https://www.deel.com/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: remote_com
    employer_name: Remote
    url: https://remote.com/openings
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: oyster
    employer_name: Oyster HR
    url: https://www.oysterhr.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: docker
    employer_name: Docker
    url: https://www.docker.com/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: elastic
    employer_name: Elastic
    url: https://jobs.elastic.co/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: cloudflare
    employer_name: Cloudflare
    url: https://www.cloudflare.com/careers/jobs/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: hubspot
    employer_name: HubSpot
    url: https://www.hubspot.com/careers/jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: twilio
    employer_name: Twilio
    url: https://www.twilio.com/en-us/company/jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: atlassian
    employer_name: Atlassian
    url: https://www.atlassian.com/company/careers/all-jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: doit
    employer_name: DoiT
    url: https://careers.doit.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: aiven
    employer_name: Aiven
    url: https://aiven.io/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: confluent
    employer_name: Confluent
    url: https://careers.confluent.io/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: mongodb
    employer_name: MongoDB
    url: https://www.mongodb.com/company/careers/jobs
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: redis
    employer_name: Redis
    url: https://redis.io/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: dbt_labs
    employer_name: dbt Labs
    url: https://www.getdbt.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: snyk
    employer_name: Snyk
    url: https://snyk.io/careers/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: datadog
    employer_name: Datadog
    url: https://careers.datadoghq.com/
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: collibra
    employer_name: Collibra
    url: https://www.collibra.com/company/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: fivetran
    employer_name: Fivetran
    url: https://www.fivetran.com/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: airbyte
    employer_name: Airbyte
    url: https://airbyte.com/company/careers
    source_type: employer
    ats: auto
    enabled: true
    rate_limit_per_second: 0.4
  - name: near
    employer_name: Near
    url: https://www.hirewithnear.com/find-a-job
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: hirelatam
    employer_name: HireLATAM
    url: https://hirelatam.com/jobs
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: somewhere
    employer_name: Somewhere
    url: https://jobs.somewhere.com/
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: crossover
    employer_name: Crossover
    url: https://www.crossover.com/jobs
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: bairesdev
    employer_name: BairesDev
    url: https://jobs.bairesdev.com/
    source_type: recruiter
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: andela
    employer_name: Andela
    url: https://www.andela.com/for-talent
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: turing
    employer_name: Turing
    url: https://www.turing.com/jobs
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: revelo
    employer_name: Revelo
    url: https://careers.revelo.com/
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: tecla
    employer_name: TECLA
    url: https://www.tecla.io/
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: terminal
    employer_name: Terminal
    url: https://www.terminal.io/talent
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: toptal
    employer_name: Toptal
    url: https://www.toptal.com/talent/apply
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: braintrust
    employer_name: Braintrust
    url: https://www.usebraintrust.com/talent
    source_type: talent_network
    ats: auto
    enabled: true
    rate_limit_per_second: 0.3
  - name: wellfound
    employer_name: Wellfound
    url: https://wellfound.com/jobs
    source_type: job_board
    ats: auto
    enabled: true
    rate_limit_per_second: 0.25
  - name: himalayas
    employer_name: Himalayas
    url: https://himalayas.app/jobs
    source_type: job_board
    ats: auto
    enabled: true
    rate_limit_per_second: 0.25
  - name: weworkremotely
    employer_name: We Work Remotely
    url: https://weworkremotely.com/remote-jobs.rss
    source_type: job_board
    ats: rss
    enabled: true
    rate_limit_per_second: 0.25
    api_url: https://weworkremotely.com/remote-jobs.rss
  - name: remoteok
    employer_name: Remote OK
    url: https://remoteok.com/
    source_type: job_board
    ats: remoteok
    enabled: true
    rate_limit_per_second: 0.25
    api_url: https://remoteok.com/api
  - name: jobgether
    employer_name: Jobgether
    url: https://jobgether.com/
    source_type: job_board
    ats: auto
    enabled: true
    rate_limit_per_second: 0.25

```

## `job_search/eligibility.py`

```python
from __future__ import annotations

from .config import AppConfig
from .models import Eligibility, JobPosting, JobStatus, WorkplaceType
from .text import fold_text


def classify_eligibility(job: JobPosting, config: AppConfig) -> JobPosting:
    location = fold_text(job.location_text)
    text = fold_text(f"{job.location_text or ''} {job.description or ''} {job.requirements or ''}")

    for phrase in config.search.rejected_location_phrases:
        if fold_text(phrase) in text:
            job.costa_rica_eligible = Eligibility.NO
            job.eligibility_reason = f"Restricción explícita detectada: {phrase}"
            job.rejection_reason = job.eligibility_reason
            job.status = JobStatus.REJECTED
            return job

    if any(term in text for term in ["relocation required", "must relocate", "requiere reubicacion"]):
        if "costa rica" not in text:
            job.costa_rica_eligible = Eligibility.NO
            job.eligibility_reason = "Requiere reubicación fuera de Costa Rica"
            job.rejection_reason = job.eligibility_reason
            job.status = JobStatus.REJECTED
            return job

    cr_terms = [
        "costa rica",
        "tres rios",
        "la union",
        "curridabat",
        "san jose",
        "cartago",
        "heredia",
        "escazu",
        "santa ana",
    ]
    if any(term in text for term in cr_terms):
        job.costa_rica_eligible = Eligibility.YES
        job.eligibility_reason = "La publicación menciona Costa Rica o una ubicación local aceptada"
        job.status = JobStatus.ACTIVE
        return job

    accepted_regions = [fold_text(item) for item in config.search.accepted_remote_regions]
    region_match = next((item for item in accepted_regions if item in text), None)
    if job.workplace_type == WorkplaceType.REMOTE and region_match:
        if region_match in {"latam", "latin america", "americas", "worldwide", "global remote", "international remote"}:
            job.costa_rica_eligible = Eligibility.REVIEW
            job.eligibility_reason = f"Remoto regional ({region_match}) sin lista inequívoca de países"
            job.remote_region = region_match
            job.status = JobStatus.REVIEW
        else:
            job.costa_rica_eligible = Eligibility.YES
            job.eligibility_reason = f"Remoto compatible: {region_match}"
            job.remote_region = region_match
            job.status = JobStatus.ACTIVE
        return job

    if job.workplace_type == WorkplaceType.REMOTE:
        job.costa_rica_eligible = Eligibility.REVIEW
        job.eligibility_reason = "El puesto es remoto, pero no publica una región de contratación verificable"
        job.status = JobStatus.REVIEW
        return job

    if any(term in location for term in ["americas", "latam", "latin america"]):
        job.costa_rica_eligible = Eligibility.REVIEW
        job.eligibility_reason = "La ubicación regional requiere confirmación manual"
        job.status = JobStatus.REVIEW
        return job

    if not location:
        job.costa_rica_eligible = Eligibility.REVIEW
        job.eligibility_reason = "Ubicación no publicada"
        job.status = JobStatus.REVIEW
        return job

    job.costa_rica_eligible = Eligibility.NO
    job.eligibility_reason = "La ubicación publicada no demuestra compatibilidad con residencia en Costa Rica"
    job.rejection_reason = job.eligibility_reason
    job.status = JobStatus.REJECTED
    return job

```

## `job_search/exporting.py`

```python
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import AppConfig
from .models import Eligibility, JobPosting, JobStatus, SourceType, WorkplaceType


def _frame(jobs: list[JobPosting]) -> pd.DataFrame:
    rows = [job.export_dict() for job in jobs]
    frame = pd.DataFrame(rows)
    if frame.empty:
        return frame
    preferred = list(JobPosting.model_fields.keys())
    preferred = [column for column in preferred if column != "raw" and column in frame.columns]
    extras = [column for column in frame.columns if column not in preferred]
    frame = frame[preferred + extras]
    return frame.fillna("no publicado")


def _write(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_csv(path, index=False, encoding="utf-8")


def export_jobs(jobs: list[JobPosting], config: AppConfig) -> dict[str, Path]:
    output = Path(config.paths.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    active = [job for job in jobs if job.status in {JobStatus.ACTIVE, JobStatus.REVIEW}]
    files: dict[str, tuple[Path, list[JobPosting]]] = {
        "all": (output / "jobs_all.csv", jobs),
        "high_priority": (
            output / "jobs_high_priority.csv",
            [job for job in active if job.match_score >= config.scoring.high_priority_threshold],
        ),
        "remote_cr_eligible": (
            output / "jobs_remote_cr_eligible.csv",
            [job for job in active if job.workplace_type == WorkplaceType.REMOTE and job.costa_rica_eligible == Eligibility.YES],
        ),
        "near_tres_rios": (
            output / "jobs_near_tres_rios.csv",
            [job for job in active if job.estimated_commute_category in {"Muy cerca", "Cerca"}],
        ),
        "recruiters": (
            output / "jobs_recruiters.csv",
            [job for job in active if job.source_type in {SourceType.RECRUITER, SourceType.TALENT_NETWORK}],
        ),
        "review_required": (
            output / "jobs_review_required.csv",
            [job for job in jobs if job.status == JobStatus.REVIEW or job.costa_rica_eligible == Eligibility.REVIEW],
        ),
    }
    result: dict[str, Path] = {}
    for name, (path, subset) in files.items():
        _write(_frame(subset), path)
        result[name] = path
    return result

```

## `job_search/http.py`

```python
from __future__ import annotations

import asyncio
import logging
import random
import time
from collections import defaultdict
from urllib.parse import urlsplit
from urllib.robotparser import RobotFileParser
from typing import Any

import httpx

from .config import AppConfig

logger = logging.getLogger(__name__)


class HttpError(RuntimeError):
    pass


class AsyncHttpClient:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        timeout = httpx.Timeout(
            config.http.timeout_seconds,
            connect=config.http.connect_timeout_seconds,
        )
        self._client = httpx.AsyncClient(
            timeout=timeout,
            follow_redirects=True,
            headers={"User-Agent": config.http.user_agent, "Accept-Language": "en-US,en;q=0.8,es;q=0.6"},
        )
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._last_request: dict[str, float] = defaultdict(float)
        self._robots: dict[str, RobotFileParser | None] = {}

    async def __aenter__(self) -> "AsyncHttpClient":
        return self

    async def __aexit__(self, *args: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._client.aclose()

    async def _respect_rate_limit(self, url: str, rate_limit_per_second: float) -> None:
        if rate_limit_per_second <= 0:
            return
        host = urlsplit(url).netloc
        interval = 1.0 / rate_limit_per_second
        async with self._locks[host]:
            elapsed = time.monotonic() - self._last_request[host]
            if elapsed < interval:
                await asyncio.sleep(interval - elapsed)
            self._last_request[host] = time.monotonic()

    async def allowed_by_robots(self, url: str) -> bool:
        if not self.config.http.respect_robots_txt:
            return True
        parts = urlsplit(url)
        root = f"{parts.scheme}://{parts.netloc}"
        if root not in self._robots:
            parser = RobotFileParser()
            robots_url = f"{root}/robots.txt"
            parser.set_url(robots_url)
            try:
                response = await self._client.get(robots_url)
                if response.status_code >= 400:
                    self._robots[root] = None
                else:
                    parser.parse(response.text.splitlines())
                    self._robots[root] = parser
            except httpx.HTTPError:
                self._robots[root] = None
        cached_parser = self._robots[root]
        return True if cached_parser is None else cached_parser.can_fetch(self.config.http.user_agent, url)

    async def request(
        self,
        method: str,
        url: str,
        *,
        rate_limit_per_second: float = 0.5,
        check_robots: bool = False,
        **kwargs: Any,
    ) -> httpx.Response:
        if check_robots and not await self.allowed_by_robots(url):
            raise HttpError(f"robots.txt does not allow fetching {url}")

        retries = self.config.http.retries
        last_error: Exception | None = None
        for attempt in range(retries + 1):
            await self._respect_rate_limit(url, rate_limit_per_second)
            try:
                response = await self._client.request(method, url, **kwargs)
                if response.status_code in {429, 500, 502, 503, 504}:
                    retry_after = response.headers.get("Retry-After")
                    if attempt < retries:
                        delay = float(retry_after) if retry_after and retry_after.isdigit() else self.config.http.backoff_base_seconds * (2**attempt)
                        await asyncio.sleep(delay + random.uniform(0, 0.3))
                        continue
                response.raise_for_status()
                return response
            except (httpx.HTTPError, ValueError) as exc:
                last_error = exc
                if attempt >= retries:
                    break
                delay = self.config.http.backoff_base_seconds * (2**attempt)
                await asyncio.sleep(delay + random.uniform(0, 0.3))
        raise HttpError(f"Request failed after retries: {method} {url}: {last_error}")

    async def get_text(self, url: str, **kwargs: Any) -> str:
        response = await self.request("GET", url, **kwargs)
        return response.text

    async def get_json(self, url: str, **kwargs: Any) -> object:
        response = await self.request("GET", url, **kwargs)
        return response.json()

    async def post_json(self, url: str, payload: object, **kwargs: Any) -> object:
        response = await self.request("POST", url, json=payload, **kwargs)
        return response.json()

```

## `job_search/linkedin.py`

```python
from __future__ import annotations

from urllib.parse import quote_plus

BASE_ROLES = [
    '"Enterprise Account Executive"', '"Strategic Account Executive"', '"Sales Director"',
    '"Regional Sales Manager"', '"Customer Success Director"', '"Account Director"',
]
BASE_TECH = ["cloud", "SaaS", "data", "AI", "analytics", "cybersecurity"]
BASE_LOCATION = ['"Costa Rica"', "LATAM", '"Latin America"', "Americas", "Remote"]


def _or(items: list[str]) -> str:
    return "(" + " OR ".join(items) + ")"


def linkedin_queries() -> dict[str, str]:
    queries = {
        "empresa_final": f"{_or(BASE_ROLES)} AND {_or(BASE_TECH)} AND {_or(BASE_LOCATION)} NOT recruiter NOT staffing",
        "recruiter": f"{_or(BASE_ROLES)} AND {_or(BASE_LOCATION)} AND (recruiter OR staffing OR \"talent partner\")",
        "remoto_latam": f"{_or(BASE_ROLES)} AND (LATAM OR \"Latin America\" OR Americas) AND (Remote OR remoto)",
        "customer_success": f"(\"Customer Success Director\" OR \"Customer Success Manager\" OR \"Client Success\" OR \"Customer Experience Director\") AND {_or(BASE_LOCATION)}",
        "sales_leadership": f"(\"Sales Director\" OR \"Head of Sales\" OR \"Regional Sales Manager\" OR \"Country Manager\" OR \"Commercial Director\") AND {_or(BASE_LOCATION)}",
        "data_ai": f"{_or(BASE_ROLES)} AND (Databricks OR lakehouse OR Spark OR Snowflake OR \"data platform\" OR AI) AND {_or(BASE_LOCATION)}",
        "cloud": f"{_or(BASE_ROLES)} AND (Azure OR AWS OR \"Google Cloud\" OR cloud) AND {_or(BASE_LOCATION)}",
        "ciberseguridad": f"{_or(BASE_ROLES)} AND (cybersecurity OR security OR observability OR SentinelOne OR Snyk) AND {_or(BASE_LOCATION)}",
    }
    return queries


def linkedin_search_urls() -> dict[str, str]:
    return {
        name: f"https://www.linkedin.com/jobs/search/?keywords={quote_plus(query)}"
        for name, query in linkedin_queries().items()
    }

```

## `job_search/location.py`

```python
from __future__ import annotations

import json
import math
import os
from pathlib import Path

from geopy.geocoders import GoogleV3, Nominatim

from .config import AppConfig
from .models import JobPosting, WorkplaceType
from .text import fold_text

BASE_COORDINATES = (9.9066, -83.9876)

# Approximate geographic centroids, used only for straight-line distance classification.
KNOWN_COORDINATES: dict[str, tuple[float, float]] = {
    "tres rios": (9.9066, -83.9876),
    "la union": (9.9210, -83.9910),
    "curridabat": (9.9118, -84.0341),
    "san pedro": (9.9330, -84.0500),
    "montes de oca": (9.9360, -84.0470),
    "cartago": (9.8644, -83.9194),
    "la lima": (9.8830, -83.9430),
    "calle blancos": (9.9510, -84.0660),
    "goicoechea": (9.9560, -84.0530),
    "moravia": (9.9610, -84.0480),
    "san jose": (9.9281, -84.0907),
    "sabana": (9.9361, -84.1115),
    "rohrmoser": (9.9430, -84.1280),
    "escazu": (9.9180, -84.1390),
    "santa ana": (9.9320, -84.1820),
    "heredia": (9.9981, -84.1170),
    "belen": (9.9790, -84.1850),
    "barreal": (9.9930, -84.1510),
    "san francisco de heredia": (10.0020, -84.1290),
    "america free zone": (9.9920, -84.1570),
    "la aurora": (9.9980, -84.1690),
    "lagunilla": (10.0050, -84.1430),
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return radius * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def commute_category(distance: float | None, workplace: WorkplaceType) -> str | None:
    if workplace == WorkplaceType.REMOTE:
        return "Remote"
    if distance is None:
        return None
    if distance <= 12:
        return "Muy cerca"
    if distance <= 22:
        return "Cerca"
    if distance <= 35:
        return "Moderado"
    return "Lejos"


class Geocoder:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.cache_path = Path(config.geocoding.cache_file)
        self.cache: dict[str, list[float]] = {}
        if self.cache_path.exists():
            try:
                self.cache = json.loads(self.cache_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                self.cache = {}
        self.nominatim = None
        self.google = None
        if config.geocoding.enabled and config.geocoding.provider == "nominatim":
            self.nominatim = Nominatim(user_agent=config.geocoding.nominatim_user_agent, timeout=15)
        elif config.geocoding.enabled and config.geocoding.provider == "google":
            api_key = os.getenv(config.geocoding.google_api_key_env)
            if api_key:
                self.google = GoogleV3(api_key=api_key, timeout=15)

    def coordinates_for(self, location_text: str | None) -> tuple[float, float] | None:
        folded = fold_text(location_text)
        for name, coordinates in KNOWN_COORDINATES.items():
            if name in folded:
                return coordinates
        if not folded or not self.config.geocoding.enabled:
            return None
        if folded in self.cache:
            lat, lon = self.cache[folded]
            return float(lat), float(lon)
        geocoder = self.nominatim or self.google
        if geocoder:
            result = geocoder.geocode(f"{location_text}, Costa Rica", exactly_one=True)
            if result:
                coordinates = (float(result.latitude), float(result.longitude))
                self.cache[folded] = [coordinates[0], coordinates[1]]
                self._save_cache()
                return coordinates
        return None

    def _save_cache(self) -> None:
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps(self.cache, indent=2), encoding="utf-8")

    def enrich(self, job: JobPosting) -> JobPosting:
        if job.workplace_type == WorkplaceType.REMOTE:
            job.estimated_commute_category = "Remote"
            return job
        coordinates = None
        if job.latitude is not None and job.longitude is not None:
            coordinates = (job.latitude, job.longitude)
        else:
            coordinates = self.coordinates_for(job.location_text)
            if coordinates:
                job.latitude, job.longitude = coordinates
        if coordinates:
            distance = haversine_km(*BASE_COORDINATES, *coordinates)
            job.distance_from_tres_rios_km = round(distance, 1)
        job.estimated_commute_category = commute_category(job.distance_from_tres_rios_km, job.workplace_type)
        return job

```

## `job_search/logging_setup.py`

```python
from __future__ import annotations

import logging
import sys

from pythonjsonlogger.json import JsonFormatter


def configure_logging(level: str = "INFO", json_logs: bool = True) -> None:
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))
    handler = logging.StreamHandler(sys.stdout)
    if json_logs:
        handler.setFormatter(JsonFormatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
    else:
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    root.addHandler(handler)

```

## `job_search/models.py`

```python
from __future__ import annotations

from datetime import date, datetime, timezone
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SourceType(StrEnum):
    EMPLOYER = "employer"
    RECRUITER = "recruiter"
    TALENT_NETWORK = "talent_network"
    JOB_BOARD = "job_board"


class WorkplaceType(StrEnum):
    ONSITE = "onsite"
    HYBRID = "hybrid"
    REMOTE = "remote"
    UNKNOWN = "unknown"


class Eligibility(StrEnum):
    YES = "yes"
    NO = "no"
    REVIEW = "review"


class JobStatus(StrEnum):
    ACTIVE = "active"
    EXPIRED = "expired"
    REJECTED = "rejected"
    REVIEW = "review"


class JobPosting(BaseModel):
    """Canonical representation used by all source adapters and exports."""

    model_config = ConfigDict(str_strip_whitespace=True, validate_assignment=True)

    id: str | None = None
    source: str
    source_type: SourceType
    employer_name: str | None = None
    legal_employer_or_eor: str | None = None
    title: str
    normalized_title: str | None = None
    department: str | None = None
    seniority: str | None = None
    employment_type: str | None = None
    workplace_type: WorkplaceType = WorkplaceType.UNKNOWN
    country: str | None = None
    city: str | None = None
    location_text: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    distance_from_tres_rios_km: float | None = None
    estimated_commute_category: str | None = None
    remote_region: str | None = None
    costa_rica_eligible: Eligibility = Eligibility.REVIEW
    eligibility_reason: str | None = None
    contractor_or_employee: str | None = None
    salary_min: float | None = None
    salary_max: float | None = None
    salary_currency: str | None = None
    compensation_period: str | None = None
    commission_or_ote: str | None = None
    description: str | None = None
    requirements: str | None = None
    technologies: list[str] = Field(default_factory=list)
    language_requirements: list[str] = Field(default_factory=list)
    posted_date: date | None = None
    closing_date: date | None = None
    first_seen: datetime = Field(default_factory=utcnow)
    last_seen: datetime = Field(default_factory=utcnow)
    application_url: str
    canonical_url: str | None = None
    source_job_id: str | None = None
    recruiter_name: str | None = None
    recruiter_company: str | None = None
    match_score: float = 0.0
    location_score: float = 0.0
    role_score: float = 0.0
    industry_score: float = 0.0
    seniority_score: float = 0.0
    remote_eligibility_score: float = 0.0
    transferability_score: float = 0.0
    freshness_score: float = 0.0
    rejection_reason: str | None = None
    status: JobStatus = JobStatus.REVIEW
    verification_status: str | None = None
    verification_checked_at: datetime | None = None
    secondary_sources: list[str] = Field(default_factory=list)
    alternate_urls: list[str] = Field(default_factory=list)
    raw: dict[str, Any] = Field(default_factory=dict, exclude=True)

    @field_validator("application_url", "canonical_url", mode="before")
    @classmethod
    def stringify_urls(cls, value: Any) -> Any:
        if isinstance(value, HttpUrl):
            return str(value)
        return value

    @field_validator("salary_min", "salary_max", "match_score", mode="before")
    @classmethod
    def finite_numbers(cls, value: Any) -> Any:
        if value in ("", "not published", "no publicado"):
            return None
        return value

    def searchable_text(self) -> str:
        parts = [
            self.title,
            self.department or "",
            self.description or "",
            self.requirements or "",
            self.location_text or "",
            " ".join(self.technologies),
        ]
        return " ".join(parts).lower()

    def export_dict(self) -> dict[str, Any]:
        data = self.model_dump(exclude={"raw"}, mode="json")
        data["technologies"] = "; ".join(self.technologies)
        data["language_requirements"] = "; ".join(self.language_requirements)
        data["secondary_sources"] = "; ".join(self.secondary_sources)
        data["alternate_urls"] = "; ".join(self.alternate_urls)
        return data


class RunSummary(BaseModel):
    run_id: str
    started_at: datetime
    finished_at: datetime | None = None
    sources_attempted: int = 0
    sources_succeeded: int = 0
    sources_failed: int = 0
    jobs_fetched: int = 0
    jobs_after_dedupe: int = 0
    jobs_active: int = 0
    jobs_rejected: int = 0
    jobs_review: int = 0
    new_high_priority: int = 0
    errors: list[str] = Field(default_factory=list)

```

## `job_search/normalization.py`

```python
from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Any

from dateutil import parser as date_parser

from .models import JobPosting, WorkplaceType
from .text import canonicalize_url, extract_languages, extract_technologies, fold_text, normalize_title


def parse_date(value: Any) -> date | None:
    if value in (None, "", 0):
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, (int, float)):
        # Lever uses epoch milliseconds.
        timestamp = float(value)
        if timestamp > 10_000_000_000:
            timestamp /= 1000
        return datetime.fromtimestamp(timestamp, tz=timezone.utc).date()
    try:
        parsed: datetime = date_parser.parse(str(value))
        return parsed.date()
    except (ValueError, TypeError, OverflowError):
        return None


def infer_workplace_type(text: str) -> WorkplaceType:
    value = fold_text(text)
    if re.search(r"\b(hybrid|hibrid[oa])\b", value):
        return WorkplaceType.HYBRID
    if re.search(r"\b(remote|remoto|work from home|distributed|anywhere)\b", value):
        return WorkplaceType.REMOTE
    if re.search(r"\b(on[- ]?site|presencial|office based|in office)\b", value):
        return WorkplaceType.ONSITE
    return WorkplaceType.UNKNOWN


def infer_seniority(title: str, description: str = "") -> str | None:
    value = fold_text(f"{title} {description[:1000]}")
    levels = [
        ("executive", ["vice president", "vp ", "chief ", "c-level"]),
        ("director", ["director", "head of", "country manager", "site director"]),
        ("senior_manager", ["senior manager", "regional manager", "general manager"]),
        ("manager", ["manager", "gerente"]),
        ("senior_individual_contributor", ["senior", "strategic", "enterprise", "principal"]),
        ("entry_level", ["junior", "entry level", "associate", "sdr", "bdr"]),
    ]
    for level, terms in levels:
        if any(term in value for term in terms):
            return level
    return None


def infer_employment_relationship(text: str) -> tuple[str | None, str | None]:
    value = fold_text(text)
    eor = None
    relationship = None
    if any(term in value for term in ["employer of record", "eor", "deel", "remote.com", "oyster"]):
        eor = "Probable Employer of Record (verify contract entity)"
    if any(term in value for term in ["independent contractor", "contractor", "b2b contract", "contract basis"]):
        relationship = "contractor"
    elif any(term in value for term in ["full-time employee", "permanent employee", "employment contract"]):
        relationship = "employee"
    return relationship, eor


def normalize_job(job: JobPosting, technology_keywords: list[str]) -> JobPosting:
    job.normalized_title = normalize_title(job.title)
    job.canonical_url = canonicalize_url(job.canonical_url or job.application_url)
    combined = job.searchable_text()
    if job.workplace_type == WorkplaceType.UNKNOWN:
        job.workplace_type = infer_workplace_type(f"{job.location_text or ''} {combined[:3000]}")
    if not job.seniority:
        job.seniority = infer_seniority(job.title, job.description or "")
    if not job.technologies:
        job.technologies = extract_technologies(combined, technology_keywords)
    if not job.language_requirements:
        job.language_requirements = extract_languages(combined)
    relationship, eor = infer_employment_relationship(combined)
    job.contractor_or_employee = job.contractor_or_employee or relationship
    job.legal_employer_or_eor = job.legal_employer_or_eor or eor
    return job

```

## `job_search/pipeline.py`

```python
from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .alerts import send_alerts
from .config import AppConfig, SourceConfig
from .db import Database
from .dedupe import deduplicate_jobs
from .eligibility import classify_eligibility
from .exporting import export_jobs
from .http import AsyncHttpClient
from .location import Geocoder
from .models import JobPosting, JobStatus, RunSummary, WorkplaceType
from .normalization import normalize_job
from .reporting import generate_report
from .scoring import score_job
from .sources import SourceContext, build_source
from .verification import verify_jobs

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class PipelineResult:
    summary: RunSummary
    jobs: list[JobPosting] = field(default_factory=list)
    view_jobs: list[JobPosting] = field(default_factory=list)
    new_jobs: list[JobPosting] = field(default_factory=list)
    expired_jobs: list[JobPosting] = field(default_factory=list)
    output_files: dict[str, str] = field(default_factory=dict)


def select_sources(config: AppConfig, source_filter: str | None) -> list[SourceConfig]:
    sources = [source for source in config.search.sources if source.enabled]
    if not source_filter:
        return sources
    needle = source_filter.casefold()
    return [
        source for source in sources
        if needle in source.name.casefold() or needle in (source.employer_name or "").casefold()
    ]


def apply_view_filter(jobs: list[JobPosting], remote_only: bool, near_tres_rios: bool) -> list[JobPosting]:
    result = jobs
    if remote_only:
        result = [job for job in result if job.workplace_type == WorkplaceType.REMOTE]
    if near_tres_rios:
        result = [job for job in result if job.estimated_commute_category in {"Muy cerca", "Cerca"}]
    return result


async def _fetch_one(
    source_config: SourceConfig,
    config: AppConfig,
    http: AsyncHttpClient,
    max_pages: int,
    semaphore: asyncio.Semaphore,
) -> tuple[str, list[JobPosting], str | None]:
    async with semaphore:
        try:
            adapter = await build_source(SourceContext(source=source_config, app_config=config, http=http))
            jobs = await adapter.fetch(max_pages=source_config.max_pages or max_pages)
            logger.info("source_completed", extra={"source": source_config.name, "jobs": len(jobs), "ats": adapter.source.ats})
            return source_config.name, jobs, None
        except Exception as exc:
            logger.error("source_failed", extra={"source": source_config.name, "error": str(exc)})
            return source_config.name, [], str(exc)


def _process_jobs(jobs: list[JobPosting], config: AppConfig, geocoder: Geocoder) -> list[JobPosting]:
    processed: list[JobPosting] = []
    for job in jobs:
        try:
            normalize_job(job, config.search.technology_keywords)
            classify_eligibility(job, config)
            geocoder.enrich(job)
            score_job(job, config)
            if job.role_score < 7.5 and job.status != JobStatus.EXPIRED:
                job.status = JobStatus.REJECTED
                job.rejection_reason = job.rejection_reason or "Baja coincidencia con ventas enterprise, liderazgo comercial o customer success"
            processed.append(job)
        except Exception as exc:
            logger.error("job_normalization_failed", extra={"source": job.source, "title": job.title, "error": str(exc)})
    return processed


async def run_pipeline(
    config: AppConfig,
    *,
    source_filter: str | None = None,
    remote_only: bool = False,
    near_tres_rios: bool = False,
    dry_run: bool = False,
    max_pages: int = 3,
) -> PipelineResult:
    sources = select_sources(config, source_filter)
    now = datetime.now(timezone.utc)
    database = None if dry_run else Database(config.paths.database)
    summary = database.start_run() if database else RunSummary(run_id="dry-run", started_at=now)
    summary.sources_attempted = len(sources)

    if not sources:
        summary.errors.append(f"No source matched filter: {source_filter}")
        summary.finished_at = datetime.now(timezone.utc)
        return PipelineResult(summary=summary)

    geocoder = Geocoder(config)
    async with AsyncHttpClient(config) as http:
        semaphore = asyncio.Semaphore(config.http.concurrency)
        results = await asyncio.gather(
            *(_fetch_one(source, config, http, max_pages, semaphore) for source in sources)
        )
        successful_sources: list[str] = []
        fetched: list[JobPosting] = []
        for source_name, jobs, error in results:
            if error:
                summary.sources_failed += 1
                summary.errors.append(f"{source_name}: {error}")
            else:
                summary.sources_succeeded += 1
                successful_sources.append(source_name)
                fetched.extend(jobs)
        summary.jobs_fetched = len(fetched)

        processed = _process_jobs(fetched, config, geocoder)
        candidates_for_verification = [job for job in processed if job.status != JobStatus.REJECTED]
        await verify_jobs(candidates_for_verification, http, config)
        for job in processed:
            score_job(job, config)

    deduplicated = deduplicate_jobs(processed)
    from .dedupe import stable_job_key
    for job in deduplicated:
        job.id = stable_job_key(job)
    summary.jobs_after_dedupe = len(deduplicated)
    summary.jobs_active = sum(job.status == JobStatus.ACTIVE for job in deduplicated)
    summary.jobs_rejected = sum(job.status in {JobStatus.REJECTED, JobStatus.EXPIRED} for job in deduplicated)
    summary.jobs_review = sum(job.status == JobStatus.REVIEW for job in deduplicated)
    view_jobs = apply_view_filter(deduplicated, remote_only, near_tres_rios)

    result = PipelineResult(summary=summary, jobs=deduplicated, view_jobs=view_jobs)
    if dry_run:
        summary.finished_at = datetime.now(timezone.utc)
        return result

    assert database is not None
    new_keys = database.upsert_jobs(summary.run_id, deduplicated)
    expired_keys = database.mark_missing(
        summary.run_id,
        successful_sources,
        config.verification.consecutive_misses_to_expire,
    )
    all_jobs = database.load_jobs(include_expired=True)
    new_jobs = database.load_jobs_by_keys(new_keys)
    expired_jobs = database.load_jobs_by_keys(expired_keys)
    alert_jobs = send_alerts(new_jobs, config)
    if alert_jobs:
        # stable keys for alerts are deterministic and may be reconstructed safely.
        database.mark_alerted(stable_job_key(job) for job in alert_jobs)
    summary.new_high_priority = sum(
        job.match_score >= config.scoring.high_priority_threshold for job in new_jobs
    )
    exported = export_jobs(all_jobs, config)
    report_path = generate_report(all_jobs, config, new_jobs=new_jobs, expired_jobs=expired_jobs)
    summary.finished_at = datetime.now(timezone.utc)
    database.finish_run(summary)

    result.jobs = all_jobs
    result.view_jobs = apply_view_filter(all_jobs, remote_only, near_tres_rios)
    result.new_jobs = new_jobs
    result.expired_jobs = expired_jobs
    result.output_files = {name: str(path) for name, path in exported.items()}
    result.output_files["report"] = str(report_path)
    result.output_files["database"] = config.paths.database
    return result


async def test_source(config: AppConfig, source_name: str, max_pages: int = 1) -> list[JobPosting]:
    sources = select_sources(config, source_name)
    if not sources:
        raise ValueError(f"Source not found: {source_name}")
    source = sources[0]
    geocoder = Geocoder(config)
    async with AsyncHttpClient(config) as http:
        adapter = await build_source(SourceContext(source=source, app_config=config, http=http))
        jobs = await adapter.fetch(max_pages=max_pages)
        processed = _process_jobs(jobs, config, geocoder)
        await verify_jobs([job for job in processed if job.status != JobStatus.REJECTED], http, config)
        for job in processed:
            score_job(job, config)
        return deduplicate_jobs(processed)

```

## `job_search/reporting.py`

```python
from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from jinja2 import Environment, select_autoescape

from .config import AppConfig
from .models import Eligibility, JobPosting, JobStatus, SourceType, WorkplaceType

TEMPLATE = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Reporte de oportunidades laborales</title>
<style>
body{font-family:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;margin:0;background:#f6f7f9;color:#17202a}main{max-width:1280px;margin:auto;padding:28px}.hero,.card{background:white;border:1px solid #e5e7eb;border-radius:14px;padding:22px;margin-bottom:18px}.metrics{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}.metric{background:#f8fafc;border-radius:10px;padding:14px}.metric strong{display:block;font-size:1.55rem}.table-wrap{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:10px;border-bottom:1px solid #e5e7eb;vertical-align:top}th{background:#f8fafc;position:sticky;top:0}.score{font-weight:700}.pill{display:inline-block;border:1px solid #cbd5e1;border-radius:999px;padding:2px 8px;font-size:12px}a{color:#075985}.muted{color:#64748b}.good{color:#166534}.warn{color:#92400e}.bad{color:#991b1b}</style>
</head>
<body><main>
<section class="hero"><h1>Monitor de oportunidades laborales</h1><p class="muted">Generado: {{ generated_at }}. Las distancias son geográficas; no representan duración de manejo ni tráfico.</p>
<div class="metrics">
<div class="metric"><strong>{{ metrics.total }}</strong>Total</div>
<div class="metric"><strong>{{ metrics.active }}</strong>Activas</div>
<div class="metric"><strong>{{ metrics.high }}</strong>Score ≥ 75</div>
<div class="metric"><strong>{{ metrics.remote }}</strong>Remotas CR confirmadas</div>
<div class="metric"><strong>{{ metrics.near }}</strong>Muy cerca / cerca</div>
<div class="metric"><strong>{{ metrics.review }}</strong>Revisión manual</div>
</div></section>
{% macro job_table(title, rows) -%}
<section class="card"><h2>{{ title }}</h2><div class="table-wrap"><table><thead><tr><th>Score</th><th>Puesto</th><th>Empresa</th><th>Ubicación</th><th>Modalidad</th><th>Elegibilidad</th><th>Publicación</th><th>Fuente</th><th>Aplicar</th></tr></thead><tbody>
{% for job in rows %}<tr><td class="score">{{ '%.1f'|format(job.match_score) }}</td><td>{{ job.title }}</td><td>{{ job.employer_name or 'no publicado' }}</td><td>{{ job.location_text or 'no publicado' }}{% if job.distance_from_tres_rios_km is not none %}<br><span class="muted">{{ job.distance_from_tres_rios_km }} km · {{ job.estimated_commute_category }}</span>{% endif %}</td><td><span class="pill">{{ job.workplace_type.value }}</span></td><td>{{ job.costa_rica_eligible.value }}<br><span class="muted">{{ job.eligibility_reason or '' }}</span></td><td>{{ job.posted_date or 'no publicado' }}</td><td>{{ job.source }}</td><td><a href="{{ job.application_url }}" target="_blank" rel="noopener noreferrer">Abrir</a></td></tr>{% else %}<tr><td colspan="9">Sin resultados.</td></tr>{% endfor %}
</tbody></table></div></section>{%- endmacro %}
{{ job_table('Mejores 20 oportunidades', top_jobs) }}
<section class="card"><h2>Distribución por ubicación</h2><div class="table-wrap"><table><thead><tr><th>Ubicación</th><th>Cantidad</th></tr></thead><tbody>{% for name,count in location_counts %}<tr><td>{{ name }}</td><td>{{ count }}</td></tr>{% endfor %}</tbody></table></div></section>
{{ job_table('Empresas remotas', remote_jobs) }}
{{ job_table('Recruiters y talent networks', recruiter_jobs) }}
{{ job_table('Nuevas oportunidades desde la última ejecución', new_jobs) }}
{{ job_table('Oportunidades eliminadas o expiradas', expired_jobs) }}
</main></body></html>"""


def generate_report(
    jobs: list[JobPosting],
    config: AppConfig,
    *,
    new_jobs: list[JobPosting] | None = None,
    expired_jobs: list[JobPosting] | None = None,
) -> Path:
    active = [job for job in jobs if job.status in {JobStatus.ACTIVE, JobStatus.REVIEW}]
    top_jobs = sorted(active, key=lambda job: job.match_score, reverse=True)[:20]
    remote = [job for job in active if job.workplace_type == WorkplaceType.REMOTE and job.costa_rica_eligible != Eligibility.NO]
    recruiters = [job for job in active if job.source_type in {SourceType.RECRUITER, SourceType.TALENT_NETWORK}]
    counts = Counter(job.location_text or "no publicado" for job in active)
    metrics = {
        "total": len(jobs),
        "active": sum(job.status == JobStatus.ACTIVE for job in jobs),
        "high": sum(job.match_score >= config.scoring.high_priority_threshold and job.status in {JobStatus.ACTIVE, JobStatus.REVIEW} for job in jobs),
        "remote": sum(job.workplace_type == WorkplaceType.REMOTE and job.costa_rica_eligible == Eligibility.YES for job in jobs),
        "near": sum(job.estimated_commute_category in {"Muy cerca", "Cerca"} for job in active),
        "review": sum(job.status == JobStatus.REVIEW for job in jobs),
    }
    environment = Environment(autoescape=select_autoescape(["html", "xml"]))
    rendered = environment.from_string(TEMPLATE).render(
        generated_at=datetime.now(timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M %Z"),
        metrics=metrics,
        top_jobs=top_jobs,
        location_counts=counts.most_common(),
        remote_jobs=sorted(remote, key=lambda job: job.match_score, reverse=True)[:50],
        recruiter_jobs=sorted(recruiters, key=lambda job: job.match_score, reverse=True)[:50],
        new_jobs=sorted(new_jobs or [], key=lambda job: job.match_score, reverse=True),
        expired_jobs=expired_jobs or [],
    )
    path = Path(config.paths.report_file)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(rendered, encoding="utf-8")
    return path

```

## `job_search/scoring.py`

```python
from __future__ import annotations

from datetime import date

from .config import AppConfig
from .models import Eligibility, JobPosting, JobStatus, WorkplaceType
from .text import fold_text

ROLE_TERMS = [
    "enterprise account executive", "strategic account executive", "account executive",
    "account director", "sales director", "sales manager", "regional sales",
    "country manager", "head of sales", "customer success director", "customer success manager",
    "customer experience director", "strategic account manager", "partner sales",
    "channel sales", "business development director", "commercial director",
    "revenue operations", "sales operations", "professional services sales",
    "renewals manager", "customer support director", "contact center director",
    "site director", "operations director", "gerente de ventas", "director comercial",
    "gerente regional", "gerente de servicio al cliente", "director de experiencia del cliente",
    "gerente de cuentas", "gerente de exito del cliente",
]

INDUSTRY_TERMS = [
    "cloud", "saas", "enterprise software", "data platform", "analytics",
    "artificial intelligence", "generative ai", "cybersecurity", "observability",
    "devops", "database", "data warehouse", "data lakehouse", "crm", "erp",
    "fintech", "digital transformation", "customer experience technology",
]

SENIORITY_TERMS = ["manager", "senior manager", "director", "head", "regional", "strategic", "country manager", "vp", "vice president"]


def _proportional_score(text: str, terms: list[str], maximum: float, saturation: int) -> float:
    hits = sum(1 for term in terms if fold_text(term) in text)
    return round(min(maximum, maximum * hits / saturation), 2)


def score_job(job: JobPosting, config: AppConfig, today: date | None = None) -> JobPosting:
    today = today or date.today()
    text = fold_text(job.searchable_text())
    title = fold_text(job.title)

    role_hits = sum(1 for term in ROLE_TERMS if fold_text(term) in title)
    if role_hits:
        role_score = config.scoring.role_weight
    else:
        role_score = _proportional_score(text, ROLE_TERMS, config.scoring.role_weight, 4)

    industry_score = _proportional_score(text, INDUSTRY_TERMS, config.scoring.industry_weight, 4)
    seniority_score = _proportional_score(f"{title} {fold_text(job.seniority)}", SENIORITY_TERMS, config.scoring.seniority_weight, 2)

    location_score = 0.0
    location = fold_text(job.location_text)
    if job.workplace_type == WorkplaceType.REMOTE and job.costa_rica_eligible == Eligibility.YES:
        location_score = config.scoring.location_weight
    elif any(fold_text(place) in location for place in config.search.priority_1_locations):
        location_score = config.scoring.location_weight
    elif any(fold_text(place) in location for place in config.search.priority_2_locations):
        location_score = 13
    elif any(fold_text(place) in location for place in config.search.priority_3_locations):
        location_score = 10
    elif job.costa_rica_eligible == Eligibility.REVIEW:
        location_score = 7

    transferability = 0.0
    transfer_terms = ["microsoft", "azure", "databricks", "enterprise b2b", "enterprise accounts", "customer success", "sales leadership"]
    transferability = _proportional_score(text, transfer_terms, config.scoring.transferability_weight, 2)

    freshness = 3.0
    age_days: int | None = None
    if job.posted_date:
        age_days = max(0, (today - job.posted_date).days)
        freshness = 10 if age_days <= 7 else 8 if age_days <= 14 else 6 if age_days <= 30 else 3 if age_days <= 45 else 0

    score = role_score + industry_score + seniority_score + location_score + transferability + freshness

    bonuses = 0.0
    if "microsoft azure" in text or "azure" in text:
        bonuses += 8
    if any(term in text for term in ["databricks", "lakehouse", "apache spark", "data platform"]):
        bonuses += 8
    if any(term in text for term in ["snowflake", "aws", "amazon web services", "google cloud", "salesforce", "oracle", "sap", "servicenow"]):
        bonuses += 6
    if any(term in text for term in ["manage a team", "lead a team", "people manager", "team leadership", "direct reports", "liderar un equipo"]):
        bonuses += 5
    if any(term in text for term in ["latin america", "latam", "central america", "spanish latam"]):
        bonuses += 5
    if any(term in text for term in ["enterprise accounts", "fortune 500", "strategic accounts"]):
        bonuses += 4
    if any(term in text for term in ["customer retention", "expansion", "renewals", "adoption"]):
        bonuses += 3

    penalties = 0.0
    if any(term in title for term in ["sdr", "bdr", "sales development representative", "business development representative", "entry level", "junior"]):
        penalties += 25
    if any(term in title for term in ["software engineer", "developer", "data engineer", "machine learning engineer"]):
        penalties += 20
    if any(term in text for term in ["plant engineer", "manufacturing quality", "quality engineer", "production engineering"]):
        penalties += 20
    if job.costa_rica_eligible == Eligibility.NO:
        penalties += 30
    if job.verification_status in {"unverified", "error"}:
        penalties += 15
    if age_days is not None and age_days > 45:
        penalties += 10

    if job.status == JobStatus.EXPIRED or "us only" in text or "united states only" in text:
        score = 0
        job.status = JobStatus.EXPIRED if job.status == JobStatus.EXPIRED else JobStatus.REJECTED
        job.rejection_reason = job.rejection_reason or "Vacante expirada o restringida exclusivamente a Estados Unidos"
    else:
        score = max(0, min(100, score + bonuses - penalties))

    job.role_score = role_score
    job.industry_score = industry_score
    job.seniority_score = seniority_score
    job.location_score = location_score
    job.remote_eligibility_score = location_score
    job.transferability_score = transferability
    job.freshness_score = freshness
    job.match_score = round(score, 2)
    return job

```

## `job_search/sources/__init__.py`

```python
from .base import BaseSource, SourceContext
from .registry import build_source

__all__ = ["BaseSource", "SourceContext", "build_source"]

```

## `job_search/sources/ashby.py`

```python
from __future__ import annotations

from typing import Any

from .base import BaseSource
from ..models import JobPosting, WorkplaceType
from ..normalization import parse_date
from ..text import strip_html


def _compensation(item: dict[str, Any]) -> tuple[float | None, float | None, str | None, str | None]:
    comp = item.get("compensation") or {}
    if not isinstance(comp, dict):
        return None, None, None, None
    summary = comp.get("compensationTierSummary") or comp.get("summaryComponents") or []
    if isinstance(summary, list) and summary:
        first = summary[0] if isinstance(summary[0], dict) else {}
        return first.get("minValue"), first.get("maxValue"), first.get("currencyCode"), first.get("interval")
    return comp.get("min"), comp.get("max"), comp.get("currency"), comp.get("interval")


class AshbySource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        token = self.source.board_token
        if not token:
            raise ValueError(f"Ashby source {self.source.name} requires board_token")
        endpoint = self.source.api_url or f"https://api.ashbyhq.com/posting-api/job-board/{token}?includeCompensation=true"
        payload = await self.context.http.get_json(endpoint, rate_limit_per_second=self.source.rate_limit_per_second)
        jobs = payload.get("jobs", []) if isinstance(payload, dict) else []
        output: list[JobPosting] = []
        for item in jobs:
            if not isinstance(item, dict):
                continue
            locations = [str(item.get("location") or "")]
            for secondary in item.get("secondaryLocations") or []:
                if isinstance(secondary, dict):
                    locations.append(str(secondary.get("location") or secondary.get("name") or ""))
                elif secondary:
                    locations.append(str(secondary))
            salary_min, salary_max, currency, interval = _compensation(item)
            is_remote = bool(item.get("isRemote"))
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=self.source.employer_name or token,
                    title=str(item.get("title") or "Untitled role"),
                    department=item.get("department") or item.get("team"),
                    employment_type=item.get("employmentType"),
                    workplace_type=WorkplaceType.REMOTE if is_remote else WorkplaceType.UNKNOWN,
                    location_text=", ".join(filter(None, locations)) or None,
                    description=strip_html(item.get("descriptionPlain") or item.get("descriptionHtml")),
                    posted_date=parse_date(item.get("publishedAt")),
                    salary_min=salary_min,
                    salary_max=salary_max,
                    salary_currency=currency,
                    compensation_period=interval,
                    application_url=str(item.get("applyUrl") or item.get("jobUrl") or self.source.url),
                    canonical_url=str(item.get("jobUrl") or item.get("applyUrl") or self.source.url),
                    source_job_id=str(item.get("id")) if item.get("id") else None,
                    raw=item,
                )
            )
        return output

```

## `job_search/sources/base.py`

```python
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from ..config import AppConfig, SourceConfig
from ..http import AsyncHttpClient
from ..models import JobPosting


@dataclass(slots=True)
class SourceContext:
    source: SourceConfig
    app_config: AppConfig
    http: AsyncHttpClient


class BaseSource(ABC):
    def __init__(self, context: SourceContext) -> None:
        self.context = context

    @property
    def source(self) -> SourceConfig:
        return self.context.source

    @abstractmethod
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        raise NotImplementedError

```

## `job_search/sources/common.py`

```python
from __future__ import annotations

import json
from collections.abc import Iterable
from typing import Any

from bs4 import BeautifulSoup


def iter_jsonld_objects(value: Any) -> Iterable[dict[str, Any]]:
    if isinstance(value, dict):
        if "@graph" in value:
            yield from iter_jsonld_objects(value["@graph"])
        yield value
        for child in value.values():
            if isinstance(child, (dict, list)):
                yield from iter_jsonld_objects(child)
    elif isinstance(value, list):
        for item in value:
            yield from iter_jsonld_objects(item)


def extract_jsonld(html: str) -> list[dict[str, Any]]:
    soup = BeautifulSoup(html, "html.parser")
    objects: list[dict[str, Any]] = []
    for tag in soup.select('script[type="application/ld+json"]'):
        raw = tag.string or tag.get_text()
        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            continue
        for obj in iter_jsonld_objects(parsed):
            obj_type = obj.get("@type")
            types = obj_type if isinstance(obj_type, list) else [obj_type]
            if "JobPosting" in types:
                objects.append(obj)
    return objects


def get_nested(data: dict[str, Any], *keys: str, default: Any = None) -> Any:
    current: Any = data
    for key in keys:
        if not isinstance(current, dict):
            return default
        current = current.get(key)
    return default if current is None else current

```

## `job_search/sources/greenhouse.py`

```python
from __future__ import annotations


from .base import BaseSource
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class GreenhouseSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        token = self.source.board_token
        if not token:
            raise ValueError(f"Greenhouse source {self.source.name} requires board_token")
        endpoint = self.source.api_url or f"https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true"
        payload = await self.context.http.get_json(
            endpoint,
            rate_limit_per_second=self.source.rate_limit_per_second,
        )
        jobs = payload.get("jobs", []) if isinstance(payload, dict) else []
        output: list[JobPosting] = []
        for item in jobs:
            if not isinstance(item, dict):
                continue
            location = (item.get("location") or {}).get("name") if isinstance(item.get("location"), dict) else None
            departments = item.get("departments") or []
            department = ", ".join(d.get("name", "") for d in departments if isinstance(d, dict)) or None
            content = strip_html(item.get("content"))
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=self.source.employer_name or token,
                    title=str(item.get("title") or "Untitled role"),
                    department=department,
                    location_text=location,
                    description=content,
                    posted_date=parse_date(item.get("updated_at")),
                    application_url=str(item.get("absolute_url") or self.source.url),
                    canonical_url=str(item.get("absolute_url") or self.source.url),
                    source_job_id=str(item.get("id")) if item.get("id") is not None else None,
                    raw=item,
                )
            )
        return output

```

## `job_search/sources/jsonld.py`

```python
from __future__ import annotations

from typing import Any
from urllib.parse import urljoin

from .base import BaseSource
from .common import extract_jsonld
from ..models import JobPosting, WorkplaceType
from ..normalization import parse_date
from ..text import strip_html


def _location(value: Any) -> tuple[str | None, str | None, str | None]:
    if isinstance(value, list):
        values = [_location(item) for item in value]
        text = "; ".join(filter(None, [item[0] for item in values])) or None
        country = next((item[1] for item in values if item[1]), None)
        city = next((item[2] for item in values if item[2]), None)
        return text, country, city
    if not isinstance(value, dict):
        return str(value) if value else None, None, None
    address = value.get("address") or {}
    if isinstance(address, str):
        return address, None, None
    if isinstance(address, dict):
        city = address.get("addressLocality")
        region = address.get("addressRegion")
        country_value = address.get("addressCountry")
        if isinstance(country_value, dict):
            country_value = country_value.get("name")
        text = ", ".join(str(x) for x in [city, region, country_value] if x)
        return text or value.get("name"), str(country_value) if country_value else None, str(city) if city else None
    return value.get("name"), None, None


class JsonLdSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        html = await self.context.http.get_text(
            self.source.url,
            rate_limit_per_second=self.source.rate_limit_per_second,
            check_robots=True,
            headers=self.source.headers,
        )
        objects = extract_jsonld(html)
        output: list[JobPosting] = []
        for item in objects:
            location_text, country, city = _location(item.get("jobLocation"))
            remote = item.get("jobLocationType") == "TELECOMMUTE"
            applicant_locations = item.get("applicantLocationRequirements")
            if applicant_locations:
                applicant_text, _, _ = _location(applicant_locations)
                location_text = ", ".join(filter(None, [location_text, applicant_text]))
            organization = item.get("hiringOrganization") or {}
            employer = organization.get("name") if isinstance(organization, dict) else None
            identifier = item.get("identifier")
            if isinstance(identifier, dict):
                identifier = identifier.get("value")
            url = str(item.get("url") or self.source.url)
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=employer or self.source.employer_name or self.source.name,
                    title=str(item.get("title") or "Untitled role"),
                    employment_type=str(item.get("employmentType")) if item.get("employmentType") else None,
                    workplace_type=WorkplaceType.REMOTE if remote else WorkplaceType.UNKNOWN,
                    country=country,
                    city=city,
                    location_text=location_text,
                    description=strip_html(item.get("description")),
                    requirements=strip_html(item.get("qualifications") or item.get("skills")),
                    posted_date=parse_date(item.get("datePosted")),
                    closing_date=parse_date(item.get("validThrough")),
                    application_url=urljoin(self.source.url, url),
                    canonical_url=urljoin(self.source.url, url),
                    source_job_id=str(identifier) if identifier else None,
                    raw=item,
                )
            )
        return output

```

## `job_search/sources/lever.py`

```python
from __future__ import annotations

from .base import BaseSource
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class LeverSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        token = self.source.board_token
        if not token:
            raise ValueError(f"Lever source {self.source.name} requires board_token")
        endpoints = [
            self.source.api_url,
            f"https://api.lever.co/v0/postings/{token}?mode=json",
            f"https://postings-api.lever.co/v0/postings/{token}?mode=json",
        ]
        payload = None
        error: Exception | None = None
        for endpoint in [item for item in endpoints if item]:
            try:
                payload = await self.context.http.get_json(
                    endpoint,
                    rate_limit_per_second=self.source.rate_limit_per_second,
                )
                break
            except Exception as exc:  # adapter fallback must continue
                error = exc
        if payload is None:
            raise RuntimeError(f"Lever endpoints failed for {self.source.name}: {error}")
        output: list[JobPosting] = []
        for item in payload if isinstance(payload, list) else []:
            categories = item.get("categories") or {}
            lists = item.get("lists") or []
            list_text = " ".join(
                f"{entry.get('text', '')} {strip_html(entry.get('content'))}"
                for entry in lists if isinstance(entry, dict)
            )
            description = " ".join(
                filter(None, [
                    strip_html(item.get("descriptionPlain") or item.get("description")),
                    list_text,
                    strip_html(item.get("additionalPlain") or item.get("additional")),
                ])
            )
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=self.source.employer_name or token,
                    title=str(item.get("text") or "Untitled role"),
                    department=categories.get("team") or categories.get("department"),
                    employment_type=categories.get("commitment"),
                    location_text=categories.get("location") or ", ".join(item.get("workplaceType", []) if isinstance(item.get("workplaceType"), list) else []),
                    description=description,
                    posted_date=parse_date(item.get("createdAt")),
                    application_url=str(item.get("applyUrl") or item.get("hostedUrl") or self.source.url),
                    canonical_url=str(item.get("hostedUrl") or item.get("applyUrl") or self.source.url),
                    source_job_id=str(item.get("id")) if item.get("id") else None,
                    raw=item,
                )
            )
        return output

```

## `job_search/sources/playwright_source.py`

```python
from __future__ import annotations

from .base import BaseSource
from .common import extract_jsonld
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class PlaywrightJsonLdSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        try:
            from playwright.async_api import async_playwright
        except ImportError as exc:
            raise RuntimeError("Install the optional 'browser' dependency and run 'playwright install chromium'") from exc
        if not await self.context.http.allowed_by_robots(self.source.url):
            raise RuntimeError(f"robots.txt does not allow rendering {self.source.url}")
        async with async_playwright() as playwright:
            browser = await playwright.chromium.launch(headless=True)
            page = await browser.new_page(user_agent=self.context.app_config.http.user_agent)
            await page.goto(self.source.url, wait_until="networkidle", timeout=int(self.context.app_config.http.timeout_seconds * 1000))
            html = await page.content()
            await browser.close()
        output: list[JobPosting] = []
        for item in extract_jsonld(html):
            url = str(item.get("url") or self.source.url)
            organization = item.get("hiringOrganization") or {}
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=(organization.get("name") if isinstance(organization, dict) else None) or self.source.employer_name,
                    title=str(item.get("title") or "Untitled role"),
                    description=strip_html(item.get("description")),
                    posted_date=parse_date(item.get("datePosted")),
                    closing_date=parse_date(item.get("validThrough")),
                    application_url=url,
                    canonical_url=url,
                    source_job_id=str((item.get("identifier") or {}).get("value")) if isinstance(item.get("identifier"), dict) else None,
                    raw=item,
                )
            )
        return output

```

## `job_search/sources/registry.py`

```python
from __future__ import annotations

import re
from urllib.parse import urlsplit

from ..config import SourceConfig
from ..http import AsyncHttpClient
from .ashby import AshbySource
from .base import BaseSource, SourceContext
from .greenhouse import GreenhouseSource
from .jsonld import JsonLdSource
from .lever import LeverSource
from .playwright_source import PlaywrightJsonLdSource
from .remoteok import RemoteOkSource
from .rss import RssSource
from .smartrecruiters import SmartRecruitersSource
from .workday import WorkdaySource

ADAPTERS: dict[str, type[BaseSource]] = {
    "greenhouse": GreenhouseSource,
    "lever": LeverSource,
    "ashby": AshbySource,
    "smartrecruiters": SmartRecruitersSource,
    "workday": WorkdaySource,
    "jsonld": JsonLdSource,
    "remoteok": RemoteOkSource,
    "rss": RssSource,
    "playwright": PlaywrightJsonLdSource,
}


async def detect_source_config(source: SourceConfig, http: AsyncHttpClient) -> SourceConfig:
    if source.ats != "auto":
        return source
    host = urlsplit(source.url).netloc.lower()
    if "myworkdayjobs.com" in host:
        return source.model_copy(update={"ats": "workday"})
    if "remoteok.com" in host:
        return source.model_copy(update={"ats": "remoteok", "api_url": source.api_url or "https://remoteok.com/api"})
    if source.url.endswith(".rss") or source.url.endswith(".xml"):
        return source.model_copy(update={"ats": "rss"})

    html = await http.get_text(
        source.url,
        rate_limit_per_second=source.rate_limit_per_second,
        check_robots=True,
        headers=source.headers,
    )
    patterns: list[tuple[str, str, str]] = [
        ("greenhouse", r"(?:boards|job-boards)\.greenhouse\.io/(?:embed/job_board\?for=)?([A-Za-z0-9_-]+)", "board_token"),
        ("lever", r"jobs\.lever\.co/([A-Za-z0-9_-]+)", "board_token"),
        ("ashby", r"jobs\.ashbyhq\.com/([A-Za-z0-9_-]+)", "board_token"),
        ("smartrecruiters", r"(?:jobs|careers)\.smartrecruiters\.com/([A-Za-z0-9_-]+)", "company_id"),
    ]
    for ats, pattern, field in patterns:
        match = re.search(pattern, html, flags=re.IGNORECASE)
        if match:
            return source.model_copy(update={"ats": ats, field: match.group(1)})

    workday_match = re.search(r"https://([^\"']+\.myworkdayjobs\.com)/([^\"'/?#]+)", html, flags=re.IGNORECASE)
    if workday_match:
        return source.model_copy(update={"ats": "workday", "url": f"https://{workday_match.group(1)}/{workday_match.group(2)}"})

    return source.model_copy(update={"ats": "playwright" if source.use_playwright else "jsonld"})


async def build_source(context: SourceContext) -> BaseSource:
    detected = await detect_source_config(context.source, context.http)
    adapter = ADAPTERS.get(detected.ats)
    if not adapter:
        raise ValueError(f"Unsupported ATS adapter: {detected.ats}")
    return adapter(SourceContext(source=detected, app_config=context.app_config, http=context.http))

```

## `job_search/sources/remoteok.py`

```python
from __future__ import annotations

from .base import BaseSource
from ..models import JobPosting, WorkplaceType
from ..normalization import parse_date
from ..text import strip_html


class RemoteOkSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        endpoint = self.source.api_url or "https://remoteok.com/api"
        payload = await self.context.http.get_json(
            endpoint,
            rate_limit_per_second=max(0.2, self.source.rate_limit_per_second),
            headers={"Accept": "application/json", **self.source.headers},
        )
        output: list[JobPosting] = []
        for item in payload if isinstance(payload, list) else []:
            if not isinstance(item, dict) or "position" not in item:
                continue
            url = item.get("apply_url") or item.get("url") or self.source.url
            if isinstance(url, str) and url.startswith("/"):
                url = f"https://remoteok.com{url}"
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=item.get("company"),
                    title=str(item.get("position")),
                    workplace_type=WorkplaceType.REMOTE,
                    location_text=item.get("location") or "Remote",
                    remote_region=item.get("location"),
                    description=strip_html(item.get("description")),
                    technologies=[str(tag) for tag in item.get("tags", [])],
                    salary_min=item.get("salary_min"),
                    salary_max=item.get("salary_max"),
                    salary_currency="USD" if item.get("salary_min") or item.get("salary_max") else None,
                    posted_date=parse_date(item.get("date") or item.get("epoch")),
                    application_url=str(url),
                    canonical_url=str(item.get("url") or url),
                    source_job_id=str(item.get("id")) if item.get("id") else None,
                    raw=item,
                )
            )
        return output

```

## `job_search/sources/rss.py`

```python
from __future__ import annotations

import xml.etree.ElementTree as ET

from .base import BaseSource
from ..models import JobPosting, WorkplaceType
from ..normalization import parse_date
from ..text import strip_html


class RssSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        endpoint = self.source.api_url or self.source.url
        xml_text = await self.context.http.get_text(
            endpoint,
            rate_limit_per_second=self.source.rate_limit_per_second,
            check_robots=True,
        )
        root = ET.fromstring(xml_text)
        output: list[JobPosting] = []
        for item in root.findall(".//item"):
            title = item.findtext("title") or "Untitled role"
            link = item.findtext("link") or self.source.url
            description = strip_html(item.findtext("description") or "")
            company = None
            if ":" in title:
                company, title = [part.strip() for part in title.split(":", 1)]
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=company or self.source.employer_name,
                    title=title,
                    workplace_type=WorkplaceType.REMOTE,
                    location_text="Remote",
                    description=description,
                    posted_date=parse_date(item.findtext("pubDate")),
                    application_url=link,
                    canonical_url=link,
                    source_job_id=item.findtext("guid") or link,
                )
            )
        return output

```

## `job_search/sources/smartrecruiters.py`

```python
from __future__ import annotations

import asyncio
from typing import Any

from .base import BaseSource
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class SmartRecruitersSource(BaseSource):
    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        company = self.source.company_id or self.source.board_token
        if not company:
            raise ValueError(f"SmartRecruiters source {self.source.name} requires company_id")
        base = self.source.api_url or f"https://api.smartrecruiters.com/v1/companies/{company}/postings"
        summaries: list[dict[str, Any]] = []
        page_size = 100
        for page in range(max_pages):
            separator = "&" if "?" in base else "?"
            url = f"{base}{separator}limit={page_size}&offset={page * page_size}"
            payload = await self.context.http.get_json(url, rate_limit_per_second=self.source.rate_limit_per_second)
            content = payload.get("content", []) if isinstance(payload, dict) else []
            summaries.extend(item for item in content if isinstance(item, dict))
            if len(content) < page_size:
                break

        async def detail(item: dict[str, Any]) -> dict[str, Any]:
            posting_id = item.get("id")
            if not posting_id:
                return item
            url = f"https://api.smartrecruiters.com/v1/companies/{company}/postings/{posting_id}"
            try:
                data = await self.context.http.get_json(url, rate_limit_per_second=self.source.rate_limit_per_second)
                return data if isinstance(data, dict) else item
            except Exception:
                return item

        details = await asyncio.gather(*(detail(item) for item in summaries))
        output: list[JobPosting] = []
        for item in details:
            location = item.get("location") or {}
            location_text = ", ".join(
                str(location.get(key)) for key in ["city", "region", "country"] if location.get(key)
            ) if isinstance(location, dict) else str(location)
            sections = item.get("jobAd") or {}
            section_text = " ".join(
                strip_html((sections.get(key) or {}).get("text"))
                for key in ["companyDescription", "jobDescription", "qualifications", "additionalInformation"]
                if isinstance(sections.get(key), dict)
            ) if isinstance(sections, dict) else ""
            apply_url = item.get("applyUrl") or item.get("ref") or self.source.url
            output.append(
                JobPosting(
                    source=self.source.name,
                    source_type=self.source.source_type,
                    employer_name=self.source.employer_name or company,
                    title=str(item.get("name") or "Untitled role"),
                    department=(item.get("department") or {}).get("label") if isinstance(item.get("department"), dict) else item.get("department"),
                    employment_type=(item.get("typeOfEmployment") or {}).get("label") if isinstance(item.get("typeOfEmployment"), dict) else item.get("typeOfEmployment"),
                    location_text=location_text or None,
                    country=location.get("country") if isinstance(location, dict) else None,
                    city=location.get("city") if isinstance(location, dict) else None,
                    description=section_text,
                    posted_date=parse_date(item.get("releasedDate") or item.get("createdOn")),
                    application_url=str(apply_url),
                    canonical_url=str(item.get("ref") or apply_url),
                    source_job_id=str(item.get("id")) if item.get("id") else None,
                    raw=item,
                )
            )
        return output

```

## `job_search/sources/workday.py`

```python
from __future__ import annotations

from urllib.parse import urljoin, urlsplit

from .base import BaseSource
from ..models import JobPosting
from ..normalization import parse_date
from ..text import strip_html


class WorkdaySource(BaseSource):
    def endpoint(self) -> tuple[str, str]:
        if self.source.api_url:
            endpoint = self.source.api_url.rstrip("/")
            base = endpoint.split("/wday/cxs/", 1)[0]
            return endpoint, base
        parts = urlsplit(self.source.url)
        tenant = parts.netloc.split(".")[0]
        site = next((segment for segment in parts.path.split("/") if segment), None)
        if not site:
            raise ValueError(f"Cannot infer Workday site from {self.source.url}; set api_url")
        base = f"{parts.scheme}://{parts.netloc}"
        return f"{base}/wday/cxs/{tenant}/{site}/jobs", base

    async def fetch(self, max_pages: int = 3) -> list[JobPosting]:
        endpoint, base = self.endpoint()
        output: list[JobPosting] = []
        limit = 20
        for page in range(max_pages):
            payload = {
                "appliedFacets": {},
                "limit": limit,
                "offset": page * limit,
                "searchText": "",
            }
            data = await self.context.http.post_json(
                endpoint,
                payload,
                rate_limit_per_second=self.source.rate_limit_per_second,
                headers={"Content-Type": "application/json", **self.source.headers},
            )
            postings = data.get("jobPostings", []) if isinstance(data, dict) else []
            for item in postings:
                external_path = item.get("externalPath")
                canonical = urljoin(base, external_path) if external_path else self.source.url
                output.append(
                    JobPosting(
                        source=self.source.name,
                        source_type=self.source.source_type,
                        employer_name=self.source.employer_name or self.source.name,
                        title=str(item.get("title") or "Untitled role"),
                        location_text=item.get("locationsText") or item.get("location"),
                        posted_date=parse_date(item.get("postedOn")),
                        description=strip_html(" ".join(item.get("bulletFields") or []) if isinstance(item.get("bulletFields"), list) else item.get("bulletFields") or ""),
                        application_url=canonical,
                        canonical_url=canonical,
                        source_job_id=str(item.get("jobReqId") or external_path or "") or None,
                        raw=item,
                    )
                )
            total = int(data.get("total", len(output))) if isinstance(data, dict) else len(output)
            if not postings or len(output) >= total:
                break
        return output

```

## `job_search/text.py`

```python
from __future__ import annotations

import html
import re
import unicodedata
from collections.abc import Iterable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from bs4 import BeautifulSoup

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "gh_src",
    "lever-source",
    "source",
    "ref",
}


def fold_text(value: str | None) -> str:
    if not value:
        return ""
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", ascii_text).strip().lower()


def strip_html(value: str | None) -> str:
    if not value:
        return ""
    soup = BeautifulSoup(html.unescape(value), "html.parser")
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True)).strip()


def normalize_title(title: str) -> str:
    text = fold_text(title)
    text = re.sub(r"\b(sr\.?|senior)\b", "senior", text)
    text = re.sub(r"\b(jr\.?|junior)\b", "junior", text)
    text = re.sub(r"\b(latam|latin america|americas|costa rica|remote|hybrid)\b", "", text)
    text = re.sub(r"[^a-z0-9+&/ ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def normalize_company(company: str | None) -> str:
    text = fold_text(company)
    text = re.sub(r"\b(inc|llc|ltd|limited|corp|corporation|s\.a\.|sa|srl|gmbh)\b", "", text)
    return re.sub(r"[^a-z0-9]+", " ", text).strip()


def canonicalize_url(url: str) -> str:
    parts = urlsplit(url)
    filtered = [(k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True) if k.lower() not in TRACKING_PARAMS]
    path = re.sub(r"/{2,}", "/", parts.path).rstrip("/") or "/"
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, urlencode(filtered), ""))


def contains_any(text: str, phrases: Iterable[str]) -> bool:
    folded = fold_text(text)
    return any(fold_text(phrase) in folded for phrase in phrases)


def extract_languages(text: str) -> list[str]:
    folded = fold_text(text)
    languages: list[str] = []
    patterns = {
        "English": ["english", "ingles"],
        "Spanish": ["spanish", "espanol"],
        "Portuguese": ["portuguese", "portugues"],
        "French": ["french", "frances"],
    }
    for language, variants in patterns.items():
        if any(variant in folded for variant in variants):
            languages.append(language)
    return languages


def extract_technologies(text: str, configured_keywords: Iterable[str]) -> list[str]:
    folded = fold_text(text)
    found = {keyword for keyword in configured_keywords if fold_text(keyword) in folded}
    return sorted(found, key=str.lower)

```

## `job_search/verification.py`

```python
from __future__ import annotations

import asyncio
from collections import defaultdict
from datetime import date, datetime, timezone

from .config import AppConfig
from .http import AsyncHttpClient
from .models import JobPosting, JobStatus
from .text import fold_text

EXPIRED_PHRASES = [
    "job expired",
    "no longer available",
    "position closed",
    "position has been filled",
    "this job is no longer accepting applications",
    "vacancy closed",
    "job not found",
    "404 not found",
]
APPLY_INDICATORS = [
    "apply now",
    "apply for this job",
    "submit application",
    "job application",
    "aplicar ahora",
    "enviar solicitud",
    "application form",
]


async def verify_job(job: JobPosting, http: AsyncHttpClient, config: AppConfig) -> JobPosting:
    now = datetime.now(timezone.utc)
    if job.closing_date and job.closing_date < date.today():
        job.status = JobStatus.EXPIRED
        job.verification_status = "expired"
        job.rejection_reason = "La fecha de cierre ya pasó"
        job.verification_checked_at = now
        return job
    try:
        response = await http.request(
            "GET",
            job.application_url,
            rate_limit_per_second=0.5,
            check_robots=False,
            headers={"Accept": "text/html,application/xhtml+xml,application/json"},
        )
        text = fold_text(response.text[:500_000])
        if any(phrase in text for phrase in EXPIRED_PHRASES):
            job.status = JobStatus.EXPIRED
            job.verification_status = "expired"
            job.rejection_reason = "La página indica que la vacante cerró o expiró"
        elif config.verification.require_apply_indicator and not any(indicator in text for indicator in APPLY_INDICATORS):
            job.verification_status = "unverified"
        else:
            job.verification_status = "active"
            if job.status == JobStatus.REVIEW and job.costa_rica_eligible.value == "yes":
                job.status = JobStatus.ACTIVE
        job.canonical_url = str(response.url)
    except Exception:
        job.verification_status = "error"
    job.verification_checked_at = now
    return job


async def verify_jobs(jobs: list[JobPosting], http: AsyncHttpClient, config: AppConfig) -> list[JobPosting]:
    if not config.verification.enabled:
        for job in jobs:
            job.verification_status = "not_checked"
        return jobs

    by_source: dict[str, list[JobPosting]] = defaultdict(list)
    for job in jobs:
        by_source[job.source].append(job)

    selected: list[JobPosting] = []
    selected_ids: set[int] = set()
    for source_jobs in by_source.values():
        ranked = sorted(source_jobs, key=lambda item: item.match_score, reverse=True)
        for job in ranked[: config.verification.max_jobs_per_source]:
            selected.append(job)
            selected_ids.add(id(job))
    for job in jobs:
        if id(job) not in selected_ids:
            job.verification_status = "not_checked"

    semaphore = asyncio.Semaphore(config.http.concurrency)

    async def guarded(job: JobPosting) -> JobPosting:
        async with semaphore:
            return await verify_job(job, http, config)

    await asyncio.gather(*(guarded(job) for job in selected))
    return jobs

```

## `pyproject.toml`

```toml
[build-system]
requires = ["setuptools>=69", "wheel"]
build-backend = "setuptools.build_meta"

[project]
name = "costa-rica-job-search"
version = "1.0.0"
description = "Busca, clasifica, deduplica y monitorea oportunidades laborales senior compatibles con Costa Rica."
readme = "README.md"
requires-python = ">=3.12,<3.14"
license = { text = "MIT" }
authors = [{ name = "Local user" }]
dependencies = [
  "beautifulsoup4>=4.12,<5",
  "geopy>=2.4,<3",
  "httpx>=0.27,<1",
  "jinja2>=3.1,<4",
  "pandas>=2.2,<4",
  "pydantic>=2.8,<3",
  "python-dateutil>=2.9,<3",
  "python-dotenv>=1.0,<2",
  "python-json-logger>=3.0,<4",
  "PyYAML>=6.0,<7",
  "rapidfuzz>=3.9,<4",
  "SQLAlchemy>=2.0,<3",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.2,<10",
  "pytest-asyncio>=0.23,<2",
  "ruff>=0.5,<1",
  "mypy>=1.10,<2",
  "types-PyYAML>=6.0",
  "types-python-dateutil>=2.9",
  "pandas-stubs>=2.2",
]
browser = ["playwright>=1.45,<2"]
ui = ["streamlit>=1.36,<2"]

[project.scripts]
job-search = "job_search.cli:main"

[tool.setuptools.packages.find]
include = ["job_search*"]

[tool.setuptools.package-data]
job_search = ["default_config.yaml"]

[tool.pytest.ini_options]
addopts = "-q"
testpaths = ["tests"]
asyncio_mode = "auto"

[tool.ruff]
target-version = "py312"
line-length = 120

[tool.mypy]
python_version = "3.12"
plugins = ["pydantic.mypy"]
strict = true
ignore_missing_imports = true
warn_unused_ignores = false

```

## `requirements.txt`

```text
beautifulsoup4>=4.12,<5
geopy>=2.4,<3
httpx>=0.27,<1
jinja2>=3.1,<4
pandas>=2.2,<4
pydantic>=2.8,<3
python-dateutil>=2.9,<3
python-dotenv>=1.0,<2
python-json-logger>=3.0,<4
PyYAML>=6.0,<7
rapidfuzz>=3.9,<4
SQLAlchemy>=2.0,<3
pytest>=8.2,<10
pytest-asyncio>=0.23,<2
ruff>=0.5,<1
mypy>=1.10,<2
types-PyYAML>=6.0
types-python-dateutil>=2.9
pandas-stubs>=2.2

```

## `tests/conftest.py`

```python
from __future__ import annotations

from pathlib import Path

import pytest

from job_search.config import AppConfig, load_config


@pytest.fixture(scope="session")
def config() -> AppConfig:
    return load_config(Path(__file__).resolve().parents[1] / "config.yaml")

```

## `tests/test_dedupe.py`

```python
from __future__ import annotations

from job_search.dedupe import deduplicate_jobs
from job_search.models import JobPosting, SourceType
from job_search.normalization import normalize_job


def make_job(source: str, source_type: SourceType, url: str) -> JobPosting:
    return JobPosting(
        source=source,
        source_type=source_type,
        employer_name="Example Cloud Inc.",
        title="Enterprise Account Executive - LATAM",
        location_text="Remote - Latin America",
        description="Own strategic enterprise accounts and sell cloud data platform solutions across LATAM.",
        application_url=url,
    )


def test_official_employer_wins_over_job_board(config) -> None:
    official = make_job("official", SourceType.EMPLOYER, "https://example.com/jobs/123")
    board = make_job("board", SourceType.JOB_BOARD, "https://board.example/job/abc")
    normalize_job(official, config.search.technology_keywords)
    normalize_job(board, config.search.technology_keywords)
    result = deduplicate_jobs([board, official])
    assert len(result) == 1
    assert result[0].source == "official"
    assert "board" in result[0].secondary_sources
    assert "https://board.example/job/abc" in result[0].alternate_urls


def test_distinct_employers_are_not_merged(config) -> None:
    first = make_job("one", SourceType.EMPLOYER, "https://one.example/job")
    second = make_job("two", SourceType.EMPLOYER, "https://two.example/job")
    second.employer_name = "Other Company"
    normalize_job(first, config.search.technology_keywords)
    normalize_job(second, config.search.technology_keywords)
    assert len(deduplicate_jobs([first, second])) == 2

```

## `tests/test_eligibility.py`

```python
from __future__ import annotations

from job_search.eligibility import classify_eligibility
from job_search.models import Eligibility, JobPosting, JobStatus, SourceType, WorkplaceType


def make_job(location: str, description: str = "", workplace: WorkplaceType = WorkplaceType.UNKNOWN) -> JobPosting:
    return JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Sales Director",
        location_text=location,
        description=description,
        workplace_type=workplace,
        application_url="https://example.com/jobs/1",
    )


def test_costa_rica_is_eligible(config) -> None:
    job = classify_eligibility(make_job("San José, Costa Rica"), config)
    assert job.costa_rica_eligible == Eligibility.YES
    assert job.status == JobStatus.ACTIVE


def test_us_only_is_rejected(config) -> None:
    job = classify_eligibility(make_job("Remote", "Must reside in the United States", WorkplaceType.REMOTE), config)
    assert job.costa_rica_eligible == Eligibility.NO
    assert job.status == JobStatus.REJECTED


def test_americas_requires_review(config) -> None:
    job = classify_eligibility(make_job("Remote - Americas", workplace=WorkplaceType.REMOTE), config)
    assert job.costa_rica_eligible == Eligibility.REVIEW
    assert job.status == JobStatus.REVIEW


def test_remote_costa_rica_is_confirmed(config) -> None:
    job = classify_eligibility(make_job("Remote Costa Rica", workplace=WorkplaceType.REMOTE), config)
    assert job.costa_rica_eligible == Eligibility.YES

```

## `tests/test_location.py`

```python
from __future__ import annotations

from job_search.location import commute_category, haversine_km
from job_search.models import WorkplaceType


def test_haversine_zero() -> None:
    assert haversine_km(9.9, -84.0, 9.9, -84.0) == 0


def test_commute_categories() -> None:
    assert commute_category(10, WorkplaceType.ONSITE) == "Muy cerca"
    assert commute_category(20, WorkplaceType.HYBRID) == "Cerca"
    assert commute_category(30, WorkplaceType.ONSITE) == "Moderado"
    assert commute_category(40, WorkplaceType.ONSITE) == "Lejos"
    assert commute_category(None, WorkplaceType.REMOTE) == "Remote"

```

## `tests/test_normalization.py`

```python
from __future__ import annotations

from job_search.models import JobPosting, SourceType, WorkplaceType
from job_search.normalization import infer_workplace_type, normalize_job, parse_date
from job_search.text import canonicalize_url, normalize_company, normalize_title


def test_normalize_title_removes_location_noise() -> None:
    assert normalize_title("Senior Enterprise Account Executive - LATAM (Remote)") == "senior enterprise account executive"


def test_company_normalization() -> None:
    assert normalize_company("Example Cloud, Inc.") == "example cloud"


def test_canonicalize_url_removes_tracking() -> None:
    assert canonicalize_url("https://example.com/job/123/?utm_source=x&keep=yes") == "https://example.com/job/123?keep=yes"


def test_parse_epoch_milliseconds() -> None:
    assert str(parse_date(1719878400000)) == "2024-07-02"


def test_infer_remote() -> None:
    assert infer_workplace_type("Remote - Latin America") == WorkplaceType.REMOTE


def test_normalize_job_extracts_technologies(config) -> None:
    job = JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Enterprise Account Executive",
        location_text="Costa Rica Remote",
        description="Sell Databricks, Azure and data platform solutions in English and Spanish.",
        application_url="https://example.com/jobs/1",
    )
    normalize_job(job, config.search.technology_keywords)
    assert "Databricks" in job.technologies
    assert "English" in job.language_requirements
    assert job.normalized_title == "enterprise account executive"

```

## `tests/test_persistence_and_outputs.py`

```python
from __future__ import annotations

from datetime import date

from job_search.db import Database
from job_search.exporting import export_jobs
from job_search.models import Eligibility, JobPosting, JobStatus, SourceType, WorkplaceType
from job_search.reporting import generate_report


def sample_job() -> JobPosting:
    return JobPosting(
        source="example",
        source_type=SourceType.EMPLOYER,
        employer_name="Example Data Cloud",
        title="Enterprise Account Executive",
        normalized_title="enterprise account executive",
        workplace_type=WorkplaceType.REMOTE,
        location_text="Remote Costa Rica",
        costa_rica_eligible=Eligibility.YES,
        eligibility_reason="Test fixture",
        status=JobStatus.ACTIVE,
        match_score=88,
        posted_date=date.today(),
        application_url="https://example.com/jobs/1",
        canonical_url="https://example.com/jobs/1",
        source_job_id="1",
    )


def test_missing_job_expires_after_two_successful_runs(tmp_path) -> None:
    database = Database(str(tmp_path / "jobs.sqlite"))
    first = database.start_run()
    database.upsert_jobs(first.run_id, [sample_job()])
    database.finish_run(first)

    second = database.start_run()
    assert database.mark_missing(second.run_id, ["example"], threshold=2) == []
    database.finish_run(second)

    third = database.start_run()
    expired = database.mark_missing(third.run_id, ["example"], threshold=2)
    database.finish_run(third)

    assert len(expired) == 1
    assert database.load_jobs()[0].status == JobStatus.EXPIRED


def test_exports_and_report_are_created(config, tmp_path) -> None:
    test_config = config.model_copy(
        update={
            "paths": config.paths.model_copy(
                update={
                    "database": str(tmp_path / "jobs.sqlite"),
                    "output_dir": str(tmp_path / "output"),
                    "report_file": str(tmp_path / "output" / "report.html"),
                }
            )
        }
    )
    jobs = [sample_job()]
    files = export_jobs(jobs, test_config)
    report = generate_report(jobs, test_config, new_jobs=jobs)

    assert len(files) == 6
    assert all(path.exists() for path in files.values())
    assert report.exists()
    assert "Enterprise Account Executive" in report.read_text(encoding="utf-8")

```

## `tests/test_scoring.py`

```python
from __future__ import annotations

from datetime import date, timedelta

from job_search.models import Eligibility, JobPosting, JobStatus, SourceType, WorkplaceType
from job_search.scoring import score_job


def test_strong_databricks_sales_role_scores_high(config) -> None:
    job = JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Regional Sales Director, LATAM",
        seniority="director",
        workplace_type=WorkplaceType.REMOTE,
        costa_rica_eligible=Eligibility.YES,
        status=JobStatus.ACTIVE,
        location_text="Remote - Latin America",
        description=(
            "Lead a team selling Databricks lakehouse and Microsoft Azure data platform solutions "
            "to enterprise accounts across Latin America. Own expansion, renewals and adoption."
        ),
        posted_date=date.today() - timedelta(days=3),
        application_url="https://example.com/jobs/1",
    )
    score_job(job, config)
    assert job.match_score >= 75
    assert job.role_score == 30


def test_entry_level_sdr_is_penalized(config) -> None:
    job = JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Junior SDR",
        location_text="Costa Rica",
        costa_rica_eligible=Eligibility.YES,
        status=JobStatus.ACTIVE,
        description="Entry level outbound prospecting for SaaS.",
        application_url="https://example.com/jobs/2",
    )
    score_job(job, config)
    assert job.match_score < 50


def test_expired_job_scores_zero(config) -> None:
    job = JobPosting(
        source="test",
        source_type=SourceType.EMPLOYER,
        employer_name="Example",
        title="Sales Director",
        location_text="Costa Rica",
        status=JobStatus.EXPIRED,
        description="Cloud sales",
        application_url="https://example.com/jobs/3",
    )
    score_job(job, config)
    assert job.match_score == 0

```

## `tests/test_sources.py`

```python
from __future__ import annotations

from typing import Any

import pytest

from job_search.config import SourceConfig
from job_search.models import SourceType, WorkplaceType
from job_search.sources.ashby import AshbySource
from job_search.sources.base import SourceContext
from job_search.sources.greenhouse import GreenhouseSource
from job_search.sources.lever import LeverSource


class FakeHttp:
    def __init__(self, payload: object) -> None:
        self.payload = payload

    async def get_json(self, url: str, **kwargs: Any) -> object:
        return self.payload


@pytest.mark.asyncio
async def test_greenhouse_adapter(config) -> None:
    payload = {
        "jobs": [{
            "id": 123,
            "title": "Enterprise Account Executive",
            "location": {"name": "San José, Costa Rica"},
            "departments": [{"name": "Sales"}],
            "content": "<p>Sell cloud and data solutions.</p>",
            "updated_at": "2026-07-16T10:00:00Z",
            "absolute_url": "https://example.com/jobs/123",
        }]
    }
    source = SourceConfig(name="example", employer_name="Example", url="https://example.com", ats="greenhouse", board_token="example", source_type=SourceType.EMPLOYER)
    adapter = GreenhouseSource(SourceContext(source=source, app_config=config, http=FakeHttp(payload)))  # type: ignore[arg-type]
    jobs = await adapter.fetch()
    assert jobs[0].title == "Enterprise Account Executive"
    assert jobs[0].department == "Sales"
    assert jobs[0].location_text == "San José, Costa Rica"


@pytest.mark.asyncio
async def test_lever_adapter(config) -> None:
    payload = [{
        "id": "abc",
        "text": "Strategic Account Director",
        "categories": {"location": "Remote - Latin America", "team": "Sales", "commitment": "Full-time"},
        "descriptionPlain": "Own enterprise SaaS accounts.",
        "createdAt": 1784160000000,
        "applyUrl": "https://jobs.lever.co/example/abc/apply",
        "hostedUrl": "https://jobs.lever.co/example/abc",
    }]
    source = SourceConfig(name="example", employer_name="Example", url="https://jobs.lever.co/example", ats="lever", board_token="example", source_type=SourceType.EMPLOYER)
    adapter = LeverSource(SourceContext(source=source, app_config=config, http=FakeHttp(payload)))  # type: ignore[arg-type]
    jobs = await adapter.fetch()
    assert jobs[0].source_job_id == "abc"
    assert jobs[0].employment_type == "Full-time"


@pytest.mark.asyncio
async def test_ashby_adapter(config) -> None:
    payload = {"jobs": [{
        "id": "ash-1",
        "title": "Regional Sales Manager",
        "location": "Latin America",
        "department": "Revenue",
        "employmentType": "FullTime",
        "isRemote": True,
        "descriptionPlain": "Lead a distributed sales team.",
        "publishedAt": "2026-07-15",
        "jobUrl": "https://jobs.ashbyhq.com/example/ash-1",
        "applyUrl": "https://jobs.ashbyhq.com/example/ash-1/application",
    }]}
    source = SourceConfig(name="example", employer_name="Example", url="https://jobs.ashbyhq.com/example", ats="ashby", board_token="example", source_type=SourceType.EMPLOYER)
    adapter = AshbySource(SourceContext(source=source, app_config=config, http=FakeHttp(payload)))  # type: ignore[arg-type]
    jobs = await adapter.fetch()
    assert jobs[0].workplace_type == WorkplaceType.REMOTE
    assert jobs[0].department == "Revenue"

```
