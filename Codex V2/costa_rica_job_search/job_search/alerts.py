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
