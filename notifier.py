"""
Email notifier.

Sends one digest email per run containing all newly-found qualifying listings.
Uses plain SMTP so it works with Gmail (app password), Fastmail, SES SMTP, etc.

Credentials come from environment variables (set as GitHub Actions secrets):
  SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS, ALERT_TO

If SMTP_HOST is unset, we run in DRY-RUN mode and just print the email. That's
what lets you test the whole pipeline locally without sending anything.
"""
from __future__ import annotations

import os
import ssl
import smtplib
import logging
from email.message import EmailMessage

from models import Listing

log = logging.getLogger("notifier")


def _build_body(listings: list[Listing]) -> str:
    lines = [
        f"Found {len(listings)} World Cup Final 100s-section listing(s) "
        f"under your price ceiling:\n",
    ]
    # Cheapest first - that's what you want to act on.
    for L in sorted(listings, key=lambda x: x.listed_price):
        lines.append(
            f"  ${L.listed_price:,.2f}  |  "
            f"Sec {L.section} Row {L.row or '-'}  |  "
            f"x{L.quantity}  |  {L.source}\n"
            f"     {L.url}\n"
        )
    return "\n".join(lines)


def notify(listings: list[Listing]) -> None:
    if not listings:
        log.info("nothing to notify")
        return

    body = _build_body(listings)
    subject = (
        f"⚽ {len(listings)} WC Final 100s ticket(s) under ceiling "
        f"(from ${min(l.listed_price for l in listings):,.0f})"
    )

    host = os.environ.get("SMTP_HOST")
    if not host:
        # DRY RUN: pipeline works, just no send. Great for local testing.
        log.info("DRY-RUN (no SMTP_HOST). Email that would be sent:\n%s\n%s",
                 subject, body)
        return

    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = os.environ["SMTP_USER"]
    msg["To"] = os.environ["ALERT_TO"]
    msg.set_content(body)

    port = int(os.environ.get("SMTP_PORT", "465"))
    ctx = ssl.create_default_context()
    with smtplib.SMTP_SSL(host, port, context=ctx) as server:
        server.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
        server.send_message(msg)
    log.info("sent alert email to %s", os.environ["ALERT_TO"])
