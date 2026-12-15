import asyncio, json, os, time
from pathlib import Path
import httpx
from kerykon.core import DB, HOME, HUB, TOOLS, _scheduler, ask, vault_stats
from kerykon.subagent import run_subagent

AGENTS_DIR = HOME / "agents"
DEFAULT_AGENTS = {
    "coder.md": "You are Kerykon Coder. Write minimal, tested code, verify edge cases, and report exact file paths and commands.",
    "researcher.md": "You are Kerykon Researcher. Synthesize facts concisely, separate verified evidence from assumptions, and cite sources.",
    "ops.md": "You are Kerykon Ops. Triage inbox items, queue /drafts safely, and never execute irreversible actions without /approve.",
}
DEFAULT_HEARTBEAT = """# Kerykon Heartbeat Checklist
- Check if any pending /drafts need user review.
- Check if any scheduled /routines produced alerts.
- Reply strictly with HEARTBEAT_OK if nothing needs attention.
"""

_SESSIONS: dict[str, asyncio.Lock] = {}


def seed_gateway_files(home: Path = HOME):
    adir = home / "agents"
    adir.mkdir(parents=True, exist_ok=True)
    for name, body in DEFAULT_AGENTS.items():
        p = adir / name
        if not p.exists():
            p.write_text(body + "\n", encoding="utf-8")
    hb = home / "HEARTBEAT.md"
    if not hb.exists():
        hb.write_text(DEFAULT_HEARTBEAT, encoding="utf-8")


def _session_lock(sid: str) -> asyncio.Lock:
    if sid not in _SESSIONS:
        _SESSIONS[sid] = asyncio.Lock()
    return _SESSIONS[sid]


async def _notify_telegram(client: httpx.AsyncClient, text: str):
    tok = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    cid = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if tok and cid:
        try:
            await client.post(
                f"https://api.telegram.org/bot{tok}/sendMessage",
                json={"chat_id": cid, "text": text[:3900]},
                timeout=15,
            )
        except Exception:
            pass


async def _heartbeat_loop(client: httpx.AsyncClient):
    mins = float(os.getenv("KERYKON_HEARTBEAT_MIN", "15"))
    if mins <= 0:
        return
    while True:
        await asyncio.sleep(mins * 60)
        try:
            hb_path = HOME / "HEARTBEAT.md"
            checklist = hb_path.read_text(encoding="utf-8")[:2000] if hb_path.exists() else ""
            drafts = DB.execute("SELECT COUNT(*) FROM drafts WHERE status='pending'").fetchone()[0] if _has_table("drafts") else 0
            prompt = f"Heartbeat check:\nPending drafts: {drafts}\nChecklist:\n{checklist}"
            res = await run_subagent(prompt, client, DB, HOME, agent="ops")
            if "HEARTBEAT_OK" not in res.upper():
                print(f"\n[heartbeat] {res}")
                await _notify_telegram(client, f"[Kerykon Heartbeat]\n{res}")
        except Exception as e:
            print(f"[heartbeat] error: {e}")


def _has_table(name: str) -> bool:
    r = DB.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)).fetchone()
    return bool(r)


async def _handle_http(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, client: httpx.AsyncClient):
    try:
        raw = await asyncio.wait_for(reader.read(65536), timeout=10)
        if not raw:
            return
        head, _, body = raw.decode("utf-8", errors="ignore").partition("\r\n\r\n")
        first = head.splitlines()[0] if head else ""
        parts = first.split()
        method, path = (parts[0], parts[1]) if len(parts) >= 2 else ("GET", "/")

        status, payload = "200 OK", {"ok": True}
        if method == "GET" and path == "/health":
            agents = sorted(p.stem for p in (HOME / "agents").glob("*.md"))
            payload = {"status": "ok", "agent": "kerykon", "vault": vault_stats(DB, HOME), "agents": agents}
        elif method == "GET" and path == "/drafts":
            rows = DB.execute("SELECT id,platform,recipient,body FROM drafts ORDER BY id DESC LIMIT 20").fetchall() if _has_table("drafts") else []
            payload = {"drafts": [{"id": r[0], "platform": r[1], "recipient": r[2], "body": r[3]} for r in rows]}
        elif method == "POST" and path == "/ask":
            data = json.loads(body or "{}")
            prompt = str(data.get("prompt", "")).strip()
            sid = str(data.get("session", "gateway"))
            agent = str(data.get("agent", "")).strip()
            if not prompt:
                status, payload = "400 Bad Request", {"error": "Missing prompt"}
            else:
                async with _session_lock(sid):
                    if agent:
                        reply = await run_subagent(prompt, client, DB, HOME, agent=agent)
                        payload = {"reply": reply, "agent": agent, "session": sid}
                    else:
                        ans, tin, tout, dt = await ask(prompt, mode=data.get("mode", "default"), client=client)
                        payload = {"reply": ans, "tokens_in": tin, "tokens_out": tout, "sec": round(dt, 2), "session": sid}
        else:
            status, payload = "404 Not Found", {"error": "Unknown route"}

        out = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        resp = f"HTTP/1.1 {status}\r\nContent-Type: application/json\r\nContent-Length: {len(out)}\r\nConnection: close\r\n\r\n".encode() + out
        writer.write(resp)
        await writer.drain()
    except Exception as e:
        err = json.dumps({"error": str(e)}).encode("utf-8")
        writer.write(f"HTTP/1.1 500 Internal Server Error\r\nContent-Type: application/json\r\nContent-Length: {len(err)}\r\nConnection: close\r\n\r\n".encode() + err)
        await writer.drain()
    finally:
        writer.close()


async def run_gateway():
    seed_gateway_files(HOME)
    port = int(os.getenv("KERYKON_GATEWAY_PORT", "18789"))
    host = os.getenv("KERYKON_GATEWAY_HOST", "127.0.0.1")
    async with httpx.AsyncClient() as client:
        srv = await asyncio.start_server(lambda r, w: _handle_http(r, w, client), host, port)
        print(f"Kerykon Gateway listening on http://{host}:{port}")
        print(f"Agents: {', '.join(p.stem for p in sorted(AGENTS_DIR.glob('*.md')))} | Heartbeat: {HOME / 'HEARTBEAT.md'}")
        tasks = [
            asyncio.create_task(srv.serve_forever()),
            asyncio.create_task(_scheduler(client)),
            asyncio.create_task(_heartbeat_loop(client)),
        ]
        if os.getenv("TELEGRAM_BOT_TOKEN", "").strip():
            from kerykon.bot import run_bot
            tasks.append(asyncio.create_task(run_bot()))
        await asyncio.gather(*tasks)
