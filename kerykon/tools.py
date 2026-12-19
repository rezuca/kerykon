from kerykon import termux_tools
from pathlib import Path
import json as _json, time as _time
def _save_ckpt(home: Path, target: Path):
    if not home or (target.exists() and not target.is_file()):
        return
    d = home / "checkpoints"
    d.mkdir(parents=True, exist_ok=True)
    bak_val = None
    if target.exists():
        bak = d / f"{int(_time.time()*1000)}_{target.name}"
        bak.write_bytes(target.read_bytes())
        bak_val = str(bak)
    hp = d / "history.json"
    hist = _json.loads(hp.read_text(encoding="utf-8")) if hp.exists() else []
    hist.append({"target": str(target.resolve()), "backup": bak_val})
    hp.write_text(_json.dumps(hist[-20:]), encoding="utf-8")

def rollback_last(home: Path) -> str:
    hp = home / "checkpoints" / "history.json"
    if not hp.exists():
        return "No checkpoints to roll back."
    hist = _json.loads(hp.read_text(encoding="utf-8"))
    if not hist:
        return "No checkpoints to roll back."
    item = hist.pop()
    hp.write_text(_json.dumps(hist), encoding="utf-8")
    tgt = Path(item["target"])
    if item["backup"] is None:
        tgt.unlink(missing_ok=True)
        return f"Removed newly created {tgt}"
    bak = Path(item["backup"])
    if not bak.exists():
        return "Checkpoint backup missing."
    tgt.write_bytes(bak.read_bytes())
    return f"Rolled back {tgt}"

import json, subprocess
from pathlib import Path
import httpx
from kerykon.subagent import run_subagent
from kerykon.tools_extra import EXTRA_TOOLS, run_extra_tool
from kerykon.vault import archive, recall, remember, save_entity

def _t(name, desc, props):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": list(props.keys())}}}

CORE_TOOLS = [
    _t("remember_fact", "Save a durable user/project fact to long-term memory",
       {"key": {"type": "string"}, "value": {"type": "string"}, "tag": {"type": "string"}, "importance": {"type": "integer"}}),
    _t("save_entity", "Store a person, client, or project profile in the vault",
       {"name": {"type": "string"}, "kind": {"type": "string"}, "details": {"type": "string"}}),
    _t("recall_vault", "Search all saved facts, entities, and past history via FTS5", {"query": {"type": "string"}}),
    _t("delegate_task", "Delegate a research, summary, or draft subtask to a fast worker subagent", {"task": {"type": "string"}}),
    _t("read_skill", "Load full instructions for a skill by name", {"name": {"type": "string"}}),
    _t("save_skill", "Create or update a reusable markdown skill", {"name": {"type": "string"}, "content": {"type": "string"}}),
    _t("fetch_unread", "Fetch unread social/messaging inbox items", {"platform": {"type": "string"}}),
    _t("queue_reply", "Queue an outgoing reply draft for user approval",
       {"platform": {"type": "string"}, "recipient": {"type": "string"}, "body": {"type": "string"}}),
    _t("read_file", "Read a local file (first 4000 chars)", {"path": {"type": "string"}}),
    _t("write_file", "Write text to a local file", {"path": {"type": "string"}, "content": {"type": "string"}}),
    _t("web_fetch", "Fetch text from an HTTP/HTTPS URL", {"url": {"type": "string"}}),
    _t("run_shell", "Run a safe local shell command", {"cmd": {"type": "string"}}),
    _t("add_routine", "Schedule a recurring background prompt",
       {"name": {"type": "string"}, "every_min": {"type": "integer"}, "prompt": {"type": "string"}}),
    _t("list_routines", "List active scheduled routines", {"filter": {"type": "string"}}),
]

TOOLS = CORE_TOOLS + EXTRA_TOOLS

def pick_tools(prompt: str):
    p = prompt.lower()
    keep = {"remember_fact", "recall_vault", "read_skill"}
    if any(w in p for w in ("forget", "delete fact", "list fact", "export vault")): keep |= {"forget_fact", "list_facts", "export_vault"}
    if any(w in p for w in ("person", "client", "project", "contact", "profile")): keep.add("save_entity")
    if any(w in p for w in ("delegate", "research", "compare", "analyze", "summarize", "summarise", "subagent", "plan")): keep.update(("delegate_task", "parallel_tasks"))
    if any(w in p for w in ("inbox", "unread", "brief", "triage", "reply", "whatsapp", "telegram", "draft")): keep |= {"fetch_unread", "queue_reply", "list_drafts"}
    if any(w in p for w in ("file", "code", "edit", "read", "write", "patch", "folder", "dir", "search", "csv", "line", "delete", ".py", ".md", "save", "create", "summary", "note", ".txt", ".json", ".html", ".log", "~/")):
        keep |= {"read_file", "write_file", "append_file", "patch_file", "list_dir", "search_files", "file_info", "count_lines", "csv_summary", "delete_file"}
    if any(w in p for w in ("http", "url", "web", "site", "fetch", "api", "dns", "link", "ping", "port")):
        keep |= {"web_fetch", "http_json", "check_url", "dns_lookup", "extract_links", "ping_host"}
    if any(w in p for w in ("git", "repo", "commit", "diff", "status")): keep |= {"git_status", "git_diff", "git_commit"}
    if any(w in p for w in ("run", "shell", "termux", "cmd", "ls", "python", "sys", "env", "cpu", "disk", "du", "df", "usage", "space", "size", "check", "bash", "pip", "pkg", "~/")): keep |= {"run_shell", "run_sandbox", "sys_info", "env_get"}
    if any(w in p for w in ("calc", "math", "json", "hash", "sha256", "md5", "base64", "password", "time", "date")):
        keep |= {"calc", "json_parse", "hash_text", "base64_conv", "gen_password", "now_time"}
    if any(w in p for w in ("skill", "learn", "save skill")): keep |= {"save_skill", "list_skills"}
    if any(w in p for w in ("every", "routine", "cron", "schedule", "remind")): keep |= {"add_routine", "list_routines", "remove_routine"}
    return [t for t in TOOLS if t["function"]["name"] in keep][:12]

