# job-search-cr

Aplicación en Python 3.12 para buscar, clasificar, deduplicar y monitorear
oportunidades laborales relevantes para un perfil senior de ventas y customer
success, con base en Tres Ríos, La Unión, Cartago, Costa Rica.

Cubre tres frentes: empleo presencial o híbrido en el GAM, empleo remoto
elegible desde Costa Rica (LATAM / Americas / Worldwide) y publicaciones de
recruiters y talent networks.

## Qué hace en cada ejecución

1. Descarga vacantes desde APIs y feeds públicos (Greenhouse, Lever, Ashby,
   SmartRecruiters, Workday CXS, Microsoft, Amazon, RemoteOK, WeWorkRemotely,
   Himalayas) más enlaces curados de fuentes sin API.
2. Normaliza títulos, empresas y ubicaciones; detecta modalidad, señales
   tecnológicas, idiomas y modelo de contratación (planilla, contractor, EOR).
3. Evalúa elegibilidad desde Costa Rica (rechaza "US only", "US work
   authorization", "Canada/Europe only", reubicación fuera de CR; marca LATAM y
   Americas sin lista de países como `review`, nunca como rechazo).
4. Calcula distancia y categoría de traslado desde Tres Ríos con un diccionario
   offline del GAM (Nominatim opcional como respaldo).
5. Puntúa cada vacante de 0 a 100 con bonificaciones y penalizaciones.
6. Verifica vigencia de las mejores N vacantes (URL viva + frases de cierre).
7. Deduplica entre fuentes; el portal oficial de la empresa es el registro
   principal y los duplicados quedan `rejected` con referencia al principal.
8. Persiste en SQLite con `first_seen` / `last_seen`; una vacante que falta en
   dos ejecuciones consecutivas pasa a `expired`.
9. Exporta 6 CSVs, un reporte HTML con top 20 y novedades, y las búsquedas
   Boolean de LinkedIn.
10. Envía alertas opcionales (correo, Slack, Telegram) solo ante novedades que
    cumplen las reglas de prioridad.

## Instalación

```bash
git clone <tu-repo> job-search-cr && cd job-search-cr
python3.12 -m venv .venv && source .venv/bin/activate
pip install -e .            # o: pip install -r requirements.txt
cp .env.example .env        # solo necesario para alertas / Nominatim
```

Extras opcionales:

```bash
pip install -e ".[ui]"       # panel Streamlit
pip install -e ".[browser]"  # conector Playwright (último recurso)
pip install -e ".[maps]"     # Google Maps Distance Matrix
pip install -e ".[dev]"      # pytest
```

## Uso

```bash
python -m job_search run                        # ejecución completa
python -m job_search run --dry-run              # sin escribir nada
python -m job_search run --source databricks    # una fuente (repetible)
python -m job_search run --remote-only          # solo fuentes remotas
python -m job_search run --near-tres-rios       # foco en cercanía
python -m job_search run --max-pages 3          # límite de paginación
python -m job_search test-source gitlab         # prueba una fuente
python -m job_search export                     # regenera CSVs
python -m job_search report                     # regenera report.html
python -m job_search linkedin                   # búsquedas Boolean
```

Resultados en `data/`: `jobs_all.csv`, `jobs_high_priority.csv` (score ≥ 75),
`jobs_remote_cr_eligible.csv`, `jobs_near_tres_rios.csv`, `jobs_recruiters.csv`,
`jobs_review_required.csv`, `jobs.sqlite`, `report.html`,
`linkedin_searches.md`. Todo en UTF-8 y con URLs completas. Los campos sin
información se muestran como `no publicado`; nunca se inventan salarios.

## Estado de las fuentes

| Estado | Significado |
|---|---|
| ✅ estructurado | API/JSON/RSS pública; habilitada por defecto |
| 🧪 experimental | endpoint no oficial (Workday CXS, Himalayas); puede cambiar |
| 🔧 requiere configuración | completar `params` en `config.yaml` y habilitar |
| 🔗 manual | sin API pública o con anti-bot/registro; solo produce enlaces de revisión |

El estado de cada una está anotado en `config.yaml`. Las fuentes `auto`
(SentinelOne, Cohesity, Foundever, Automattic, Oyster, Redis, dbt Labs,
Airbyte, DoiT) sondean Greenhouse → Lever → Ashby → SmartRecruiters con los
slugs candidatos y guardan la resolución en la base; actívalas tras validar con
`test-source`. Los portales Workday marcados 🔧 (HPE, Moody's, Fiserv, Western
Union, Equifax, Boston Scientific, Concentrix) requieren confirmar
`host/tenant/site`: abre el portal de carreras, inspecciona en el navegador la
llamada `POST .../wday/cxs/{tenant}/{site}/jobs` y copia esos valores.

## Cómo agregar una empresa nueva

1. Identifica su ATS: mira la URL de la página de vacantes
   (`boards.greenhouse.io/x`, `jobs.lever.co/x`, `jobs.ashbyhq.com/x`,
   `careers.smartrecruiters.com/x`, `*.myworkdayjobs.com`).
2. Agrega un bloque en `config.yaml`:

```yaml
  - name: acme
    connector: greenhouse        # o lever/ashby/smartrecruiters/workday/auto
    source_type: employer        # employer | recruiter | talent_network | job_board
    employer: Acme
    remote_source: true          # si publica principalmente remoto
    params: { board: acme }      # lever/smartrecruiters usan company; workday usa host/tenant/site
```

