from kerykon.heal import record_crash
import asyncio, os
from pathlib import Path
import httpx
from kerykon.core import _friendly_err, _scheduler, ask
from kerykon.skills import seed_workspace

def _load_env():
    p = Path.home() / ".kerykon" / ".env"
    if not p.exists():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))

async def _run_bot():
    _load_env()
    tok = os.getenv("BOT_TOKEN", "").strip()
    admin = os.getenv("ADMIN_CHAT_ID", "").strip()
    if not tok:
        print("Set BOT_TOKEN in ~/.kerykon/.env first.")
        return
    seed_workspace(Path.home() / ".kerykon")
    api = f"https://api.telegram.org/bot{tok}"
    offset = 0
    print("Kerykon Telegram bot online. Press Ctrl+C to stop.")
    async with httpx.AsyncClient(timeout=40) as http:
        sched = asyncio.create_task(_scheduler(http))
        try:
            while True:
                try:
                    r = (await http.get(f"{api}/getUpdates", params={"timeout": 25, "offset": offset}, timeout=35)).json()
                    if not r.get("ok"):
                        code = r.get("error_code")
                        if code == 401:
                            print("Error: Invalid BOT_TOKEN in ~/.kerykon/.env"); return
                        if code == 409:
                            print("Error: Another kerykon bot is already running (run: pkill -f \"kerykon bot\")"); return
                        print(f"Telegram error: {r.get('description', 'Unknown error')}")
                        await asyncio.sleep(20); continue
                    for u in r.get("result", []):
                        offset = u["update_id"] + 1
                        msg = u.get("message") or {}
                        cid = str(msg.get("chat", {}).get("id", ""))
                        txt = (msg.get("text") or "").strip()
                        if not cid or not txt or (admin and cid != admin):
                            continue
                        if txt in ("/start", "/help"):
                            reply = "Kerykon online. Send any task or question."
                        else:
                            try:
                                res = await ask(txt, client=http)
                                reply = res[0] if isinstance(res, tuple) else str(res)
                            except Exception as e:
                                reply = f"Error: {_friendly_err(e)}"
                        for i in range(0, len(reply) or 1, 4000):
                            await http.post(f"{api}/sendMessage", json={"chat_id": cid, "text": reply[i:i+4000]})
                except Exception as e:
                    print(f"Poll error: {_friendly_err(e)}")
                    await asyncio.sleep(20)
        finally:
            sched.cancel()

async def run_bot():
    await _run_bot()
