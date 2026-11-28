#!/usr/bin/env python3
"""
Envoi automatique du rapport Market Pulse (latest_report.md).

Modes supportés :
  1) Fichier local uniquement (défaut) — copie vers outbox/
  2) Email SMTP — si variables d'environnement définies
  3) Webhook (Slack / Discord / n8n) — si MARKET_PULSE_WEBHOOK_URL défini

Variables d'environnement (optionnelles) :
  MARKET_PULSE_SMTP_HOST
  MARKET_PULSE_SMTP_PORT   (défaut 587)
  MARKET_PULSE_SMTP_USER
  MARKET_PULSE_SMTP_PASS
  MARKET_PULSE_MAIL_FROM
  MARKET_PULSE_MAIL_TO     (séparés par des virgules)
  MARKET_PULSE_WEBHOOK_URL
"""
from __future__ import annotations
import argparse
import os
import smtplib
import shutil
import datetime as dt
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUTBOX = ROOT / "outbox"
LATEST_MD = DATA / "latest_report.md"
LATEST_JSON = DATA / "latest_report.json"


def ensure_report() -> Path:
    if not LATEST_MD.exists():
        # Génère un rapport si absent
        from market_pulse.pipeline import run_pulse
        run_pulse(product="riz", use_online_if_needed=True)
    if not LATEST_MD.exists():
        raise FileNotFoundError("latest_report.md introuvable après calcul")
    return LATEST_MD


def copy_to_outbox(md_path: Path) -> Path:
    OUTBOX.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M")
    dest = OUTBOX / f"market_pulse_{stamp}.md"
    shutil.copy2(md_path, dest)
    # aussi une copie "latest"
    shutil.copy2(md_path, OUTBOX / "latest.md")
    return dest


def send_email(md_path: Path) -> bool:
    host = os.environ.get("MARKET_PULSE_SMTP_HOST")
    user = os.environ.get("MARKET_PULSE_SMTP_USER")
    password = os.environ.get("MARKET_PULSE_SMTP_PASS")
    mail_from = os.environ.get("MARKET_PULSE_MAIL_FROM", user)
    mail_to = os.environ.get("MARKET_PULSE_MAIL_TO", "")
    port = int(os.environ.get("MARKET_PULSE_SMTP_PORT", "587"))

    if not all([host, user, password, mail_to]):
        return False

    recipients = [x.strip() for x in mail_to.split(",") if x.strip()]
    body = md_path.read_text(encoding="utf-8")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Market Pulse — {dt.date.today().isoformat()}"
    msg["From"] = mail_from
    msg["To"] = ", ".join(recipients)
    msg.attach(MIMEText(body, "plain", "utf-8"))

    with smtplib.SMTP(host, port, timeout=30) as smtp:
        smtp.starttls()
        smtp.login(user, password)
        smtp.sendmail(mail_from, recipients, msg.as_string())
    return True


def send_webhook(md_path: Path) -> bool:
    url = os.environ.get("MARKET_PULSE_WEBHOOK_URL")
    if not url:
        return False
    import requests
    text = md_path.read_text(encoding="utf-8")
    # Compatible Slack / Discord (content) / générique
    payload = {"text": text[:3500], "content": text[:3500]}
    r = requests.post(url, json=payload, timeout=20)
    r.raise_for_status()
    return True


def main():
    parser = argparse.ArgumentParser(description="Envoi du rapport Market Pulse")
    parser.add_argument("--no-email", action="store_true", help="Ne pas tenter l'email")
    parser.add_argument("--no-webhook", action="store_true", help="Ne pas tenter le webhook")
    args = parser.parse_args()

    md = ensure_report()
    dest = copy_to_outbox(md)
    print(f"→ Copié vers {dest}")

    if not args.no_email:
        try:
            if send_email(md):
                print("→ Email envoyé")
            else:
                print("→ Email non configuré (variables SMTP absentes)")
        except Exception as e:
            print(f"→ Email échoué : {e}")

    if not args.no_webhook:
        try:
            if send_webhook(md):
                print("→ Webhook envoyé")
            else:
                print("→ Webhook non configuré (MARKET_PULSE_WEBHOOK_URL absent)")
        except Exception as e:
            print(f"→ Webhook échoué : {e}")

    print("OK")


if __name__ == "__main__":
    main()
