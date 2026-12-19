"""
kerykon/social.py — Live Gmail IMAP (read) + SMTP (send) + social webhook bridge.

Uses Python stdlib (imaplib, smtplib, email) so zero extra packages are required.
Reads GMAIL_USER and GMAIL_APP_PASS from environment (~/.kerykon/.env).
"""

from __future__ import annotations

import asyncio
import email
import imaplib
import os
import smtplib
from email.header import decode_header
from email.message import EmailMessage
from typing import Dict, List

import httpx


def _decode_hdr(value: str) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    out: List[str] = []
    for chunk, enc in parts:
        if isinstance(chunk, bytes):
            try:
                out.append(chunk.decode(enc or "utf-8", errors="replace"))
            except Exception:
                out.append(chunk.decode("utf-8", errors="replace"))
        else:
            out.append(str(chunk))
    return "".join(out).strip()


def _gmail_creds() -> tuple[str, str]:
    user = os.getenv("GMAIL_USER", "").strip()
    pw = os.getenv("GMAIL_APP_PASS", "").strip().replace(" ", "")
    if not user or not pw or "your.email" in user:
        return "", ""
    return user, pw


def _fetch_gmail_unread_sync(limit: int = 10) -> List[Dict[str, str]]:
    user, pw = _gmail_creds()
    if not user or not pw:
        return []

    mail = None
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com", 993, timeout=12)
        mail.login(user, pw)
        mail.select("INBOX", readonly=True)

        status, data = mail.search(None, "UNSEEN")
        if status != "OK" or not data or not data[0]:
            return []

        ids = data[0].split()[-limit:]
        items: List[Dict[str, str]] = []
        for msg_id in reversed(ids):
            st, msg_data = mail.fetch(msg_id, "(BODY.PEEK[HEADER.FIELDS (FROM SUBJECT DATE)])")
            if st != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                continue
            msg = email.message_from_bytes(msg_data[0][1])
            sender = _decode_hdr(msg.get("From", ""))
            subject = _decode_hdr(msg.get("Subject", "(no subject)"))
            date = _decode_hdr(msg.get("Date", ""))
            items.append(
                {
                    "platform": "gmail",
                    "from": sender,
                    "subject": subject,
                    "date": date,
                    "text": f"{subject} ({date})" if date else subject,
                }
            )
        return items
    except imaplib.IMAP4.error as exc:
        return [{"platform": "gmail", "from": "system", "text": f"Gmail login error: {exc}"}]
    except Exception as exc:
        return [{"platform": "gmail", "from": "system", "text": f"Gmail fetch error: {exc}"}]
    finally:
        if mail is not None:
            try:
                mail.logout()
            except Exception:
                pass


def _send_gmail_sync(recipient: str, body: str) -> str:
    user, pw = _gmail_creds()
    if not user or not pw:
        return "Gmail not configured (set GMAIL_USER and GMAIL_APP_PASS in ~/.kerykon/.env)."

    to_addr = (recipient or "").strip()
    if "@" not in to_addr:
        return f"Invalid recipient email address: {recipient}"

    subject = "Message from Kerykon"
    content = body or ""
    lines = content.splitlines()
    if lines and lines[0].lower().startswith("subject:"):
        subject = lines[0].split(":", 1)[1].strip() or subject
        content = "\n".join(lines[1:]).lstrip()

    msg = EmailMessage()
    msg["From"] = user
    msg["To"] = to_addr
    msg["Subject"] = subject
    msg.set_content(content)

    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as smtp:
            smtp.login(user, pw)
            smtp.send_message(msg)
        return f"Sent email via Gmail to {to_addr}"
    except smtplib.SMTPException as exc:
        return f"Gmail SMTP error: {exc}"
    except Exception as exc:
        return f"Gmail send error: {exc}"


class SocialHub:
    async def fetch_unread(self, platform: str = "all") -> List[Dict[str, str]]:
        p = (platform or "all").lower()

        if p in ("all", "gmail", "email", "mail", "inbox"):
            gmail_items = await asyncio.to_thread(_fetch_gmail_unread_sync, 10)
            if gmail_items:
                return gmail_items
            user, pw = _gmail_creds()
            if user and pw:
                return [{"platform": "gmail", "from": "system", "text": "No unread Gmail messages."}]

        url = os.getenv("SOCIAL_WEBHOOK_URL", "").strip()
        if url:
            try:
                async with httpx.AsyncClient(timeout=8) as c:
                    r = await c.get(f"{url.rstrip('/')}/unread", params={"platform": platform})
                    if r.status_code == 200:
                        return r.json()
            except Exception:
                pass

        return [
            {
                "platform": platform,
                "from": "system",
                "text": "No live bridge unread items (set GMAIL_USER/GMAIL_APP_PASS or SOCIAL_WEBHOOK_URL).",
            }
        ]

    async def send_reply(self, platform: str, recipient: str, body: str) -> str:
        p = (platform or "").lower()

        if p in ("gmail", "email", "mail", "inbox"):
            return await asyncio.to_thread(_send_gmail_sync, recipient, body)

        async with httpx.AsyncClient(timeout=12) as c:
            if p == "telegram" and os.getenv("BOT_TOKEN"):
                chat_id = recipient if recipient.lstrip("-").isdigit() else os.getenv("ADMIN_CHAT_ID", "")
                r = await c.post(
                    f"https://api.telegram.org/bot{os.getenv('BOT_TOKEN')}/sendMessage",
                    json={"chat_id": chat_id, "text": body},
                )
                return "Sent via Telegram" if r.status_code == 200 else f"Telegram err {r.status_code}"

            if p == "discord" and os.getenv("DISCORD_WEBHOOK_URL"):
                r = await c.post(
                    os.getenv("DISCORD_WEBHOOK_URL"),
                    json={"content": f"**To {recipient}:** {body}"},
                )
                return "Sent via Discord" if r.status_code in (200, 204) else f"Discord err {r.status_code}"

            if p == "slack" and os.getenv("SLACK_WEBHOOK_URL"):
                r = await c.post(
                    os.getenv("SLACK_WEBHOOK_URL"),
                    json={"text": f"*To {recipient}:* {body}"},
                )
                return "Sent via Slack" if r.status_code == 200 else f"Slack err {r.status_code}"

            if os.getenv("SOCIAL_WEBHOOK_URL"):
                r = await c.post(
                    f"{os.getenv('SOCIAL_WEBHOOK_URL').rstrip('/')}/send",
                    json={"platform": platform, "to": recipient, "text": body},
                )
                return "Sent via Bridge" if r.status_code == 200 else f"Bridge err {r.status_code}"

        return f"Approved locally (configure {platform.upper()} webhook/token in ~/.kerykon/.env to auto-send)."