import os
import httpx

class SocialHub:
    async def fetch_unread(self, platform: str = "all"):
        url = os.getenv("SOCIAL_WEBHOOK_URL", "").strip()
        if url:
            try:
                async with httpx.AsyncClient(timeout=8) as c:
                    r = await c.get(f"{url.rstrip('/')}/unread", params={"platform": platform})
                    if r.status_code == 200: return r.json()
            except Exception:
                pass
        return [{"platform": platform, "from": "system", "text": "No live bridge unread items (set BOT_TOKEN or SOCIAL_WEBHOOK_URL)."}]

    async def send_reply(self, platform: str, recipient: str, body: str) -> str:
        p = (platform or "").lower()
        async with httpx.AsyncClient(timeout=12) as c:
            if p == "telegram" and os.getenv("BOT_TOKEN"):
                chat_id = recipient if recipient.lstrip("-").isdigit() else os.getenv("ADMIN_CHAT_ID", "")
                r = await c.post(f"https://api.telegram.org/bot{os.getenv('BOT_TOKEN')}/sendMessage",
                                 json={"chat_id": chat_id, "text": body})
                return "Sent via Telegram" if r.status_code == 200 else f"Telegram err {r.status_code}"
            if p == "discord" and os.getenv("DISCORD_WEBHOOK_URL"):
                r = await c.post(os.getenv("DISCORD_WEBHOOK_URL"), json={"content": f"**To {recipient}:** {body}"})
                return "Sent via Discord" if r.status_code in (200, 204) else f"Discord err {r.status_code}"
            if p == "slack" and os.getenv("SLACK_WEBHOOK_URL"):
                r = await c.post(os.getenv("SLACK_WEBHOOK_URL"), json={"text": f"*To {recipient}:* {body}"})
                return "Sent via Slack" if r.status_code == 200 else f"Slack err {r.status_code}"
            if os.getenv("SOCIAL_WEBHOOK_URL"):
                r = await c.post(f"{os.getenv('SOCIAL_WEBHOOK_URL').rstrip('/')}/send",
                                 json={"platform": platform, "to": recipient, "text": body})
                return "Sent via Bridge" if r.status_code == 200 else f"Bridge err {r.status_code}"
        return f"Approved locally (configure {platform.upper()} webhook/token in ~/.kerykon/.env to auto-send)."
