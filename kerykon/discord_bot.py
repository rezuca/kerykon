import asyncio, base64, json, os, ssl, struct
import httpx
from kerykon.core import DB, HOME, ask
from kerykon.security import check_pairing
from kerykon.subagent import run_subagent

async def _ws_send(w, op: int, data: bytes) -> None:
    hdr = bytearray([0x80 | op])
    n = len(data)
    if n < 126: hdr.append(0x80 | n)
    elif n < 65536: hdr.extend([0x80 | 126, *struct.pack("!H", n)])
    else: hdr.extend([0x80 | 127, *struct.pack("!Q", n)])
    m = os.urandom(4)
    w.write(bytes(hdr) + m + bytes(b ^ m[i % 4] for i, b in enumerate(data)))
    await w.drain()

async def _ws_recv(r, w) -> str | None:
    buf = bytearray()
    while True:
        b1, b2 = await r.readexactly(2)
        fin, op = (b1 >> 7) & 1, b1 & 0x0F
        ln = b2 & 0x7F
        if ln == 126: ln = struct.unpack("!H", await r.readexactly(2))[0]
        elif ln == 127: ln = struct.unpack("!Q", await r.readexactly(8))[0]
        mask = await r.readexactly(4) if (b2 >> 7) & 1 else b""
        pay = await r.readexactly(ln)
        if mask: pay = bytes(b ^ mask[i % 4] for i, b in enumerate(pay))
        if op == 8: return None
        if op == 9: await _ws_send(w, 10, pay); continue
        buf.extend(pay)
        if fin: return buf.decode("utf-8", "ignore")

async def _reply_discord(client: httpx.AsyncClient, tok: str, ch: str, msg_id: str, text: str) -> None:
    for i in range(0, len(text), 1900):
        await client.post(
            f"https://discord.com/api/v10/channels/{ch}/messages",
            headers={"Authorization": f"Bot {tok}"},
            json={"content": text[i:i+1900], "message_reference": {"message_id": msg_id}},
            timeout=20,
        )

async def run_discord_bot() -> None:
    tok = os.getenv("DISCORD_BOT_TOKEN", "").strip()
    if not tok:
        raise RuntimeError("DISCORD_BOT_TOKEN missing in ~/.kerykon/.env")
    allow = {x.strip() for x in os.getenv("DISCORD_ALLOW_USERS", "").split(",") if x.strip()}
    agents = {p.stem for p in (HOME / "agents").glob("*.md")} if (HOME / "agents").exists() else set()

    async with httpx.AsyncClient() as client:
        while True:
            hb_task = None
            try:
                r, w = await asyncio.open_connection("gateway.discord.gg", 443, ssl=ssl.create_default_context())
                key = base64.b64encode(os.urandom(16)).decode()
                w.write(f"GET /?v=10&encoding=json HTTP/1.1\r\nHost: gateway.discord.gg\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
                await w.drain()
                while await r.readline() not in (b"\r\n", b"\n", b""): pass

                seq, bot_id = None, ""
                async def _hb(iv: float):
                    while True:
                        await asyncio.sleep(iv)
                        await _ws_send(w, 1, json.dumps({"op": 1, "d": seq}).encode())

                while True:
                    raw = await _ws_recv(r, w)
                    if raw is None: break
                    pkt = json.loads(raw)
                    if pkt.get("s") is not None: seq = pkt["s"]
                    op, t, d = pkt.get("op"), pkt.get("t"), pkt.get("d") or {}
                    if op == 10:
                        hb_task = asyncio.create_task(_hb(d["heartbeat_interval"] / 1000.0))
                        await _ws_send(w, 2, json.dumps({"op": 2, "d": {"token": tok, "intents": 37377, "properties": {"os": "linux", "browser": "kerykon", "device": "kerykon"}}}).encode())
                        print("Discord Bot connected (Gateway v10)", flush=True)
                    elif op == 0 and t == "READY":
                        bot_id = str((d.get("user") or {}).get("id", ""))
                    elif op == 0 and t == "MESSAGE_CREATE":
                        au = d.get("author") or {}
                        if au.get("bot") or (allow and str(au.get("id")) not in allow): continue
                        txt = (d.get("content") or "").strip()
                        if d.get("guild_id"):
                            m1, m2 = f"<@{bot_id}>", f"<@!{bot_id}>"
                            if txt.startswith(m1): txt = txt[len(m1):].strip()
                            elif txt.startswith(m2): txt = txt[len(m2):].strip()
                            elif txt.startswith("!k "): txt = txt[3:].strip()
                            else: continue
                        if not txt: continue
                        gate = check_pairing("discord", str(au.get("id")))
                        if gate:
                            await _reply_discord(client, tok, str(d["channel_id"]), str(d["id"]), gate); continue
                        if txt.startswith("@") and txt[1:].partition(" ")[0] in agents:
                            ag, _, rest = txt[1:].partition(" ")
                            out = await run_subagent(rest.strip(), client, DB, HOME, agent=ag)
                        else:
                            res = await ask(txt, client=client)
                            out = res[0] if isinstance(res, tuple) else str(res)
                        await _reply_discord(client, tok, str(d["channel_id"]), str(d["id"]), out or "(empty)")
            except asyncio.CancelledError:
                raise
            except Exception as e:
                print(f"Discord reconnect in 5s: {e}", flush=True)
                await asyncio.sleep(5)
            finally:
                if hb_task: hb_task.cancel()
