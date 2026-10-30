"""Alertas opcionales: correo, Slack webhook y Telegram bot.

Se dispara una alerta solamente cuando una vacante NUEVA cumple alguna regla:
  1. score ≥ umbral (por defecto 75);
  2. empresa prioritaria (Microsoft, Amazon/AWS, Snowflake, Cisco, Databricks,
     SentinelOne, Workday, Cohesity, ElevenLabs, GitLab, Grafana Labs);
  3. remoto confirmado elegible desde Costa Rica;
  4. recruiter publica sales manager / account executive / account director /
     customer success director.
"""
from __future__ import annotations

import logging
import smtplib
import ssl
from email.mime.text import MIMEText
from typing import Iterable

import httpx

from job_search.models import JobPosting
from job_search.normalize import normalize_text
from job_search.settings import Settings, env

log = logging.getLogger(__name__)

DEFAULT_PRIORITY_COMPANIES = [
    "microsoft", "amazon", "aws", "snowflake", "cisco", "databricks",
    "sentinelone", "workday", "cohesity", "elevenlabs", "gitlab", "grafana",
]
DEFAULT_RECRUITER_ROLES = [
    "sales manager", "account executive", "account director", "customer success director",
]


def _matches_company(job: JobPosting, companies: list[str]) -> bool:
    name = normalize_text(job.employer_name)
    return any(c in name for c in companies)


def _matches_recruiter_role(job: JobPosting, roles: list[str]) -> bool:
    if str(job.source_type) not in ("recruiter", "talent_network"):
        return False
    title = normalize_text(job.title)
    return any(r in title for r in roles)


def triggered(job: JobPosting, settings: Settings) -> list[str]:
    cfg = settings.alerts
    companies = [normalize_text(c) for c in (cfg.priority_companies or DEFAULT_PRIORITY_COMPANIES)]
    roles = [normalize_text(r) for r in (cfg.recruiter_roles or DEFAULT_RECRUITER_ROLES)]
    reasons: list[str] = []
    if str(job.status) not in ("active", "review"):
        return reasons
    if job.match_score >= cfg.min_score:
        reasons.append(f"score {job.match_score} ≥ {cfg.min_score}")
    if _matches_company(job, companies):
        reasons.append("empresa prioritaria")
    if str(job.workplace_type) == "remote" and str(job.costa_rica_eligible) == "yes":
        reasons.append("remoto confirmado para Costa Rica")
    if _matches_recruiter_role(job, roles):
        reasons.append("recruiter con rol objetivo")
    return reasons


def _format(jobs: list[tuple[JobPosting, list[str]]]) -> str:
    lines = [f"Nuevas oportunidades relevantes: {len(jobs)}", ""]
    for job, reasons in jobs[:25]:
        lines += [
            f"• [{job.match_score}] {job.title} — {job.employer_name}",
            f"  {job.location_text or 'ubicación no publicada'} · {job.workplace_type}",
            f"  Motivo: {', '.join(reasons)}",
            f"  {job.application_url}",
            "",
        ]
    if len(jobs) > 25:
        lines.append(f"…y {len(jobs) - 25} más en el reporte HTML.")
    return "\n".join(lines)


def send_alerts(settings: Settings, new_jobs: Iterable[JobPosting]) -> int:
    if not settings.alerts.enabled:
        return 0
    hits = [(j, r) for j in new_jobs if (r := triggered(j, settings))]
    if not hits:
        log.info("Alertas: ninguna vacante nueva cumple las reglas.")
        return 0
    body = _format(sorted(hits, key=lambda x: x[0].match_score, reverse=True))
    channels = settings.alerts.channels or []
    sent = 0
    if "email" in channels:
        sent += _send_email(body)
    if "slack" in channels:
        sent += _send_slack(body)
    if "telegram" in channels:
        sent += _send_telegram(body)
    return sent


def _send_email(body: str) -> int:
    host, user = env("SMTP_HOST"), env("SMTP_USER")
    password, to = env("SMTP_PASSWORD"), env("ALERT_EMAIL_TO")
    sender = env("ALERT_EMAIL_FROM") or user
    if not (host and to and sender):
        log.warning("Alertas email: faltan SMTP_HOST / ALERT_EMAIL_TO / remitente.")
        return 0
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = "Nuevas oportunidades laborales relevantes"
    msg["From"], msg["To"] = sender, to
    try:
        port = int(env("SMTP_PORT", "587"))
        with smtplib.SMTP(host, port, timeout=20) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if user and password:
                smtp.login(user, password)
            smtp.sendmail(sender, [to], msg.as_string())
        log.info("Alerta enviada por correo a %s", to)
        return 1
    except Exception as exc:
        log.error("Alertas email fallaron: %s", exc)
        return 0


def _send_slack(body: str) -> int:
    url = env("SLACK_WEBHOOK_URL")
    if not url:
        log.warning("Alertas Slack: falta SLACK_WEBHOOK_URL.")
        return 0
    try:
        httpx.post(url, json={"text": body}, timeout=15).raise_for_status()
        log.info("Alerta enviada a Slack.")
        return 1
    except Exception as exc:
        log.error("Alertas Slack fallaron: %s", exc)
        return 0


def _send_telegram(body: str) -> int:
    token, chat_id = env("TELEGRAM_BOT_TOKEN"), env("TELEGRAM_CHAT_ID")
    if not (token and chat_id):
        log.warning("Alertas Telegram: faltan TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID.")
        return 0
    try:
        httpx.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": body[:4000]},
            timeout=15,
        ).raise_for_status()
        log.info("Alerta enviada a Telegram.")
        return 1
    except Exception as exc:
        log.error("Alertas Telegram fallaron: %s", exc)
        return 0
