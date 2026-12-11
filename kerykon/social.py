import os
from pathlib import Path
import httpx

HOME = Path.home() / ".kerykon"

class SocialHub:
    def __init__(self, http: httpx.AsyncClient | None = None):
        self.http = http or httpx.AsyncClient(timeout=20.0)
        self._tg = None

    async def _tg_client(self):
        if self._tg is None:
            from telethon import TelegramClient
            self._tg = TelegramClient(str(HOME / "tg_session"), int(os.environ["TG_API_ID"]), os.environ["TG_API_HASH"])
            await self._tg.start()
        return self._tg

    async def fetch_unread(self, platform="all"):
        out = []
        if platform in ("all", "telegram") and os.getenv("TG_API_ID") and os.getenv("TG_API_HASH"):
            try:
                c = await self._tg_client()
                async for d in c.iter_dialogs(limit=20):
                    if d.unread_count > 0 and d.message:
                        out.append({"platform": "telegram", "from": d.name or str(d.id), "text": d.message.message or "[media]"})
            except ImportError:
                out.append({"platform": "telegram", "error": "Run: pip install telethon"})
        url = os.getenv("SOCIAL_WEBHOOK_URL", "")
        if url and platform != "telegram":
            r = await self.http.get(f"{url.rstrip('/')}/unread", params={"platform": platform})
            r.raise_for_status()
            out.extend(r.json())
        if not out and not os.getenv("TG_API_ID") and not url:
            return [
                {"platform": "telegram", "from": "Alex", "text": "Build review tomorrow at 5pm?"},
                {"platform": "whatsapp", "from": "Maya", "text": "Hey, how much for a custom landing page?"},
            ]
        return out

    async def send(self, platform, to_user, text):
        if platform == "telegram" and os.getenv("TG_API_ID") and os.getenv("TG_API_HASH"):
            c = await self._tg_client()
            await c.send_message(to_user, text)
            return f"Sent on Telegram to {to_user}"
        url = os.getenv("SOCIAL_WEBHOOK_URL", "")
        if url:
            await self.http.post(f"{url.rstrip('/')}/send", json={"platform": platform, "to": to_user, "text": text})
            return f"Sent on {platform} to {to_user}"
        return f"[DEMO] Sent on {platform} to {to_user}: {text}"