async def run_tool(name, args, db, home: Path, hub, client: httpx.AsyncClient):
    if name == "android_battery": return termux_tools.android_battery()
    if name == "android_clipboard": return termux_tools.android_clipboard(args.get("text", ""))
    if name == "android_notify": return termux_tools.android_notify(args.get("title", "Kerykon"), args.get("content", ""))
    if name == "android_speak": return termux_tools.android_speak(args.get("text", ""))
    if name == "browse_page":
        from kerykon.browser import browse_page
        return await browse_page(str(args.get("url", "")))
    if name == "run_shell":
        from kerykon.security import safe_mode, sandbox_cmd
        import shutil
        if safe_mode() and not shutil.which("bwrap"):
            return "Blocked: run_shell disabled in KERYKON_SAFE_MODE=1"
        if safe_mode() and isinstance(args, dict) and "cmd" in args:
            args["cmd"] = sandbox_cmd(str(args["cmd"]))
    if name == "remember_fact":
        remember(db, home, args["key"], args["value"], args["tag"], args["importance"])
        return f"Saved fact [{args['tag']}] {args['key']}."
    if name == "save_entity":
        save_entity(db, args["name"], args["kind"], args["details"])
        return f"Saved entity {args['name']} ({args['kind']})."
    if name == "recall_vault": return recall(db, args["query"])
    if name == "delegate_task": return await run_subagent(args["task"], client, db, home)
    if name == "read_skill":
        p = home / "skills" / f"{args['name'].replace('.md','')}.md"
        return p.read_text(encoding="utf-8")[:3000] if p.exists() else "Skill not found."
    if name == "save_skill":
        p = home / "skills" / f"{args['name'].replace('.md','')}.md"
        _save_ckpt(home, p)
        p.write_text(args["content"], encoding="utf-8"); return f"Saved skill {p.stem}."
    if name == "fetch_unread":
        items = await hub.fetch_unread(args["platform"]) if hasattr(hub, "fetch_unread") else []
        txt = json.dumps(items, ensure_ascii=False)[:2500]; archive(db, "inbox", txt, args["platform"]); return txt
    if name == "queue_reply":
        cur = db.execute("INSERT INTO drafts(platform,recipient,body,ts) VALUES(?,?,?,strftime('%s','now'))",
                         (args["platform"], args["recipient"], args["body"]))
        db.commit(); return f"Queued draft #{cur.lastrowid} (/drafts, /approve {cur.lastrowid})."
    if name == "read_file":
        p = Path(args["path"]).expanduser()
        return p.read_text(encoding="utf-8", errors="ignore")[:4000] if p.exists() else "File not found."
    if name == "write_file":
        p = Path(args["path"]).expanduser(); p.parent.mkdir(parents=True, exist_ok=True)
        _save_ckpt(home, p)
        p.write_text(args["content"], encoding="utf-8"); return f"Wrote {len(args['content'])} chars to {p}."
    if name == "web_fetch":
        r = await client.get(args["url"], follow_redirects=True, timeout=15)
        txt = r.text[:3500]; archive(db, "web", txt, args["url"]); return txt
    if name == "run_shell":
        cmd = args["cmd"]
        if any(bad in cmd for bad in ("rm -rf /", "mkfs", ":(){")): return "Blocked unsafe command."
        p = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=20)
        out = (p.stdout + p.stderr).strip()[:3000]; archive(db, "shell", out, cmd); return out or "(no output)"
    if name == "add_routine":
        db.execute("INSERT INTO routines(name,every_min,prompt) VALUES(?,?,?)",
                   (args["name"], max(1, int(args["every_min"])), args["prompt"]))
        db.commit(); return f"Routine '{args['name']}' set every {args['every_min']}m."
    if name == "list_routines":
        rows = db.execute("SELECT id,name,every_min,prompt FROM routines").fetchall()
        return "\n".join(f"#{i} {n} (every {m}m): {pr}" for i, n, m, pr in rows) or "No routines."
    return await run_extra_tool(name, args, db, home, client)

TOOLS.append({"type":"function","function":{"name":"browse_page","description":"Fetch and read text from any web URL","parameters":{"type":"object","properties":{"url":{"type":"string"}},"required":["url"]}}})

def _fn(name, desc, props=None, req=None):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {"type": "object", "properties": props or {}, "required": req or []}}}

TOOLS.extend([
    _fn("android_battery", "Get phone battery status"),
    _fn("android_clipboard", "Read or set Android clipboard", {"text": {"type": "string"}}),
    _fn("android_notify", "Send Android notification", {"title": {"type": "string"}, "content": {"type": "string"}}, ["title", "content"]),
    _fn("android_speak", "Speak text via Android TTS", {"text": {"type": "string"}}, ["text"]),
])
