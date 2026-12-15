import asyncio, base64, json, os, ssl
from urllib.parse import urlparse
import httpx
from kerykon.core import DB, HOME, ask
from kerykon.discord_bot import _ws_recv, _ws_send
from kerykon.security import check_pairing
from kerykon.subagent import run_subagent

async def run_slack_bot() -> None:
    app_tok = os.getenv("SLACK_APP_TOKEN", "").strip()
    bot_tok = os.getenv("SLACK_BOT_TOKEN", "").strip()
    if not app_tok or not bot_tok:
        raise RuntimeError("SLACK_APP_TOKEN and SLACK_BOT_TOKEN required in ~/.kerykon/.env")
    agents = {p.stem for p in (HOME / "agents").glob("*.md")} if (HOME / "agents").exists() else set()

    async with httpx.AsyncClient() as client:
        while True:
            try:
                res = (await client.post("https://slack.com/api/apps.connections.open", headers={"Authorization": f"Bearer {app_tok}"}, timeout=15)).json()
                if not res.get("ok"): raise RuntimeError(res.get("error", "Slack open failed"))
                u = urlparse(res["url"])
                r, w = await asyncio.open_connection(u.hostname, 443, ssl=ssl.create_default_context())
                key = base64.b64encode(os.urandom(16)).decode()
                path = u.path + (f"?{u.query}" if u.query else "")
                w.write(f"GET {path} HTTP/1.1\r\nHost: {u.hostname}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
                await w.drain()
                while await r.readline() not in (b"\r\n", b"\n", b""): pass
                print("Slack Bot connected (Socket Mode)", flush=True)

                while True:
                    raw = await _ws_recv(r, w)
                    if raw is None: break
                    pkt = json.loads(raw)
                    if pkt.get("envelope_id"):
                        await _ws_send(w, 1, json.dumps({"envelope_id": pkt["envelope_id"]}).encode())
                    ev = (pkt.get("payload") or {}).get("event") or {}
                    if ev.get("type") not in ("message", "app_mention") or ev.get("bot_id") or ev.get("subtype"):
                        continue
                    txt = (ev.get("text") or "").strip()
                    uid, ch = str(ev.get("user", "")), str(ev.get("channel", ""))
                    if not txt or not ch: continue
                    gate = check_pairing("slack", uid)
                    if gate:
                        out = gate
                    elif txt.startswith("@") and txt[1:].partition(" ")[0] in agents:
                        ag, _, rest = txt[1:].partition(" ")
                        out = await run_subagent(rest.strip(), client, DB, HOME, agent=ag)
                    else:
                        ans = await ask(txt, client=client)
                        out = ans[0] if isinstance(ans, tuple) else str(ans)
                    await client.post("https://slack.com/api/chat.postMessage", headers={"Authorization": f"Bearer {bot_tok}"}, json={"channel": ch, "text": out[:3900], "thread_ts": ev.get("thread_ts") or ev.get("ts")}, timeout=20)
            except asyncio.CancelledError:
                raise
            except Exception as e:
                print(f"Slack reconnect in 5s: {e}", flush=True)
                await asyncio.sleep(5)
