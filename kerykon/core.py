import asyncio, json, os, time, uuid
from pathlib import Path
import httpx
from kerykon.skills import seed_workspace
from kerykon.social import SocialHub
from kerykon.subagent import auto_compact, auto_learn_skill, run_parallel, run_subagent
from kerykon.tools import TOOLS, pick_tools, rollback_last, run_tool
from kerykon.tui import B, D, R, Spinner, grad_text, pick_skills, render_banner, render_status
from kerykon.vault import (
    PERSONALITIES, archive, cost_report, forget, get_soul,
    get_cached, init_vault, log_tokens, recall, remember, set_cached, vault_stats,
)

HOME = Path.home() / ".kerykon"
SKILLS = HOME / "skills"
CLOUD_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1/chat/completions")
CLOUD_MODEL = os.getenv("LLM_MODEL", "openai/gpt-oss-120b")
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "openai/gpt-oss-20b")
DB = init_vault(HOME)
seed_workspace(HOME)
HUB = SocialHub()

def _friendly_err(e: Exception) -> str:
    if isinstance(e, (httpx.ConnectError, httpx.ConnectTimeout)):
        return "Offline: No internet connection — check Wi-Fi/data and try again."
    if isinstance(e, httpx.ReadTimeout):
        return "Timeout: API took too long to respond — try again."
    if isinstance(e, httpx.HTTPStatusError):
        code = e.response.status_code
        if code == 401: return "Invalid API key (401) — run 'kerykon setup' to update it."
        if code in (402, 403): return f"API access/quota error ({code}) — check your account plan."
        if code == 404: return "Model or endpoint not found (404) — check LLM_MODEL in ~/.kerykon/.env."
        if code == 429: return "Rate limit hit (429) — wait a few seconds and retry."
        return f"API error ({code}) — try again shortly."
    return (str(e).splitlines() or [type(e).__name__])[0][:140]