3. Valida: `python -m job_search test-source acme`.
4. Si no conoces el slug, usa `connector: auto` con
   `params: { slug_candidates: [acme, acmeinc] }`.
5. Si no existe API, usa `generic_html` con selectores CSS o `manual_link` con
   la URL de búsqueda.

## Cómo agregar un tipo de ATS nuevo

1. Crea `job_search/sources/mi_ats.py` con una función pura
   `parse_mi_ats(payload) -> list[RawJob]` y una clase
   `MiAtsSource(BaseSource)` cuyo `fetch()` use `self.http`.
2. Regístralo en `job_search/sources/__init__.py` (`REGISTRY["mi_ats"] = MiAtsSource`).
3. Agrega un test con fixture en `tests/test_connectors_parse.py`.

## Ejecución diaria

Opción cron (06:00 hora de Costa Rica):

```cron
0 6 * * * cd /ruta/job-search-cr && ./.venv/bin/python -m job_search run >> data/cron.log 2>&1
```

Opción GitHub Actions: `.github/workflows/daily.yml` ya está incluido (corre a
las 12:00 UTC = 06:00 CR, cachea la base y sube `data/` como artefacto; define
los secretos de alertas en el repositorio si las activas).

Docker:

```bash
docker build -t job-search-cr . && docker run --rm -v "$PWD/data:/app/data" job-search-cr
```

## Alertas

En `config.yaml` pon `alerts.enabled: true` y elige `channels`; completa las
credenciales en `.env` (`SMTP_*`, `SLACK_WEBHOOK_URL`,
`TELEGRAM_BOT_TOKEN`/`TELEGRAM_CHAT_ID`). Solo alertan vacantes nuevas que
cumplen: score ≥ 75, o empresa prioritaria (Microsoft, Amazon/AWS, Snowflake,
Cisco, Databricks, SentinelOne, Workday, Cohesity, ElevenLabs, GitLab,
Grafana), o remoto confirmado para Costa Rica, o recruiter con rol objetivo.

## Pruebas

```bash
python -m pytest tests/ -q     # 48 pruebas, sin red
```

Cubren normalización, scoring (un AE enterprise tipo Databricks puntúa ≥ 75 y
un SDR queda penalizado), elegibilidad (US only rechaza; Remote LATAM va a
review), distancias del GAM, deduplicación (el portal del empleador gana) y el
parseo de cada conector con fixtures.

## Limitaciones legales y técnicas

- Se respetan `robots.txt`, términos de servicio y límites de tasa (1 petición
  cada 1.5 s por host, reintentos con backoff exponencial). No se eluden
  CAPTCHAs ni logins y no se envían postulaciones automáticas.
- LinkedIn no se scrapea: solo se generan URLs de búsqueda Boolean.
- Wellfound, Toptal, Turing, Crossover y similares operan tras registro o
  anti-bot: se entregan como enlaces de revisión manual.
- Workday CXS y Himalayas son endpoints no oficiales; pueden cambiar de esquema
  sin aviso (por eso están marcados 🧪 y aislados por fuente: si uno falla, el
  resto continúa).
- Los tokens de Greenhouse/Ashby marcados 🧪 se preconfiguraron con el slug más
  probable; confírmalos una vez con `test-source` antes de confiar en ellos.
- La geolocalización usa un diccionario offline del GAM con coordenadas
  aproximadas; las distancias son en línea recta (haversine), no tiempos de
  manejo. Nominatim (si lo activas) se limita a 1 consulta/segundo y solo para
  ubicaciones de Costa Rica. Google Distance Matrix es opcional y de pago.
- Salarios: solo se registran cuando la fuente los publica.

## Cómo reducir falsos positivos

- Ajusta `keywords.titles`: es el primer filtro para fuentes de alto volumen.
- Sube `alerts.min_score` a 80–85 si recibes demasiadas alertas.
- Endurece penalizaciones en `scoring.penalty` (por ejemplo `entry_level: -40`).
- Revisa semanalmente `jobs_review_required.csv`: ahí caen los "Remote LATAM"
  sin lista de países; confirma en la descripción si contratan en CR (busca
  EOR, "hiring in", zonas horarias GMT-6).
- Usa `test-source` tras habilitar cualquier fuente 🔧 para verificar que el
  slug apunta a la empresa correcta y no a un homónimo.
- Si una fuente mete ruido sistemático, agrégale `title_keywords` en `params`
  (RemoteOK y Himalayas ya lo traen).

## Estructura

```
job-search-cr/
├── config.yaml                 # fuentes, keywords, scoring, alertas
├── .env.example                # credenciales opcionales
├── job_search/
│   ├── cli.py                  # run / export / report / test-source / linkedin
│   ├── pipeline.py             # orquestación completa
│   ├── models.py  settings.py  http.py  normalize.py  geo.py
│   ├── eligibility.py  scoring.py  dedupe.py  verify.py
│   ├── db.py  exports.py  report.py  alerts.py  linkedin.py
│   ├── sources/                # conectores (ATS, portales, boards, auto, manual)
│   └── templates/report.html.j2
├── tests/                      # 48 pruebas offline con fixtures
├── examples/jobs_all.example.csv
├── scripts/streamlit_app.py    # panel opcional
└── .github/workflows/daily.yml # ejecución diaria 06:00 CR
```
