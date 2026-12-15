import asyncio
import hmac
import json
import os
import time
from pathlib import Path
import httpx

from kerykon.core import (
    DB,
    HOME,
    HUB,
    FALLBACK_MODEL,
    CLOUD_URL,
    ask,
    _scheduler,
    vault_stats,
)
from kerykon.subagent import run_subagent

_LOCKS: dict[str, asyncio.Lock] = {}

DEFAULT_HEARTBEAT = """# HEARTBEAT.md
Check if there are any pending drafts, overdue routines, or urgent reminders.
If nothing needs the user's attention right now, reply with exactly: HEARTBEAT_OK
"""

DEFAULT_AGENTS = {
    "coder.md": "You are Kerykon Coder. Write clean, minimal, bug-free code, commands, and patches. Prefer exact diffs and verification steps.",
    "researcher.md": "You are Kerykon Researcher. Synthesize concise, fact-checked answers with clear trade-offs and zero fluff.",
    "ops.md": "You are Kerykon Ops. Focus on Termux, Linux, git, process management, and safe reversible shell diagnostics.",
}

CONTROL_UI_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Kerykon Control UI</title>
<style>
  :root{--bg:#0b0d12;--card:#131722;--bd:#23293a;--tx:#e6edf7;--mut:#8b95a7;--acc:#ff6b3d;--ok:#22c55e;--bad:#ef4444}
  *{box-sizing:border-box} body{margin:0;background:var(--bg);color:var(--tx);font:14px/1.5 system-ui,-apple-system,sans-serif;display:flex;flex-direction:column;height:100dvh}
  header{padding:12px 16px;border-bottom:1px solid var(--bd);display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;background:var(--card)}
  .brand{font-weight:700;letter-spacing:.4px} .pill{font-size:12px;padding:3px 8px;border-radius:99px;background:#1c2231;color:var(--mut);border:1px solid var(--bd)}
  main{flex:1;overflow:auto;padding:14px;display:flex;flex-direction:column;gap:12px;max-width:860px;width:100%;margin:0 auto}
  .msg{padding:10px 13px;border-radius:12px;max-width:88%;white-space:pre-wrap;word-break:break-word}
  .user{align-self:flex-end;background:var(--acc);color:#fff}
  .bot{align-self:flex-start;background:var(--card);border:1px solid var(--bd)}
  .meta{font-size:11px;color:var(--mut);margin-top:4px}
  .drafts{background:var(--card);border:1px solid var(--bd);border-radius:12px;padding:10px 12px;display:none}
  .draft-row{display:flex;justify-content:space-between;align-items:center;gap:8px;padding:6px 0;border-top:1px solid var(--bd)}
  .draft-row:first-child{border-top:0}
  footer{padding:10px 14px;border-top:1px solid var(--bd);background:var(--card);display:flex;gap:8px;flex-wrap:wrap;max-width:860px;width:100%;margin:0 auto}
  select,input,button{background:#0f131d;color:var(--tx);border:1px solid var(--bd);border-radius:10px;padding:9px 11px;font:inherit}
  input{flex:1;min-width:160px} button{background:var(--acc);border-color:var(--acc);color:#fff;font-weight:600;cursor:pointer}
  .btn-sm{padding:4px 9px;font-size:12px;border-radius:7px} .ok{background:var(--ok);border-color:var(--ok)} .bad{background:var(--bad);border-color:var(--bad)}
</style></head><body>
<header>
  <div><span class="brand">KERYKON</span> <span class="pill" id="stats">connecting...</span></div>
  <div style="display:flex;gap:6px;align-items:center">
    <select id="agent"><option value="">default</option></select>
    <button class="btn-sm" style="background:#1c2231;border-color:var(--bd)" onclick="setTok()">Token</button>
  </div>
</header>
<main id="chat">
  <div class="drafts" id="draftsBox"><strong>Pending Drafts</strong><div id="draftsList"></div></div>
</main>
<footer>
  <input id="inp" placeholder="Ask Kerykon or route to @agent..." onkeydown="if(event.key==='Enter')send()">
  <button onclick="send()">Send</button>
</footer>
<script>
const hdrs=()=> {const t=localStorage.getItem('kerykon_tok')||''; return t?{'Authorization':'Bearer '+t,'Content-Type':'application/json'}:{'Content-Type':'application/json'};};
function setTok(){const t=prompt('Gateway Bearer Token (leave blank if none):',localStorage.getItem('kerykon_tok')||''); if(t!==null){localStorage.setItem('kerykon_tok',t.trim()); refresh();}}
function addMsg(cls,txt,meta=''){const c=document.getElementById('chat'),d=document.createElement('div');d.className='msg '+cls;d.textContent=txt;if(meta){const m=document.createElement('div');m.className='meta';m.textContent=meta;d.appendChild(m);}c.appendChild(d);c.scrollTop=c.scrollHeight;}
async function refresh(){
  try{
    const h=await (await fetch('/health')).json();
    document.getElementById('stats').textContent=`${h.vault.facts} facts · ${h.vault.kb} KB`;
    const sel=document.getElementById('agent'),cur=sel.value;
    sel.innerHTML='<option value="">default</option>'+(h.agents||[]).map(a=>`<option value="${a}">@${a}</option>`).join('');
    sel.value=cur;
    const dr=await fetch('/drafts',{headers:hdrs()});
    if(dr.ok){
      const dj=await dr.json(),box=document.getElementById('draftsBox'),list=document.getElementById('draftsList');
      if((dj.drafts||[]).length){
        box.style.display='block';
        list.innerHTML=dj.drafts.map(x=>`<div class="draft-row"><span>#${x.id}: ${x.summary||x.tool||JSON.stringify(x)}</span><span style="display:flex;gap:4px"><button class="btn-sm ok" onclick="act(${x.id},'approve')">Approve</button><button class="btn-sm bad" onclick="act(${x.id},'reject')">Reject</button></span></div>`).join('');
      } else box.style.display='none';
    }
  }catch(e){document.getElementById('stats').textContent='offline';}
}
async function act(id,action){await fetch('/approve',{method:'POST',headers:hdrs(),body:JSON.stringify({id,action})}); refresh();}
async function send(){
  const inp=document.getElementById('inp'),p=inp.value.trim(); if(!p)return; inp.value='';
  const ag=document.getElementById('agent').value;
  addMsg('user',ag?`@${ag} ${p}`:p);
  const r=await fetch('/ask',{method:'POST',headers:hdrs(),body:JSON.stringify({prompt:p,agent:ag,session:'web-ui'})});
  const j=await r.json();
  if(!r.ok){addMsg('bot','Error: '+(j.error||r.status));return;}
  addMsg('bot',j.reply||'(empty)',j.agent?`@${j.agent}`:`${j.sec||'?'}s · ${j.tokens_in||0}→${j.tokens_out||0} tok`);
  refresh();
}
refresh(); setInterval(refresh,15000);
</script></body></html>"""


def _seed_openclaw_files() -> None:
    hb = HOME / "HEARTBEAT.md"
    if not hb.exists():
        hb.write_text(DEFAULT_HEARTBEAT, encoding="utf-8")
    ag_dir = HOME / "agents"
    ag_dir.mkdir(parents=True, exist_ok=True)
    for name, body in DEFAULT_AGENTS.items():
        p = ag_dir / name
        if not p.exists():
            p.write_text(body + "\n", encoding="utf-8")


def _list_agents() -> list[str]:
    ag_dir = HOME / "agents"
    if not ag_dir.exists():
        return []
    return sorted(p.stem for p in ag_dir.glob("*.md"))


def _get_drafts() -> list[dict]:
    try:
        rows = DB.execute("SELECT * FROM drafts WHERE status='pending' ORDER BY id DESC LIMIT 20").fetchall()
        cols = [d[0] for d in DB.execute("SELECT * FROM drafts LIMIT 0").description]
        return [dict(zip(cols, r)) for r in rows]
    except Exception:
        return []


def _update_draft(draft_id: int, action: str) -> dict:
    status = "approved" if action == "approve" else "rejected"
    cur = DB.execute("UPDATE drafts SET status=? WHERE id=?", (status, draft_id))
    DB.commit()
    return {"ok": cur.rowcount > 0, "id": draft_id, "status": status}


async def _broadcast(text: str, client: httpx.AsyncClient) -> list[str]:
    sent = []
    tg_tok = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    tg_chat = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if tg_tok and tg_chat:
        try:
            await client.post(
                f"https://api.telegram.org/bot{tg_tok}/sendMessage",
                json={"chat_id": tg_chat, "text": text[:4000]},
                timeout=15,
            )
            sent.append("telegram")
        except Exception:
            pass

    dc_url = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
    if dc_url:
        try:
            await client.post(dc_url, json={"content": text[:1900]}, timeout=15)
            sent.append("discord")
        except Exception:
            pass

    sl_url = os.getenv("SLACK_WEBHOOK_URL", "").strip()
    if sl_url:
        try:
            await client.post(sl_url, json={"text": text[:3500]}, timeout=15)
            sent.append("slack")
        except Exception:
            pass

    ntfy = os.getenv("NTFY_TOPIC", "").strip()
    if ntfy:
        url = ntfy if ntfy.startswith("http") else f"https://ntfy.sh/{ntfy}"
        try:
            await client.post(url, content=text[:2000].encode("utf-8"), headers={"Title": "Kerykon Alert"}, timeout=15)
            sent.append("ntfy")
        except Exception:
            pass

    return sent


async def _heartbeat_loop(client: httpx.AsyncClient) -> None:
    mins = max(1, int(os.getenv("KERYKON_HEARTBEAT_MIN", "15")))
    while True:
        await asyncio.sleep(mins * 60)
        hb_file = HOME / "HEARTBEAT.md"
        if not hb_file.exists():
            continue
        checklist = hb_file.read_text(encoding="utf-8").strip()
        if not checklist:
            continue
        key = (os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
        if not key:
            continue
        try:
            drafts = len(_get_drafts())
            prompt = f"Heartbeat check ({time.strftime('%Y-%m-%d %H:%M')}). Pending drafts: {drafts}.\nChecklist:\n{checklist}"
            r = await client.post(
                CLOUD_URL,
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": FALLBACK_MODEL,
                    "messages": [
                        {"role": "system", "content": "Run the heartbeat checklist. If nothing needs attention, output ONLY: HEARTBEAT_OK"},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.1,
                    "max_tokens": 250,
                },
                timeout=30,
            )
            r.raise_for_status()
            out = (r.json()["choices"][0]["message"].get("content") or "").strip()
            if out and "HEARTBEAT_OK" not in out:
                await _broadcast(f"[Kerykon Heartbeat]\n{out}", client)
        except Exception:
            pass


async def _run_prompt(prompt: str, agent: str, session: str, client: httpx.AsyncClient) -> dict:
    if not agent and prompt.startswith("@"):
        head, _, rest = prompt[1:].partition(" ")
        if head in _list_agents() and rest.strip():
            agent, prompt = head, rest.strip()

    lock = _LOCKS.setdefault(session, asyncio.Lock())
    async with lock:
        if agent:
            reply = await run_subagent(prompt, client, DB, HOME, agent=agent)
            return {"reply": reply, "agent": agent, "session": session}
        res = await ask(prompt, client=client)
        if isinstance(res, tuple) and len(res) >= 4:
            return {"reply": res[0], "tokens_in": res[1], "tokens_out": res[2], "sec": round(res[3], 2), "session": session}
        if isinstance(res, dict):
            return {**res, "session": session}
        return {"reply": str(res), "session": session}


def _http_reply(writer: asyncio.StreamWriter, code: int, body: str | bytes, ctype: str = "application/json") -> None:
    raw = body.encode("utf-8") if isinstance(body, str) else body
    status = {200: "OK", 400: "Bad Request", 401: "Unauthorized", 404: "Not Found"}.get(code, "OK")
    head = f"HTTP/1.1 {code} {status}\r\nContent-Type: {ctype}; charset=utf-8\r\nContent-Length: {len(raw)}\r\nConnection: close\r\n\r\n"
    writer.write(head.encode("utf-8") + raw)


async def _handle_http(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, client: httpx.AsyncClient) -> None:
    try:
        req_line = await asyncio.wait_for(reader.readline(), timeout=10)
        if not req_line:
            return
        parts = req_line.decode("utf-8", "ignore").strip().split()
        if len(parts) < 2:
            return
        method, path = parts[0].upper(), parts[1].split("?")[0]

        headers: dict[str, str] = {}
        while True:
            line = await reader.readline()
            if not line or line in (b"\r\n", b"\n"):
                break
            k, _, v = line.decode("utf-8", "ignore").partition(":")
            headers[k.strip().lower()] = v.strip()

        clen = int(headers.get("content-length", "0") or 0)
        body = (await reader.readexactly(clen)).decode("utf-8", "ignore") if clen > 0 else ""

        if method == "GET" and path == "/health":
            _http_reply(writer, 200, json.dumps({"status": "ok", "agent": "kerykon", "vault": vault_stats(DB, HOME), "agents": _list_agents(), "auth": bool(os.getenv("KERYKON_GATEWAY_TOKEN", "").strip())}))
            return
        if method == "GET" and path in ("/", "/ui"):
            _http_reply(writer, 200, CONTROL_UI_HTML, "text/html")
            return

        tok = os.getenv("KERYKON_GATEWAY_TOKEN", "").strip()
        if tok:
            auth = headers.get("authorization", "")
            supplied = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
            if not hmac.compare_digest(supplied, tok):
                _http_reply(writer, 401, json.dumps({"error": "Unauthorized: invalid or missing Bearer token"}))
                return

        if method == "GET" and path == "/drafts":
            _http_reply(writer, 200, json.dumps({"drafts": _get_drafts()}))
        elif method == "POST" and path == "/approve":
            data = json.loads(body or "{}")
            did = int(data.get("id", 0))
            action = str(data.get("action", "approve")).lower()
            if not did or action not in ("approve", "reject"):
                _http_reply(writer, 400, json.dumps({"error": "Provide id and action (approve|reject)"}))
            else:
                _http_reply(writer, 200, json.dumps(_update_draft(did, action)))
        elif method == "POST" and (path == "/ask" or path.startswith("/webhook/")):
            data = json.loads(body or "{}")
            prompt = (data.get("prompt") or data.get("text") or data.get("message") or "").strip()
            if not prompt:
                _http_reply(writer, 400, json.dumps({"error": "Missing prompt"}))
            else:
                res = await _run_prompt(prompt, str(data.get("agent", "")).strip(), str(data.get("session", "gateway")), client)
                if path.startswith("/webhook/") and data.get("broadcast"):
                    res["broadcast"] = await _broadcast(res.get("reply", ""), client)
                _http_reply(writer, 200, json.dumps(res))
        else:
            _http_reply(writer, 404, json.dumps({"error": "Not found"}))
    except Exception as e:
        _http_reply(writer, 400, json.dumps({"error": str(e)}))
    finally:
        await writer.drain()
        writer.close()


async def run_gateway() -> None:
    _seed_openclaw_files()
    host = os.getenv("KERYKON_GATEWAY_HOST", "127.0.0.1")
    port = int(os.getenv("KERYKON_GATEWAY_PORT", "18789"))

    async with httpx.AsyncClient() as client:
        srv = await asyncio.start_server(lambda r, w: _handle_http(r, w, client), host, port)
        print(f"Kerykon Gateway listening on http://{host}:{port} (UI: http://{host}:{port}/ui)", flush=True)
        print(f"Agents: {', '.join(_list_agents())} | Heartbeat: {HOME / 'HEARTBEAT.md'}", flush=True)

        tasks = [
            asyncio.create_task(_scheduler(client)),
            asyncio.create_task(_heartbeat_loop(client)),
        ]
        if os.getenv("TELEGRAM_BOT_TOKEN", "").strip():
            try:
                from kerykon.bot import run_bot
                tasks.append(asyncio.create_task(run_bot()))
            except Exception:
                pass

        try:
            async with srv:
                await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            for t in tasks:
                t.cancel()
