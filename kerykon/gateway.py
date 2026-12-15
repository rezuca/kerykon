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
    SKILLS,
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

CONTROL_UI_HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1"><title>KERYKON — Control UI</title><style>
:root{--bg:#fafafc;--ink:#111318;--mut:#646a78;--bd:#e4e6ee;--ora:#ff521b;--lav:radial-gradient(circle at 92% 35%,rgba(208,200,255,.55),transparent 52%);--mono:ui-monospace,Menlo,monospace}
*{box-sizing:border-box}body{margin:0;background:var(--bg);background-image:var(--lav),linear-gradient(to right,var(--bd) 1px,transparent 1px),linear-gradient(to bottom,var(--bd) 1px,transparent 1px);background-size:100% 100%,140px 140px,140px 140px;color:var(--ink);font:13.5px/1.5 "Space Grotesk",system-ui,-apple-system,sans-serif;display:flex;flex-direction:column;height:100dvh;overflow:hidden}
header{background:rgba(250,250,252,.88);backdrop-filter:blur(8px);border-bottom:1px solid var(--bd);padding:10px 16px;display:flex;flex-direction:column;gap:8px;z-index:5}
.row{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap}.brand{display:flex;align-items:center;gap:8px;font-weight:800;letter-spacing:.8px;font-size:15px}
.badge{background:var(--ink);color:#fff;font-size:10px;padding:2px 7px;border-radius:99px;font-weight:600;letter-spacing:.3px}
.nav{display:flex;gap:6px;align-items:center;flex-wrap:wrap}.nb{background:transparent;border:0;color:var(--ink);font:500 12.5px/1 inherit;padding:6px 8px;cursor:pointer;display:inline-flex;align-items:center;gap:5px}
.nb:hover{color:var(--ora)}.tok{border:1px solid var(--bd);border-radius:6px;padding:6px 10px;background:#fff;font-weight:600;letter-spacing:.5px}
.pills{display:flex;gap:6px;overflow-x:auto}.pill{border:1px solid var(--bd);background:#fff;color:var(--mut);padding:4px 10px;border-radius:4px;font-size:12px;cursor:pointer;white-space:nowrap}
.pill.on{border-color:var(--ink);background:var(--ink);color:#fff;font-weight:600}
main{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:12px;max-width:900px;width:100%;margin:0 auto;position:relative}
#mesh{position:fixed;left:-60px;top:40px;width:380px;height:380px;pointer-events:none;opacity:.85;transition:opacity .3s;z-index:0}
body.chatting #mesh{opacity:.14}.hero{margin:auto 0;padding:16px 0;z-index:1;display:flex;flex-direction:column;gap:18px}
.hero h1{margin:0;font-size:clamp(22px,4.5vw,32px);font-weight:500;letter-spacing:.04em;line-height:1.15;text-transform:uppercase}
.hlinks{display:flex;gap:20px;flex-wrap:wrap}.hl{border-left:2px solid var(--ink);padding:4px 12px;cursor:pointer;font-weight:500;display:flex;align-items:center;gap:16px}.hl:hover{border-color:var(--ora);color:var(--ora)}
.wm{position:fixed;bottom:-18px;left:10px;font-size:clamp(54px,13vw,128px);font-weight:900;letter-spacing:-.04em;color:rgba(17,19,24,.07);pointer-events:none;z-index:0;user-select:none}
.msg{padding:11px 14px;border-radius:6px;max-width:88%;word-break:break-word;z-index:1;position:relative}
.u{align-self:flex-end;background:var(--ink);color:#fff;white-space:pre-wrap}.b{align-self:flex-start;background:rgba(255,255,255,.92);border:1px solid var(--bd);box-shadow:0 2px 10px rgba(17,19,24,.03)}
.meta{font-size:11px;color:var(--mut);margin-top:5px}.u .meta{color:rgba(255,255,255,.65)}
pre{margin:8px 0;background:#111318;color:#f3f5f8;border-radius:6px;padding:10px;overflow-x:auto;position:relative;font:12px/1.45 var(--mono)}
.cp{position:absolute;top:6px;right:6px;background:#262a34;color:#d0d5df;border:0;border-radius:4px;padding:2px 7px;font-size:11px;cursor:pointer}
.drafts{background:#fff;border:1px solid var(--ora);border-radius:6px;padding:10px 12px;display:none;z-index:1}.dr{display:flex;justify-content:space-between;align-items:center;padding:5px 0;border-top:1px solid var(--bd);gap:8px}
footer{background:rgba(250,250,252,.92);border-top:1px solid var(--bd);padding:10px 16px;z-index:5}
.fin{display:flex;gap:8px;max-width:900px;margin:0 auto}textarea{flex:1;resize:none;background:#fff;color:var(--ink);border:1px solid var(--bd);border-radius:6px;padding:9px 12px;font:inherit;outline:none}
textarea:focus{border-color:var(--ink)}.send{background:var(--ora);color:#fff;border:0;border-radius:6px;padding:0 18px;font-weight:700;cursor:pointer;letter-spacing:.4px}
.modal{position:fixed;inset:0;background:rgba(17,19,24,.45);backdrop-filter:blur(3px);display:none;align-items:center;justify-content:center;padding:16px;z-index:20}.modal.open{display:flex}
.sheet{background:#fff;border:1px solid var(--bd);border-radius:8px;padding:16px;width:100%;max-width:480px;display:flex;flex-direction:column;gap:10px;box-shadow:0 20px 50px rgba(17,19,24,.15)}
.sheet input{padding:8px 10px;border:1px solid var(--bd);border-radius:6px;font:inherit}
</style></head><body>
<canvas id="mesh" width="380" height="380"></canvas>
<div class="wm">KERYKON™</div>
<header>
  <div class="row">
    <div class="brand"><svg width="18" height="18" viewBox="0 0 24 24" fill="currentColor"><path d="M12 1l3 8 8 3-8 3-3 8-3-8-8-3 8-3z"/></svg>KERYKON <span class="badge" id="st">...</span></div>
    <div class="nav">
      <button class="nb" onclick="openSk()">Skills <span class="badge" id="skc2">0</span></button>
      <button class="nb" onclick="openHb()">Heartbeat</button>
      <button class="nb" onclick="openCfg()">Config</button>
      <button class="nb" onclick="clr()">Clear</button>
      <button class="nb tok" onclick="setTok()">TOKEN ✦</button>
    </div>
  </div>
  <div class="pills" id="pills"></div>
</header>
<main id="chat">
  <div class="drafts" id="dbox"><b>Pending Drafts</b><div id="dl"></div></div>
  <div class="hero" id="hero">
    <h1>OPEN POCKET<br>AGENT RUNTIME</h1>
    <div class="hlinks">
      <div class="hl" onclick="inp.focus()">Start Prompt <span>›</span></div>
      <div class="hl" onclick="openSk()">Manage Skills <span>›</span></div>
    </div>
  </div>
</main>
<footer><div class="fin"><textarea id="inp" rows="1" placeholder="Ask Kerykon or route to @coder..."></textarea><button class="send" id="sb" onclick="send()">SEND</button></div></footer>
<div class="modal" id="sk"><div class="sheet"><div class="row"><b>Custom Skills</b><button class="nb" onclick="sk.classList.remove('open')">Close</button></div><div id="skl" style="max-height:85px;overflow:auto;font-size:12px;color:var(--mut)"></div><input id="skn" placeholder="skill_name"><input id="sku" placeholder="Optional: raw SKILL.md URL"><textarea id="skc" rows="4" placeholder="Paste Markdown instructions..."></textarea><button class="send" style="padding:9px" onclick="saveSk()">Save / Import Skill</button></div></div>
<div class="modal" id="cfg"><div class="sheet"><div class="row"><b>~/.kerykon/.env</b><button class="nb" onclick="cfg.classList.remove('open')">Close</button></div><textarea id="cfgt" rows="9" style="font:12px/1.45 var(--mono)"></textarea><button class="send" style="padding:9px" onclick="saveCfg()">Save Config</button></div></div>
<div class="modal" id="hb"><div class="sheet"><div class="row"><b>HEARTBEAT.md</b><button class="nb" onclick="hb.classList.remove('open')">Close</button></div><textarea id="hbt" rows="8"></textarea><button class="send" style="padding:9px" onclick="saveHb()">Save</button></div></div>
<script>
let ag='',hist=JSON.parse(localStorage.getItem('k_chat')||'[]');
const hdr=()=>localStorage.k_tok?{'Authorization':'Bearer '+localStorage.k_tok,'Content-Type':'application/json'}:{'Content-Type':'application/json'};
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const md=t=>t.split(/```(\w*)\n?([\s\S]*?)```/g).map((p,i)=>i%3===0?esc(p).replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/\n/g,'<br>'):i%3===2?`<pre><button class="cp" onclick="navigator.clipboard.writeText(this.nextSibling.textContent);this.textContent='Copied'">Copy</button><code>${esc(p)}</code></pre>`:'').join('');
function add(m,sv=false){hero.style.display='none';document.body.classList.add('chatting');const d=document.createElement('div');d.className='msg '+(m.r==='u'?'u':'b');d.innerHTML=(m.r==='b'?md(m.t):esc(m.t))+(m.m?`<div class="meta">${esc(m.m)}</div>`:'');chat.appendChild(d);chat.scrollTop=chat.scrollHeight;if(sv){hist.push(m);localStorage.k_chat=JSON.stringify(hist.slice(-40));}}
function clr(){hist=[];localStorage.removeItem('k_chat');chat.innerHTML='';chat.appendChild(dbox);chat.appendChild(hero);hero.style.display='flex';document.body.classList.remove('chatting');}
function setTok(){const t=prompt('Bearer Token:',localStorage.k_tok||'');if(t!==null){localStorage.k_tok=t.trim();ref();}}
async function ref(){try{const h=await(await fetch('/health')).json();st.textContent=`${String(h.vault.total).padStart(3,'0')} · ${h.vault.kb}KB`;pills.innerHTML=['',...(h.agents||[])].map(a=>`<button class="pill ${a===ag?'on':''}" onclick="ag='${a}';ref()">${a?'@'+a:'default'}</button>`).join('');const sr=await fetch('/skills',{headers:hdr()});if(sr.ok)skc2.textContent=String((await sr.json()).skills.length).padStart(3,'0');const dr=await fetch('/drafts',{headers:hdr()});if(dr.ok){const j=await dr.json();dbox.style.display=(j.drafts||[]).length?'block':'none';dl.innerHTML=(j.drafts||[]).map(x=>`<div class="dr"><span>#${x.id}: ${esc(x.summary||x.tool||'draft')}</span><span><button class="pill on" onclick="act(${x.id},'approve')">Approve</button> <button class="pill" onclick="act(${x.id},'reject')">Reject</button></span></div>`).join('');}}catch{st.textContent='OFFLINE';}}
async function act(id,action){await fetch('/approve',{method:'POST',headers:hdr(),body:JSON.stringify({id,action})});ref();}
async function openSk(){sk.classList.add('open');const r=await fetch('/skills',{headers:hdr()});skl.textContent=r.ok?(await r.json()).skills.join(', '):'Unauthorized';}
async function saveSk(){const r=await fetch('/skills',{method:'POST',headers:hdr(),body:JSON.stringify({name:skn.value,url:sku.value,content:skc.value})});if(r.ok){skn.value=sku.value=skc.value='';openSk();ref();}}
async function openCfg(){cfg.classList.add('open');const r=await fetch('/config',{headers:hdr()});cfgt.value=r.ok?(await r.json()).content:'Unauthorized';}
async function saveCfg(){const r=await fetch('/config',{method:'POST',headers:hdr(),body:JSON.stringify({content:cfgt.value})});if(r.ok)cfg.classList.remove('open');}
async function openHb(){hb.classList.add('open');const r=await fetch('/heartbeat',{headers:hdr()});hbt.value=r.ok?(await r.json()).content:'Unauthorized';}
async function saveHb(){await fetch('/heartbeat',{method:'POST',headers:hdr(),body:JSON.stringify({content:hbt.value})});hb.classList.remove('open');}
async function send(){const p=inp.value.trim();if(!p||sb.disabled)return;inp.value='';sb.disabled=true;add({r:'u',t:ag?`@${ag} ${p}`:p},true);try{const r=await fetch('/ask',{method:'POST',headers:hdr(),body:JSON.stringify({prompt:p,agent:ag,session:'web-ui'})}),j=await r.json();add({r:'b',t:j.reply||j.error||'(empty)',m:j.agent?'@'+j.agent:`${j.sec||'?'}s · ${j.tokens_in||0}→${j.tokens_out||0}`},true);}catch{add({r:'b',t:'Connection error'},true);}sb.disabled=false;ref();}
inp.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send();}});
const ctx=mesh.getContext('2d');let t=0;
(function draw(){ctx.clearRect(0,0,380,380);ctx.strokeStyle='rgba(255,82,27,.45)';ctx.lineWidth=.8;t+=.012;for(let i=0;i<16;i++){const a=i/16*Math.PI;ctx.beginPath();for(let j=0;j<=32;j++){const b=j/32*Math.PI*2,r=135+14*Math.sin(a*3+t)+10*Math.cos(b*4-t),x=190+r*Math.sin(a)*Math.cos(b+t*.3),y=190+r*Math.cos(a)*.9;j?ctx.lineTo(x,y):ctx.moveTo(x,y);}ctx.stroke();}requestAnimationFrame(draw);})();
hist.forEach(m=>add(m));ref();setInterval(ref,15000);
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
    tg_tok = (os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    tg_chat = (os.getenv("ADMIN_CHAT_ID") or os.getenv("TELEGRAM_CHAT_ID") or "").strip()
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
        key = ((os.getenv("CLOUD_API_KEY") or os.getenv("GROQ_API_KEY")) or os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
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

        if method == "GET" and path == "/webhook/whatsapp":
            _http_reply(writer, 200, "ok", "text/plain")
            return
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
        elif method == "GET" and path == "/skills":
            SKILLS.mkdir(parents=True, exist_ok=True)
            _http_reply(writer, 200, json.dumps({"skills": sorted(p.stem for p in SKILLS.glob("*.md"))}))
        elif method == "POST" and path == "/skills":
            d = json.loads(body or "{}")
            nm = "".join(c for c in str(d.get("name", "")) if c.isalnum() or c in "-_").strip()
            if not nm: _http_reply(writer, 400, json.dumps({"error": "Invalid skill name"}))
            elif d.get("action") == "delete":
                (SKILLS / f"{nm}.md").unlink(missing_ok=True); _http_reply(writer, 200, json.dumps({"ok": True}))
            else:
                txt = str(d.get("content", ""))
                if d.get("url"):
                    r = await client.get(str(d["url"]), follow_redirects=True, timeout=20); r.raise_for_status(); txt = r.text
                (SKILLS / f"{nm}.md").write_text(txt, encoding="utf-8")
                _http_reply(writer, 200, json.dumps({"ok": True, "name": nm}))
        elif method == "GET" and path == "/config":
            ef = HOME / ".env"
            _http_reply(writer, 200, json.dumps({"content": ef.read_text(encoding="utf-8") if ef.exists() else ""}))
        elif method == "POST" and path == "/config":
            txt = str(json.loads(body or "{}").get("content", ""))
            (HOME / ".env").write_text(txt, encoding="utf-8")
            for ln in txt.splitlines():
                if "=" in ln and not ln.strip().startswith("#"):
                    k, _, v = ln.partition("=")
                    os.environ[k.strip()] = v.strip().strip('"').strip("'")
            _http_reply(writer, 200, json.dumps({"ok": True}))
        elif method == "GET" and path == "/heartbeat":
            hb = HOME / "HEARTBEAT.md"
            _http_reply(writer, 200, json.dumps({"content": hb.read_text(encoding="utf-8") if hb.exists() else ""}))
        elif method == "POST" and path == "/heartbeat":
            (HOME / "HEARTBEAT.md").write_text(str(json.loads(body or "{}").get("content", "")), encoding="utf-8")
            _http_reply(writer, 200, json.dumps({"ok": True}))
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
        if os.getenv("SLACK_APP_TOKEN", "").strip() and os.getenv("SLACK_BOT_TOKEN", "").strip():
            from kerykon.slack_bot import run_slack_bot
            tasks.append(asyncio.create_task(run_slack_bot()))
        if os.getenv("DISCORD_BOT_TOKEN", "").strip():
            from kerykon.discord_bot import run_discord_bot
            tasks.append(asyncio.create_task(run_discord_bot()))
        if (os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip():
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
