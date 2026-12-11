import asyncio, os
from kerykon.core import SKILLS, SocialHub, get_http, run_agent, scheduler_loop, setup

async def run_bot():
    token = os.getenv("BOT_TOKEN", "")
    admin = os.getenv("ADMIN_CHAT_ID", "")
    if not token:
        print("Set BOT_TOKEN in `kerykon setup` first."); return
    api = f"https://api.telegram.org/bot{token}"
    db, hub, http, history, offset = setup(), SocialHub(get_http()), get_http(), [], 0

    async def reply(cid, txt):
        await http.post(f"{api}/sendMessage", json={"chat_id": cid, "text": txt[:4000]})

    async def on_routine(name, out):
        if admin: await reply(admin, f"[routine:{name}]\n{out}")

    bg = asyncio.create_task(scheduler_loop(db, hub, on_routine))
    print("Kerykon Telegram Control Bot running...")
    try:
        while True:
            r = (await http.get(f"{api}/getUpdates", params={"timeout": 25, "offset": offset}, timeout=35)).json()
            for u in r.get("result", []):
                offset = u["update_id"] + 1
                msg = u.get("message") or {}
                cid, txt = str(msg.get("chat", {}).get("id", "")), (msg.get("text") or "").strip()
                if not cid or not txt: continue
                if admin and cid != admin: continue
                if not admin: await reply(cid, f"Your ADMIN_CHAT_ID is: {cid} (add it in `kerykon setup` to lock bot)")
                if txt == "/skills": await reply(cid, ", ".join(sorted(p.stem for p in SKILLS.glob("*.md"))))
                elif txt == "/drafts":
                    rows = [f"#{d['id']} [{d['plat']}] {d['to_user']}: {d['txt']}" for d in db.execute("SELECT * FROM drafts WHERE st='pending'")]
                    await reply(cid, "\n".join(rows) or "No pending drafts.")
                elif txt.startswith("/reject "):
                    db.execute("UPDATE drafts SET st='rejected' WHERE id=?", (int(txt.split()[1]),)); db.commit()
                    await reply(cid, "Draft rejected.")
                elif txt.startswith("/approve "):
                    d = db.execute("SELECT * FROM drafts WHERE id=? AND st='pending'", (int(txt.split()[1]),)).fetchone()
                    if d:
                        res = await hub.send(d["plat"], d["to_user"], d["txt"])
                        db.execute("UPDATE drafts SET st='sent' WHERE id=?", (d["id"],)); db.commit()
                        await reply(cid, res)
                    else: await reply(cid, "Draft not found.")
                else:
                    prompt = "Run my daily brief and queue draft replies for urgent messages." if txt == "/digest" else txt
                    try:
                        route, out = await run_agent(db, hub, prompt, history, allow_shell=False)
                        await reply(cid, f"[{route}]\n{out}")
                    except Exception as e:
                        await reply(cid, f"Error: {e}")
    finally:
        bg.cancel()
        await http.aclose()
