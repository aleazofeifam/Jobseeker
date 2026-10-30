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
