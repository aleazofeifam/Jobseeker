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
