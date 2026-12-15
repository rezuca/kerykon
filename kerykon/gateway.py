from urllib.parse import parse_qs, urlparse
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
    CLOUD_MODEL,
    FALLBACK_MODEL,
    CLOUD_URL,
    ask,
    _scheduler,
    vault_stats,
    recall,
)
from kerykon.subagent import run_agents_parallel, run_subagent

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

CONTROL_UI_HTML = r"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1"><title>Kerykon</title><link rel="manifest" href="/manifest.json"><link rel="icon" href="/icon.svg">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500&display=swap">
<style>
:root{--bg:#f2f2f5;--glass:rgba(255,255,255,.74);--bd:rgba(10,10,10,.09);--ink:#0a0a0a;--m:#68686e;--sans:"Inter",-apple-system,sans-serif;--mono:"JetBrains Mono",ui-monospace,monospace;--ease:cubic-bezier(.22,1,.36,1)}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}button:focus,input:focus,textarea:focus{outline:none}
body{margin:0;background:var(--bg);background-image:radial-gradient(circle at 20% 15%,rgba(255,255,255,.92),transparent 55%),radial-gradient(circle at 85% 80%,rgba(215,215,222,.55),transparent 50%);color:var(--ink);font:14.5px/1.6 var(--sans);display:flex;flex-direction:column;height:100dvh;overflow:hidden;-webkit-font-smoothing:antialiased;font-variant-numeric:tabular-nums}
.top{height:52px;padding:0 16px;background:var(--glass);backdrop-filter:blur(22px) saturate(150%);-webkit-backdrop-filter:blur(22px) saturate(150%);border-bottom:1px solid var(--bd);display:flex;align-items:center;z-index:10;flex-shrink:0}
.top-in{max-width:760px;width:100%;margin:0 auto;display:flex;justify-content:space-between;align-items:center;gap:12px}
.brand{display:flex;align-items:center;gap:9px;font:600 15px/1 var(--sans);letter-spacing:-.02em;white-space:nowrap}
.logo{transition:transform .25s var(--ease)}.brand:hover .logo{transform:scale(1.08)}
.logo-lg{animation:float 3.4s ease-in-out infinite}
@keyframes float{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}
@keyframes up{from{opacity:0;transform:translateY(8px) scale(.985)}to{opacity:1;transform:none}}
@keyframes dot{0%,80%,100%{opacity:.22;transform:scale(.85)}40%{opacity:1;transform:scale(1)}}
.nav{display:flex;gap:16px;align-items:center;flex-shrink:0}.nb{background:none;border:0;color:var(--m);font:500 13px/1 var(--sans);padding:6px 0;cursor:pointer;transition:color .15s,transform .12s;white-space:nowrap}.nb:hover{color:var(--ink)}.nb:active{transform:scale(.95)}
main{flex:1;overflow-y:auto;padding:20px 16px 124px;display:flex;flex-direction:column;gap:12px;max-width:760px;width:100%;margin:0 auto}
.hero{margin:auto;text-align:center;display:flex;flex-direction:column;align-items:center;gap:12px;padding:30px 26px;background:var(--glass);backdrop-filter:blur(22px) saturate(150%);-webkit-backdrop-filter:blur(22px) saturate(150%);border:1px solid var(--bd);border-radius:20px;box-shadow:0 8px 32px rgba(0,0,0,.05);animation:up .36s var(--ease)}
.hero h1{margin:0;font:600 22px/1.2 var(--sans);letter-spacing:-.03em}
.sub{margin:0;color:var(--m);font:400 12.5px/1.4 var(--mono)}
.chips{display:flex;gap:8px;flex-wrap:wrap;justify-content:center;margin-top:4px}
.chip{background:rgba(255,255,255,.85);border:1px solid var(--bd);color:var(--ink);padding:6px 13px;border-radius:99px;font:500 12.5px/1.2 var(--sans);cursor:pointer;transition:all .16s var(--ease)}.chip:hover{background:#fff;border-color:var(--ink);transform:translateY(-1px)}.chip:active{transform:scale(.96)}
.msg{padding:11px 15px;border-radius:14px;max-width:85%;word-break:break-word;animation:up .22s var(--ease)}
.u{align-self:flex-end;background:var(--ink);color:#fff;white-space:pre-wrap}.b{align-self:flex-start;background:var(--glass);backdrop-filter:blur(18px) saturate(140%);-webkit-backdrop-filter:blur(18px) saturate(140%);border:1px solid var(--bd);box-shadow:0 2px 12px rgba(0,0,0,.03)}
.meta{font:11px/1.3 var(--mono);color:var(--m);margin-top:6px}.u .meta{color:rgba(255,255,255,.65)}
.typing{display:inline-flex;gap:5px;padding:4px 2px;align-items:center}.typing span{width:6px;height:6px;border-radius:50%;background:var(--ink);animation:dot 1.2s infinite}.typing span:nth-child(2){animation-delay:.18s}.typing span:nth-child(3){animation-delay:.36s}
pre{margin:8px 0;background:#0a0a0a;color:#f5f5f5;border-radius:10px;padding:12px;overflow-x:auto;position:relative;font:12.5px/1.5 var(--mono)}
code{font:13px var(--mono);background:rgba(10,10,10,.06);padding:1px 5px;border-radius:4px}pre code{background:none;padding:0}
.cp{position:absolute;top:7px;right:7px;background:#222;color:#ccc;border:0;border-radius:5px;padding:3px 8px;font:11px var(--sans);cursor:pointer}
.drafts{background:var(--glass);backdrop-filter:blur(18px);border:1px solid var(--ink);border-radius:12px;padding:10px 14px;display:none;animation:up .2s var(--ease)}.dr{display:flex;justify-content:space-between;align-items:center;padding:6px 0;border-top:1px solid var(--bd);gap:8px;font-size:13px}
footer{position:fixed;left:0;right:0;bottom:0;padding:8px 16px 16px;background:transparent;border:0;pointer-events:none;z-index:10}
.agbar,.comp{pointer-events:auto}
.agbar{max-width:760px;margin:0 auto 8px;display:flex;gap:6px;align-items:center;overflow-x:auto;scrollbar-width:none}.agbar::-webkit-scrollbar{display:none}
.ag{background:var(--glass);backdrop-filter:blur(16px);-webkit-backdrop-filter:blur(16px);border:1px solid var(--bd);color:var(--m);padding:4px 11px;border-radius:99px;font:500 12px/1.3 var(--sans);cursor:pointer;white-space:nowrap;transition:all .15s var(--ease)}.ag:hover{border-color:rgba(10,10,10,.3);color:var(--ink)}.ag.on{background:var(--ink);border-color:var(--ink);color:#fff}
.comp{max-width:760px;margin:0 auto;min-height:48px;background:var(--glass);backdrop-filter:blur(24px) saturate(150%);-webkit-backdrop-filter:blur(24px) saturate(150%);border:1px solid var(--bd);border-radius:24px;padding:6px 6px 6px 16px;display:flex;align-items:center;gap:10px;box-shadow:0 8px 32px rgba(0,0,0,.07);transition:border-color .18s,box-shadow .18s}.comp:focus-within{border-color:rgba(10,10,10,.35);box-shadow:0 10px 36px rgba(0,0,0,.1)}
textarea{flex:1;resize:none;background:none;border:0;color:var(--ink);font:400 15px/22px var(--sans);height:22px;margin:0;padding:0;max-height:132px;display:block}
textarea::placeholder{color:var(--m)}
.mic{width:32px;height:32px;border-radius:50%;border:0;background:transparent;color:var(--m);cursor:pointer;display:grid;place-items:center;flex-shrink:0;transition:color .15s,transform .12s}.mic:hover{color:var(--ink)}.mic.on{color:var(--ink);transform:scale(1.12)}
.send{width:36px;height:36px;border-radius:50%;border:0;background:var(--ink);color:#fff;font:600 15px/1 var(--sans);cursor:pointer;flex-shrink:0;display:grid;place-items:center;align-self:flex-end;transition:transform .12s,opacity .15s}.send:hover{opacity:.85}.send:active{transform:scale(.92)}
.modal{position:fixed;inset:0;background:rgba(10,10,10,.22);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);display:none;align-items:center;justify-content:center;padding:16px;z-index:20}.modal.open{display:flex}
.sheet{background:rgba(255,255,255,.88);backdrop-filter:blur(24px) saturate(150%);-webkit-backdrop-filter:blur(24px) saturate(150%);border:1px solid var(--bd);border-radius:18px;padding:18px;width:100%;max-width:460px;display:flex;flex-direction:column;gap:10px;box-shadow:0 16px 48px rgba(0,0,0,.12);animation:up .22s var(--ease)}
.shead{display:flex;justify-content:space-between;align-items:center}
.sheet input,.sheet textarea{background:rgba(255,255,255,.78);color:var(--ink);border:1px solid var(--bd);border-radius:9px;padding:9px 11px;font:13.5px/1.45 var(--sans);width:100%;height:auto}
.pbtn{background:var(--ink);color:#fff;border:0;border-radius:9px;padding:10px;font:500 13.5px var(--sans);cursor:pointer;text-align:center;transition:opacity .15s,transform .12s}.pbtn:active{transform:scale(.98)}
.hlist{max-height:280px;overflow-y:auto;display:flex;flex-direction:column;gap:6px}.hitem{padding:8px 10px;border:1px solid var(--bd);border-radius:9px;background:rgba(255,255,255,.7);font-size:12.5px;cursor:pointer;text-align:left}.hitem:hover{border-color:var(--ink)}
</style></head><body>
<div class="top"><div class="top-in">
  <div class="brand"><svg class="logo" width="20" height="17" viewBox="0 0 7 6" fill="none"><path fill="currentColor" fill-rule="evenodd" d="M1 0h1v1h3V0h1v3h1v1H6v2H5V5H2v1H1V4H0V3h1V0ZM2 2v1h1V2H2Zm2 0v1h1V2H4Z"/></svg><span>Kerykon</span></div>
  <div class="nav">
    <button class="nb" onclick="openHist()">History</button>
    <button class="nb" onclick="clr()">New</button>
    <button class="nb" onclick="menu.classList.add('open')">Menu</button>
  </div>
</div></div>
<main id="chat">
  <div class="drafts" id="dbox"><b>Pending Drafts</b><div id="dl"></div></div>
  <div class="hero" id="hero">
    <svg class="logo-lg" width="42" height="36" viewBox="0 0 7 6" fill="none"><path fill="currentColor" fill-rule="evenodd" d="M1 0h1v1h3V0h1v3h1v1H6v2H5V5H2v1H1V4H0V3h1V0ZM2 2v1h1V2H2Zm2 0v1h1V2H4Z"/></svg>
    <h1>Kerykon</h1>
    <p class="sub" id="st">Connecting to vault...</p>
    <div class="chips">
      <button class="chip" onclick="openHist()">Previous chats</button>
      <button class="chip" onclick="ag='coder';ref();inp.focus()">Ask @coder</button>
      <button class="chip" onclick="openSk()">Edit skills</button>
    </div>
  </div>
</main>
<footer>
  <div class="agbar" id="agbar"></div>
  <div class="comp"><textarea id="inp" rows="1" placeholder="Message Kerykon..."></textarea><button class="mic" id="micBtn" onclick="toggleMic()" title="Voice"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 19v3"/></svg></button><button class="send" id="sb" onclick="send()">↑</button></div>
</footer>
<div class="modal" id="menu"><div class="sheet"><div class="shead"><b>Settings & Tools</b><button class="nb" onclick="menu.classList.remove('open')">Close</button></div><button class="chip" onclick="menu.classList.remove('open');openSk()">Custom Skills</button><button class="chip" onclick="menu.classList.remove('open');openHb()">HEARTBEAT.md</button><button class="chip" onclick="menu.classList.remove('open');openCfg()">Edit .env Config</button><button class="chip" onclick="menu.classList.remove('open');setTok()">Set Bearer Token</button></div></div>
<div class="modal" id="hm"><div class="sheet"><div class="shead"><b>Chat History</b><button class="nb" onclick="hm.classList.remove('open')">Close</button></div><input id="hq" placeholder="Filter history..." oninput="renderHist()"><div class="hlist" id="hl"></div><button class="pbtn" onclick="restoreAll()">Restore All into Chat</button></div></div>
<div class="modal" id="sk"><div class="sheet"><div class="shead"><b>Custom Skills</b><button class="nb" onclick="sk.classList.remove('open')">Close</button></div><div id="skl" style="max-height:80px;overflow:auto;font:12px var(--mono);color:var(--m)"></div><input id="skn" placeholder="skill_name"><input id="sku" placeholder="Optional: raw SKILL.md URL"><textarea id="skc" rows="4" placeholder="Paste Markdown instructions..."></textarea><button class="pbtn" onclick="saveSk()">Save / Import Skill</button></div></div>
<div class="modal" id="cfg"><div class="sheet"><div class="shead"><b>~/.kerykon/.env</b><button class="nb" onclick="cfg.classList.remove('open')">Close</button></div><textarea id="cfgt" rows="8" style="font:12px/1.45 var(--mono)"></textarea><button class="pbtn" onclick="saveCfg()">Save Config</button></div></div>
<div class="modal" id="hb"><div class="sheet"><div class="shead"><b>HEARTBEAT.md</b><button class="nb" onclick="hb.classList.remove('open')">Close</button></div><textarea id="hbt" rows="8"></textarea><button class="pbtn" onclick="saveHb()">Save</button></div></div>
<script>
let ag='',dbHist=[],hist=JSON.parse(localStorage.getItem('k_chat')||'[]');
const hdr=()=>localStorage.k_tok?{'Authorization':'Bearer '+localStorage.k_tok,'Content-Type':'application/json'}:{'Content-Type':'application/json'};
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const md=t=>t.split(/```(\w*)\n?([\s\S]*?)```/g).map((p,i)=>i%3===0?esc(p).replace(/^#{1,3} (.+)$/gm,'<b>$1</b>').replace(/`([^`]+)`/g,'<code>$1</code>').replace(/\*\*([^*]+)\*\*/g,'<b>$1</b>').replace(/\n/g,'<br>'):i%3===2?`<pre><button class="cp" onclick="navigator.clipboard.writeText(this.nextSibling.textContent);this.textContent='Copied'">Copy</button><code>${esc(p)}</code></pre>`:'').join('');
function add(m,sv=false){hero.style.display='none';const d=document.createElement('div');d.className='msg '+(m.r==='u'?'u':'b');d.innerHTML=(m.r==='b'?md(m.t):esc(m.t))+(m.m?`<div class="meta">${esc(m.m)}</div>`:'');chat.appendChild(d);chat.scrollTop=chat.scrollHeight;if(sv){hist.push(m);localStorage.k_chat=JSON.stringify(hist.slice(-40));}}
let sid='web-'+Date.now();function clr(){hist=[];sid='web-'+Date.now();sb.disabled=false;localStorage.removeItem('k_chat');chat.querySelectorAll('.msg').forEach(e=>e.remove());hero.style.display='flex';inp.focus();}
function setTok(){const t=prompt('Bearer Token:',localStorage.k_tok||'');if(t!==null){localStorage.k_tok=t.trim();ref();}}
async function openHist(){hm.classList.add('open');const r=await fetch('/history',{headers:hdr()});dbHist=r.ok?(await r.json()).messages||[]:[];renderHist();}
function renderHist(){const q=(hq.value||'').toLowerCase(),items=dbHist.filter(m=>m.t.toLowerCase().includes(q)).slice().reverse();hl.innerHTML=items.length?items.map(m=>`<div class="hitem" onclick="hm.classList.remove('open');add({r:'${m.r}',t:${JSON.stringify(m.t)}},true)"><b>${m.r==='u'?'You':'Kerykon'}:</b> ${esc(m.t.slice(0,110))}</div>`).join(''):'<div class="sub">No history found</div>';}
function restoreAll(){if(!dbHist.length)return;clr();dbHist.forEach(m=>add(m,true));hm.classList.remove('open');}
async function ref(){try{const h=await(await fetch('/health')).json();st.textContent=`${h.vault.total} entries · ${h.vault.kb} KB`;agbar.innerHTML=['',...(h.agents||[])].map(a=>`<button class="ag ${a===ag?'on':''}" onclick="ag='${a}';inp.placeholder='${a?'Message @'+a+'...':'Message Kerykon...'}';ref()">${a?'@'+a:'default'}</button>`).join('');const dr=await fetch('/drafts',{headers:hdr()});if(dr.ok){const j=await dr.json();dbox.style.display=(j.drafts||[]).length?'block':'none';dl.innerHTML=(j.drafts||[]).map(x=>`<div class="dr"><span>#${x.id}: ${esc(x.summary||x.tool||'draft')}</span><span><button class="ag on" onclick="act(${x.id},'approve')">Approve</button> <button class="ag" onclick="act(${x.id},'reject')">Reject</button></span></div>`).join('');}}catch{st.textContent='Gateway offline';}}
async function act(id,action){await fetch('/approve',{method:'POST',headers:hdr(),body:JSON.stringify({id,action})});ref();}
async function openSk(){sk.classList.add('open');const r=await fetch('/skills',{headers:hdr()});skl.textContent=r.ok?(await r.json()).skills.join(', '):'Unauthorized';}
async function saveSk(){const r=await fetch('/skills',{method:'POST',headers:hdr(),body:JSON.stringify({name:skn.value,url:sku.value,content:skc.value})});if(r.ok){skn.value=sku.value=skc.value='';openSk();}}
async function openCfg(){cfg.classList.add('open');const r=await fetch('/config',{headers:hdr()});cfgt.value=r.ok?(await r.json()).content:'Unauthorized';}
async function saveCfg(){const r=await fetch('/config',{method:'POST',headers:hdr(),body:JSON.stringify({content:cfgt.value})});if(r.ok)cfg.classList.remove('open');}
async function openHb(){hb.classList.add('open');const r=await fetch('/heartbeat',{headers:hdr()});hbt.value=r.ok?(await r.json()).content:'Unauthorized';}
async function saveHb(){await fetch('/heartbeat',{method:'POST',headers:hdr(),body:JSON.stringify({content:hbt.value})});hb.classList.remove('open');}
const SR=window.SpeechRecognition||window.webkitSpeechRecognition;let rec=null;
if(!SR)micBtn.style.display='none';
function toggleMic(){if(!SR)return;if(rec){rec.stop();return;}rec=new SR();rec.lang='en-US';micBtn.classList.add('on');rec.onresult=e=>{inp.value=e.results[0][0].transcript;inp.dispatchEvent(new Event('input'));};rec.onend=()=>{micBtn.classList.remove('on');rec=null;if(inp.value.trim())send();};rec.start();}
async function send(){const p=inp.value.trim();if(!p||sb.disabled)return;inp.value='';inp.style.height='22px';sb.disabled=true;add({r:'u',t:ag?`@${ag} ${p}`:p},true);const ty=document.createElement('div');ty.className='msg b';ty.innerHTML='<div class="typing"><span></span><span></span><span></span></div>';chat.appendChild(ty);chat.scrollTop=chat.scrollHeight;try{const r=await fetch('/stream',{method:'POST',headers:hdr(),body:JSON.stringify({prompt:p,agent:ag,session:sid})});if(!r.ok)throw new Error(r.status);const rd=r.body.getReader(),dec=new TextDecoder();let buf='',full='',meta='',el=null;while(true){const{value,done}=await rd.read();if(done)break;buf+=dec.decode(value,{stream:true});const lines=buf.split('\n');buf=lines.pop();for(const ln of lines){if(ln.startsWith('data: ')){try{const j=JSON.parse(ln.slice(6));if(j.delta){if(!el){ty.remove();el=document.createElement('div');el.className='msg b';chat.appendChild(el);}full+=j.delta;el.innerHTML=md(full);chat.scrollTop=chat.scrollHeight;}if(j.meta)meta=j.meta;}catch{}}}}if(el){if(meta)el.innerHTML+=`<div class="meta">${esc(meta)}</div>`;hist.push({r:'b',t:full,m:meta});localStorage.k_chat=JSON.stringify(hist.slice(-40));}else{ty.remove();add({r:'b',t:'(empty)'},true);}}catch{ty.remove();add({r:'b',t:'Connection error'},true);}sb.disabled=false;ref();}
inp.addEventListener('input',()=>{inp.style.height='22px';inp.style.height=Math.min(inp.scrollHeight,132)+'px';});
inp.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();send();}});
document.addEventListener('keydown',e=>{if(e.key==='/'&&document.activeElement.tagName!=='TEXTAREA'&&document.activeElement.tagName!=='INPUT'){e.preventDefault();inp.focus();}});
if(hist.length)hist.forEach(m=>add(m));
ref();setInterval(ref,15000);if('serviceWorker'in navigator)navigator.serviceWorker.register('/sw.js');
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
        avail = set(_list_agents())
        if head == "all" and rest.strip():
            reply = await run_agents_parallel(sorted(avail), rest.strip(), client, DB, HOME)
            return {"reply": reply, "agent": "all", "session": session}
        if "+" in head and rest.strip():
            picks = [x.lstrip("@") for x in head.split("+") if x.lstrip("@") in avail]
            if picks:
                reply = await run_agents_parallel(picks, rest.strip(), client, DB, HOME)
                return {"reply": reply, "agent": "+".join(picks), "session": session}
        if head in avail and rest.strip():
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
        method, raw_path = parts[0].upper(), parts[1]
        path = raw_path.split("?")[0]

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
            ch = parse_qs(urlparse(raw_path).query).get("hub.challenge", ["ok"])[0]
            _http_reply(writer, 200, ch, "text/plain")
            return
        if method == "GET" and path == "/icon.svg":
            _http_reply(writer, 200, '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12"><rect width="12" height="12" fill="#141416"/><path transform="translate(2.5,3)" fill="#fff" fill-rule="evenodd" d="M1 0h1v1h3V0h1v3h1v1H6v2H5V5H2v1H1V4H0V3h1V0ZM2 2v1h1V2H2Zm2 0v1h1V2H4Z"/></svg>', "image/svg+xml")
            return
        if method == "GET" and path == "/manifest.json":
            _http_reply(writer, 200, json.dumps({"name":"Kerykon","short_name":"Kerykon","start_url":"/ui","display":"standalone","background_color":"#f8f8f9","theme_color":"#0a0a0a","icons":[{"src":"/icon.svg","sizes":"any","type":"image/svg+xml"}]}))
            return
        if method == "GET" and path == "/sw.js":
            _http_reply(writer, 200, "self.addEventListener('fetch',e=>{});", "application/javascript")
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
        elif method == "GET" and path == "/history":
            try:
                rows = DB.execute("SELECT role, content FROM history ORDER BY id DESC LIMIT 30").fetchall()
                _http_reply(writer, 200, json.dumps({"messages": [{"r": "u" if r == "user" else "b", "t": c} for r, c in reversed(rows) if c]}))
            except Exception:
                _http_reply(writer, 200, json.dumps({"messages": []}))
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
        elif method == "POST" and path == "/stream":
            data = json.loads(body or "{}")
            prompt = (data.get("prompt") or "").strip()
            ag = str(data.get("agent", "")).strip()
            if not prompt:
                _http_reply(writer, 400, json.dumps({"error": "Missing prompt"}))
                return
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream; charset=utf-8\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n")
            await writer.drain()
            hints = ("file", "shell", "run ", "vault", "remember", "recall", "http", "browse", "skill", "rollback", "draft", "disk", "git ")
            if ag or prompt.startswith("@") or any(k in prompt.lower() for k in hints):
                res = await _run_prompt(prompt, ag, str(data.get("session", "web-ui")), client)
                meta = "@" + res["agent"] if res.get("agent") else f"{res.get('sec', '?')}s · {res.get('tokens_in', 0)}→{res.get('tokens_out', 0)}"
                writer.write(f"data: {json.dumps({'delta': res.get('reply', ''), 'meta': meta})}\n\n".encode())
            else:
                key = (os.getenv("CLOUD_API_KEY") or os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY") or "").strip()
                t0 = time.time()
                ctx = recall(DB, prompt, limit=6)
                hrows = list(reversed(DB.execute("SELECT role, content FROM history ORDER BY id DESC LIMIT 6").fetchall()))
                msgs = [{"role": "system", "content": f"You are Kerykon, a helpful personal AI agent. Use these remembered vault facts if relevant:\n{ctx}"}]
                msgs += [{"role": ("assistant" if r == "assistant" else "user"), "content": c} for r, c in hrows if c]
                msgs.append({"role": "user", "content": prompt})
                full_out = []
                async with client.stream("POST", CLOUD_URL, headers={"Authorization": f"Bearer {key}"}, json={"model": CLOUD_MODEL, "messages": msgs, "stream": True}, timeout=45) as resp:
                    async for ln in resp.aiter_lines():
                        if ln.startswith("data: ") and ln[6:] != "[DONE]":
                            try:
                                d = json.loads(ln[6:])["choices"][0]["delta"].get("content", "")
                                if d:
                                    full_out.append(d)
                                    writer.write(f"data: {json.dumps({'delta': d})}\n\n".encode())
                                    await writer.drain()
                            except Exception: pass
                DB.execute("INSERT INTO history (role, content) VALUES (?, ?)", ("user", prompt)); DB.execute("INSERT INTO history (role, content) VALUES (?, ?)", ("assistant", "".join(full_out))); DB.commit()
                writer.write(f"data: {json.dumps({'done': True, 'meta': f'{time.time()-t0:.2f}s · stream'})}\n\n".encode())
            await writer.drain()
            return
        elif method == "POST" and (path == "/ask" or path.startswith("/webhook/")):
            data = json.loads(body or "{}")
            wa_from = ""
            if path == "/webhook/whatsapp" and "entry" in data:
                try:
                    m0 = data["entry"][0]["changes"][0]["value"]["messages"][0]
                    prompt, wa_from = m0["text"]["body"].strip(), m0["from"]
                except Exception: prompt = ""
            else:
                prompt = (data.get("prompt") or data.get("text") or data.get("message") or "").strip()
            if not prompt:
                _http_reply(writer, 400, json.dumps({"error": "Missing prompt"}))
            else:
                res = await _run_prompt(prompt, str(data.get("agent", "")).strip(), str(data.get("session", "gateway")), client)
                if wa_from and os.getenv("WHATSAPP_TOKEN") and os.getenv("WHATSAPP_PHONE_ID"):
                    await client.post(f"https://graph.facebook.com/v20.0/{os.getenv('WHATSAPP_PHONE_ID')}/messages", headers={"Authorization": f"Bearer {os.getenv('WHATSAPP_TOKEN')}"}, json={"messaging_product": "whatsapp", "to": wa_from, "text": {"body": res.get("reply", "")[:4000]}}, timeout=15)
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