async def _llm(client, msgs, tools, model):
    key = (os.getenv("GROQ_API_KEY") or os.getenv("CLOUD_API_KEY") or os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    if not key: raise RuntimeError("API key missing in ~/.kerykon/.env — run: kerykon setup")
    body = {"model": model, "messages": msgs, "temperature": 0.3}
    if tools: body["tools"] = tools
    r = await client.post(CLOUD_URL, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=45)
    if r.status_code == 429 and model != FALLBACK_MODEL:
        body["model"] = FALLBACK_MODEL
        r = await client.post(CLOUD_URL, headers={"Authorization": f"Bearer {key}"}, json=body, timeout=45)
    r.raise_for_status()
    return r.json(), body["model"]

async def ask(prompt: str, mode: str = "default", client=None):
    own = client is None
    if own: client = httpx.AsyncClient()
    t0, tin, tout, seen = time.time(), 0, 0, set()
    try:
        skills = ", ".join(pick_skills(SKILLS, prompt, top=8))
        mem_hits = recall(DB, prompt, limit=5)
        sys_msg = f"{get_soul(HOME, mode)}\nMatched skills (call read_skill if needed): {skills}\nVault hits:\n{mem_hits}"
        hist = [{"role": r, "content": c} for r, c in DB.execute("SELECT role,content FROM history ORDER BY id DESC LIMIT 10").fetchall()][::-1]
        msgs = [{"role": "system", "content": sys_msg}] + hist + [{"role": "user", "content": prompt}]
        tools = pick_tools(prompt)
        simple = len(tools) <= 3 and len(prompt) < 120 and not prompt.startswith("/")
        if simple:
            hit = get_cached(DB, prompt)
            if hit: return f"{hit}\n\n(0-token cache hit)", 0, 0, time.time() - t0
        model_pick = FALLBACK_MODEL if simple else CLOUD_MODEL
        trace = []
        for _ in range(6):
            data, used_model = await _llm(client, msgs, tools, model_pick)
            u = data.get("usage", {}); tin += u.get("prompt_tokens", 0); tout += u.get("completion_tokens", 0)
            log_tokens(DB, used_model, u.get("prompt_tokens", 0), u.get("completion_tokens", 0))
            msg = (data["choices"][0] if data.get("choices") else (_ for _ in ()).throw(RuntimeError(f"Empty model response: {str(data)[:200]}")))["message"]; tcalls = msg.get("tool_calls") or []
            if not tcalls:
                ans = (msg.get("content") or "").strip()
                DB.execute("INSERT INTO history(role,content,ts) VALUES('user',?,?)", (prompt, time.time())); DB.execute("INSERT INTO history(role,content,ts) VALUES('assistant',?,?)", (ans, time.time()))
                DB.commit(); archive(DB, "chat", f"U: {prompt}\nA: {ans}", mode)
                if simple and not trace: set_cached(DB, prompt, ans)
                if len(trace) >= 2:
                    asyncio.create_task(auto_learn_skill(prompt, "\n".join(trace), client, DB, SKILLS))
                try: await auto_compact(DB, client)
                except Exception: pass
                return ans, tin, tout, time.time() - t0
            msgs.append({"role": "assistant", "content": msg.get("content") or "", "tool_calls": tcalls})
            for tc in tcalls:
                fn = tc["function"]["name"]; raw = tc["function"].get("arguments", "{}")
                sig = f"{fn}:{raw}"
                if sig in seen: res = "Loop guard: already ran this exact tool call."
                else:
                    seen.add(sig); print(f"{D}  ↳ {fn}({raw[:50]}){R}")
                    res = await run_tool(fn, json.loads(raw), DB, HOME, HUB, client)
                    trace.append(f"{fn}({raw[:80]}) -> {str(res)[:180]}")
                msgs.append({"role": "tool", "tool_call_id": tc["id"], "content": str(res)[:3000]})
        return "Reached tool step limit.", tin, tout, time.time() - t0
    finally:
        if own: await client.aclose()

async def _scheduler(client):
    while True:
        await asyncio.sleep(30)
        now = time.time()
        for rid, name, every_min, pr, last_run in DB.execute("SELECT id,name,every_min,prompt,last_run FROM routines").fetchall():
            if now - (last_run or 0) >= every_min * 60:
                DB.execute("UPDATE routines SET last_run=? WHERE id=?", (now, rid)); DB.commit()
                try: await run_subagent(f"Routine [{name}]: {pr}", client, DB, HOME)
                except Exception: pass

async def run_cli():
    mode, sid = "default", uuid.uuid4().hex[:7]
    render_banner(CLOUD_MODEL, HOME, len(list(SKILLS.glob("*.md"))), len(TOOLS), vault_stats(DB, HOME)["total"], mode, sid)
    async with httpx.AsyncClient() as client:
        bg = asyncio.create_task(_scheduler(client))
        try:
            while True:
                try: q = await asyncio.to_thread(input, f"{B}{grad_text('kerykon>')}{R} ")
                except (EOFError, KeyboardInterrupt): print(); break
                if q.strip():
                    import shutil as _sh, textwrap as _tw
                    _w = max(20, _sh.get_terminal_size((60, 24)).columns)
                    print("\033[1A\r\033[2K", end="")
                    for _ln in (_tw.wrap(q.strip(), _w - 2) or [q.strip()]):
                        print(f"\033[48;2;20;18;38m\033[38;2;245;245;247m {_ln.ljust(_w - 2)} \033[0m")
                q = q.strip()
                if not q: continue
                if q.lower() in ("quit", "exit", "/exit", "/quit"): break
                if q == "/help":
                    print(f"{D}/brief /triage /delegate <task> /remember <k=v> /forget <q> /recall <q>\n/vault /entities /routines /compact /skills [f] /read <s> /drafts /approve <id> /reject <id> /cost /personality <m> /rollback /clear{R}\n"); continue
                if q == "/rollback": print(rollback_last(HOME) + "\n"); continue
                if q == "/vault":
                    s = vault_stats(DB, HOME)
                    print(f"Facts: {s['facts']} | Entities: {s['entities']} | Archive: {s['archive']} | DB: {s['kb']} KB\n"); continue
                if q == "/compact":
                    ok = await auto_compact(DB, client, threshold=4)
                    print(("Compacted old turns into Vault." if ok else "History already compact.") + "\n"); continue
                if q.startswith("/parallel "):
                    async with Spinner("parallel workers"): res = await run_parallel(q[10:].split("|"), client, DB, HOME)
                    print(f"\n{res}\n"); continue
                if q.startswith("/delegate "):
                    async with Spinner("subagent"): res = await run_subagent(q[10:], client, DB, HOME)
                    print(f"\n{res}\n"); continue
                if q == "/routines":
                    rows = DB.execute("SELECT id,name,every_min,prompt FROM routines").fetchall()
                    print("\n".join(f"#{i} {n} ({m}m): {p}" for i, n, m, p in rows) or "No routines."); print(); continue
                if q.startswith("/remember "):
                    raw = q[10:].strip(); k, v = (raw.split("=", 1) if "=" in raw else (raw[:28], raw))
                    remember(DB, HOME, k, v, "user", 4); print("Saved to MEMORY.md + Vault.\n"); continue
                if q.startswith("/forget "): print(f"Removed {forget(DB, HOME, q[8:])} fact(s).\n"); continue
                if q == "/entities":
                    rows = DB.execute("SELECT name,kind,details FROM entities ORDER BY updated DESC LIMIT 20").fetchall()
                    print("\n".join(f"- {n} ({k}): {d}" for n, k, d in rows) or "No entities."); print(); continue
                if q.startswith("/recall "): print(recall(DB, q[8:]) + "\n"); continue
                if q.startswith("/skills"):
                    flt = q[7:].strip().lower()
                    names = sorted(p.stem for p in SKILLS.glob("*.md") if flt in p.stem.lower())
                    print(f"Skills ({len(names)}): " + ", ".join(names) + "\n"); continue
                if q.startswith("/read "):
                    p = SKILLS / f"{q[6:].strip()}.md"
                    print((p.read_text(encoding="utf-8") if p.exists() else "Not found.") + "\n"); continue
                if q == "/drafts":
                    rows = DB.execute("SELECT id,platform,recipient,body FROM drafts WHERE status='pending'").fetchall()
                    print("\n".join(f"#{i} [{p}->{r}] {b}" for i, p, r, b in rows) or "No pending drafts."); print(); continue
                if q.startswith("/approve "):
                    did = int(q.split()[1])
                    row = DB.execute("SELECT platform,recipient,body FROM drafts WHERE id=?", (did,)).fetchone()
                    if not row: print("Draft not found.\n"); continue
                    plat, rec, body = row
                    res = await HUB.send_reply(plat, rec, body) if hasattr(HUB, "send_reply") else "Approved (connect Telegram/WhatsApp bridge to auto-send)."
                    DB.execute("UPDATE drafts SET status='sent' WHERE id=?", (did,)); DB.commit()
                    print(f"Draft #{did} -> {res}\n"); continue
                if q.startswith("/reject "):
                    did = int(q.split()[1]); DB.execute("UPDATE drafts SET status='rejected' WHERE id=?", (did,)); DB.commit()
                    print(f"Rejected draft #{did}.\n"); continue
                if q == "/cost": print(cost_report(DB) + "\n"); continue
                if q.startswith("/personality "):
                    m = q.split()[1].strip()
                    if m in PERSONALITIES: mode = m; print(f"Mode -> {mode}\n")
                    else: print("Modes:", ", ".join(PERSONALITIES), "\n")
                    continue
                if q.lower() in ("voice", "/voice"):
                    from kerykon.termux_tools import android_listen, android_speak
                    import shutil as _shv, textwrap as _twv
                    print("\033[48;2;20;18;38m\033[38;2;245;245;247m Voice mode ON — say stop to exit \033[0m")
                    while True:
                        _heard = await asyncio.to_thread(android_listen)
                        if not _heard or "timed out" in _heard.lower() or _heard.lower().strip() in ("stop", "exit", "quit", "bye"):
                            print("\033[48;2;20;18;38m\033[38;2;245;245;247m Voice mode OFF \033[0m\n"); break
                        _vw = max(20, _shv.get_terminal_size((60, 24)).columns)
                        print(f"\033[48;2;20;18;38m\033[38;2;245;245;247m {_heard.ljust(_vw - 2)} \033[0m")
                        _vans, _vtin, _vtout, _vdt = await ask(_heard, mode, client)
                        for _vr in _vans.strip().replace("\n\n", "\n").splitlines():
                            for _vl in (_twv.wrap(_vr, _vw - 2) if _vr.strip() else [""]):
                                print(f"\033[48;2;34;30;58m\033[38;2;245;245;247m {_vl.ljust(_vw - 2)} \033[0m")
                        render_status(_vtin, _vtout, _vdt, mode, vault_stats(DB, HOME)["total"])
                        android_speak(_vans[:300])
                    continue
                from kerykon.termux_tools import handle_phone_cmd
                _ph = handle_phone_cmd(q)
                if _ph is not None:
                    import shutil as _shp, textwrap as _twp
                    _pw = max(20, _shp.get_terminal_size((60, 24)).columns)
                    for _rl in _ph.splitlines():
                        for _pl in (_twp.wrap(_rl, _pw - 2) if _rl.strip() else [""]):
                            print(f"\033[48;2;34;30;58m\033[38;2;245;245;247m {_pl.ljust(_pw - 2)} \033[0m")
                    print()
                    continue
                if q.lower().startswith(("mail ", "/mail ")):
                    _parts = q.split(None, 2)
                    if len(_parts) < 3:
                        print("\033[48;2;34;30;58m\033[38;2;245;245;247m Usage: mail <to@email.com> <message> \033[0m")
                    else:
                        from kerykon.social import _send_gmail_sync
                        try:
                            async with Spinner("sending email"):
                                _mres = await asyncio.to_thread(_send_gmail_sync, _parts[1].strip(), _parts[2].strip())
                            print(f"\033[48;2;34;30;58m\033[38;2;245;245;247m {_mres} \033[0m")
                        except Exception as _me:
                            print(f"\033[48;2;34;30;58m\033[38;2;245;245;247m Gmail send failed: {_me} \033[0m")
                    continue
                if q.lower().strip() in ("send", "send now", "send it", "just send", "send email", "yes send", "send it now"):
                    _to = globals().get("_LAST_EMAIL_TO")
                    _body = globals().get("_LAST_DRAFT")
                    if not _to or not _body:
                        print("\033[48;2;34;30;58m\033[38;2;245;245;247m No recent email draft/recipient found. Try: mail <to@email.com> <msg> \033[0m")
                    else:
                        from kerykon.social import _send_gmail_sync
                        try:
                            async with Spinner(f"sending to {_to}"):
                                _sres = await asyncio.to_thread(_send_gmail_sync, _to, _body)
                            print(f"\033[48;2;34;30;58m\033[38;2;245;245;247m {_sres} \033[0m")
                            globals()["_LAST_DRAFT"] = None
                        except Exception as _se:
                            print(f"\033[48;2;34;30;58m\033[38;2;245;245;247m Gmail send failed: {_se} \033[0m")
                    continue
                if q == "/clear": DB.execute("DELETE FROM history"); DB.commit(); print("History cleared (Vault kept).\n"); continue
                if q.lower().startswith(("sms tr ", "/sms tr ")):
                    from kerykon.termux_tools import android_sms_read
                    _lg = q.split()[-1]
                    q = f"Translate these recent SMS messages into {_lg}, flag any urgent ones, and suggest a short reply:\n{android_sms_read(5)}"
                if q.lower().startswith(("callscript ", "/callscript ")):
                    _rest = q.split(None, 1)[1].strip().split(None, 1)
                    _lg = _rest[0] if len(_rest) > 0 else "english"
                    _goal = _rest[1] if len(_rest) > 1 else "polite greeting"
                    q = f"Write a short, natural phone call script in {_lg} for: {_goal}. Include a crisp English translation right underneath."
                _gm_hit = False
                if any(k in q.lower() for k in ("summarise my gmail", "summarize my gmail", "check my gmail", "read my gmail", "summarise gmail", "summarize gmail", "my emails", "unread emails", "check my emails", "summarise my emails", "summarize my emails")):
                    import time as _t_em
                    _ec = globals().get("_EMAIL_CACHE")
                    if _ec and (_t_em.time() - _ec[0]) < 120:
                        import shutil as _sh_e, textwrap as _tw_e
                        _ew = max(20, _sh_e.get_terminal_size((60, 24)).columns)
                        for _er in (_ec[1].strip() + "\n(0-token cache hit · 2m TTL)").splitlines():
                            for _el in (_tw_e.wrap(_er, _ew - 2) if _er.strip() else [""]):
                                print(f"\033[48;2;34;30;58m\033[38;2;245;245;247m {_el.ljust(_ew - 2)} \033[0m")
                        render_status(0, 0, 0.0, mode, vault_stats(DB, HOME)["total"])
                        continue
                    _gm_hit = True
                if any(k in q.lower() for k in ("summarise my gmail", "summarize my gmail", "check my gmail", "read my gmail", "summarise gmail", "summarize gmail", "my emails", "unread emails", "check my emails", "summarise my emails", "summarize my emails")):
                    try:
                        from kerykon.social import _fetch_gmail_unread_sync
                        async with Spinner("fetching gmail"):
                            _em = await asyncio.to_thread(_fetch_gmail_unread_sync, 5)
                        if _em:
                            _etxt = "\n".join(f"- From: {e.get('sender', e.get('from', '?'))} | Subject: {e.get('subject', '?')} | {str(e.get('snippet', e.get('body', '')))[:180]}" for e in _em)
                            q = f"Summarize these unread Gmail emails concisely by priority and note any that need a reply:\n{_etxt}"
                            globals()["_EMAIL_PENDING"] = True
                        else:
                            q = "Tell the user their Gmail inbox currently has 0 unread emails."
                    except Exception as _ge:
                        q = f"Tell the user Gmail fetch failed with: {_ge}"
                if q == "/brief": q = "Check unread messages across platforms and give me a crisp priority brief."
                elif q == "/triage": q = "Fetch unread messages, rank urgent ones, and queue polite reply drafts for approval."
                try:
                    async with Spinner("thinking"):
                        ans, tin, tout, dt = await ask(q, mode, client)
                        import re as _re_em
                        _found = _re_em.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", q + " " + ans)
                        if _found:
                            globals()["_LAST_EMAIL_TO"] = _found[-1]
                        if len(ans.strip()) > 30 and any(w in (q + " " + ans).lower() for w in ("email", "mail", "subject:", "dear ", "best regards", "best,")):
                            globals()["_LAST_DRAFT"] = ans.strip()
                        if globals().get("_EMAIL_PENDING"):
                            import time as _t_em2; globals()["_EMAIL_CACHE"] = (_t_em2.time(), ans); globals()["_EMAIL_PENDING"] = False
                    import shutil as _sh2, textwrap as _tw2
                    _ow = max(20, _sh2.get_terminal_size((60, 24)).columns)
                    for _raw in ans.strip().replace("\n\n", "\n").splitlines():
                        for _ol in (_tw2.wrap(_raw, _ow - 2) if _raw.strip() else [""]):
                            print(f"\033[48;2;34;30;58m\033[38;2;245;245;247m {_ol.ljust(_ow - 2)} \033[0m")
                    render_status(tin, tout, dt, mode, vault_stats(DB, HOME)["total"])
                except Exception as e:
                    print(f"\n\033[38;2;255;85;110m✗ {_friendly_err(e)}{R}\n")
        finally:
            bg.cancel()

async def main():
    await run_cli()
