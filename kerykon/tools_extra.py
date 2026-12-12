import os
import base64, csv, datetime, hashlib, json, math, os, platform, re, secrets, socket, subprocess
from pathlib import Path
import httpx
import shutil, tempfile
from kerykon.subagent import run_parallel
from kerykon.vault import forget, recall

def _t(name, desc, props):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": props, "required": list(props.keys())}}}

EXTRA_TOOLS = [
    _t("forget_fact", "Delete saved facts matching a query", {"query": {"type": "string"}}),
    _t("list_facts", "List top saved facts from Vault", {"limit": {"type": "integer"}}),
    _t("export_vault", "Export facts and entities to a markdown file", {"path": {"type": "string"}}),
    _t("list_skills", "List available skills matching filter", {"filter": {"type": "string"}}),
    _t("list_drafts", "List pending outgoing message drafts", {"status": {"type": "string"}}),
    _t("append_file", "Append text to an existing file", {"path": {"type": "string"}, "content": {"type": "string"}}),
    _t("patch_file", "Replace exact text once inside a file", {"path": {"type": "string"}, "old": {"type": "string"}, "new": {"type": "string"}}),
    _t("list_dir", "List files and folders in a directory", {"path": {"type": "string"}}),
    _t("search_files", "Search for text across files in a folder", {"path": {"type": "string"}, "pattern": {"type": "string"}}),
    _t("file_info", "Get file size and modified time", {"path": {"type": "string"}}),
    _t("delete_file", "Delete a single file safely (never dirs)", {"path": {"type": "string"}}),
    _t("http_json", "Send GET or POST JSON request to an API", {"method": {"type": "string"}, "url": {"type": "string"}, "body": {"type": "string"}}),
    _t("check_url", "Check HTTP status code and latency of a URL", {"url": {"type": "string"}}),
    _t("dns_lookup", "Resolve IP address for a domain name", {"host": {"type": "string"}}),
    _t("extract_links", "Extract all HTTP links from a webpage", {"url": {"type": "string"}}),
    _t("sys_info", "Get OS, Python version, CPU count, and cwd", {"detail": {"type": "string"}}),
    _t("env_get", "Read a safe non-secret environment variable", {"name": {"type": "string"}}),
    _t("git_status", "Show git status and branch for a repo", {"repo": {"type": "string"}}),
    _t("git_diff", "Show recent git diff or last 5 commits", {"repo": {"type": "string"}}),
    _t("git_commit", "Stage all changes and commit in a repo", {"repo": {"type": "string"}, "message": {"type": "string"}}),
    _t("calc", "Evaluate a safe math expression", {"expr": {"type": "string"}}),
    _t("json_parse", "Pretty-print or validate a JSON string", {"raw": {"type": "string"}}),
    _t("csv_summary", "Inspect headers and row count of a CSV file", {"path": {"type": "string"}}),
    _t("hash_text", "Compute sha256 or md5 hash of text", {"algo": {"type": "string"}, "text": {"type": "string"}}),
    _t("base64_conv", "Encode or decode base64 text", {"mode": {"type": "string"}, "text": {"type": "string"}}),
    _t("gen_password", "Generate a secure random password", {"length": {"type": "integer"}}),
    _t("now_time", "Get current local date, time, and weekday", {"tz": {"type": "string"}}),
    _t("remove_routine", "Delete a scheduled routine by ID", {"id": {"type": "integer"}}),
    _t("count_lines", "Count lines, words, and chars in a file", {"path": {"type": "string"}}),
    _t("ping_host", "Test TCP reachability to host:port", {"host": {"type": "string"}, "port": {"type": "integer"}}),
    _t("parallel_tasks", "Run up to 5 subtasks concurrently using parallel worker subagents", {"tasks_pipe": {"type": "string"}}),
    _t("run_sandbox", "Execute Python or shell code in Docker (if available) or isolated temp dir", {"lang": {"type": "string"}, "code": {"type": "string"}}),
]

async def run_extra_tool(name, args, db, home: Path, client: httpx.AsyncClient):
    if name == "forget_fact": return f"Removed {forget(db, home, args['query'])} fact(s)."
    if name == "list_facts":
        rows = db.execute("SELECT key,value,tag FROM facts ORDER BY importance DESC LIMIT ?", (max(1, int(args["limit"])),)).fetchall()
        return "\n".join(f"[{t}] {k} = {v}" for k, v, t in rows) or "No facts saved."
    if name == "export_vault":
        p = Path(args["path"]).expanduser(); p.parent.mkdir(parents=True, exist_ok=True)
        rows = db.execute("SELECT key,value,tag FROM facts").fetchall()
        p.write_text("# Kerykon Vault Export\n" + "\n".join(f"- [{t}] {k}: {v}" for k, v, t in rows), encoding="utf-8")
        return f"Exported {len(rows)} facts to {p}."
    if name == "list_skills":
        f = args["filter"].lower()
        return (lambda ns: f"Total {len(ns)} skills: " + (", ".join(ns) or "None."))(sorted(p.stem for p in (home / "skills").glob("*.md") if f in p.stem.lower()))
    if name == "list_drafts":
        rows = db.execute("SELECT id,platform,recipient,body FROM drafts WHERE status=?", (args["status"] or "pending",)).fetchall()
        return "\n".join(f"#{i} [{p}->{r}] {b}" for i, p, r, b in rows) or "No drafts."
    if name == "append_file":
        p = Path(args["path"]).expanduser()
        with p.open("a", encoding="utf-8") as fh: fh.write(args["content"])
        return f"Appended to {p}."
    if name == "patch_file":
        p = Path(args["path"]).expanduser()
        if not p.exists(): return "File not found."
        txt = p.read_text(encoding="utf-8")
        if args["old"] not in txt: return "Target snippet not found."
        p.write_text(txt.replace(args["old"], args["new"], 1), encoding="utf-8")
        return f"Patched {p}."
    if name == "list_dir":
        p = Path(args["path"]).expanduser()
        return "\n".join(sorted(x.name + ("/" if x.is_dir() else "") for x in p.iterdir())[:60]) if p.exists() else "Not found."
    if name == "search_files":
        p = Path(args["path"]).expanduser(); pat = args["pattern"]
        hits = []
        for f in p.rglob("*"):
            if f.is_file() and f.stat().st_size < 200_000:
                for i, ln in enumerate(f.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
                    if pat in ln: hits.append(f"{f.name}:{i}: {ln.strip()[:80]}")
                    if len(hits) >= 20: return "\n".join(hits)
        return "\n".join(hits) or "No matches."
    if name == "file_info":
        p = Path(args["path"]).expanduser()
        if not p.exists(): return "Not found."
        st = p.stat()
        return f"{p.name}: {st.st_size} bytes, modified {datetime.datetime.fromtimestamp(st.st_mtime):%Y-%m-%d %H:%M}"
    if name == "delete_file":
        p = Path(args["path"]).expanduser()
        if not p.is_file(): return "Not a file."
        p.unlink(); return f"Deleted {p}."
    if name == "http_json":
        m = args["method"].upper(); b = json.loads(args["body"]) if args["body"].strip() else None
        r = await client.request(m, args["url"], json=b, timeout=15)
        return f"HTTP {r.status_code}\n{r.text[:2500]}"
    if name == "check_url":
        r = await client.get(args["url"], follow_redirects=True, timeout=10)
        return f"HTTP {r.status_code} ({r.elapsed.total_seconds():.2f}s) -> {r.url}"
    if name == "dns_lookup": return socket.gethostbyname(args["host"])
    if name == "extract_links":
        r = await client.get(args["url"], follow_redirects=True, timeout=12)
        return "\n".join(dict.fromkeys(re.findall(r"https?://[^\s\"'<>]+", r.text))[:25]) or "No links."
    if name == "sys_info": return f"{platform.system()} {platform.release()} | Python {platform.python_version()} | CPUs: {os.cpu_count()} | CWD: {os.getcwd()}"
    if name == "env_get":
        n = args["name"].upper()
        return "[hidden secret]" if any(k in n for k in ("KEY", "TOKEN", "SECRET", "PASS")) else os.getenv(n, "(unset)")
    if name == "git_status": return subprocess.run(["git", "-C", str(Path(args["repo"]).expanduser()), "status", "-sb"], capture_output=True, text=True).stdout or "Not a git repo."
    if name == "git_diff": return subprocess.run(["git", "-C", str(Path(args["repo"]).expanduser()), "log", "-5", "--oneline"], capture_output=True, text=True).stdout or "No commits."
    if name == "git_commit":
        rp = str(Path(args["repo"]).expanduser())
        subprocess.run(["git", "-C", rp, "add", "-A"], check=False)
        return subprocess.run(["git", "-C", rp, "commit", "-m", args["message"]], capture_output=True, text=True).stdout or "Done."
    if name == "calc":
        env = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
        return str(eval(args["expr"], {"__builtins__": {}}, env))
    if name == "json_parse": return json.dumps(json.loads(args["raw"]), indent=2)[:2500]
    if name == "csv_summary":
        p = Path(args["path"]).expanduser()
        with p.open(encoding="utf-8", errors="ignore") as f:
            rows = list(csv.reader(f))
        return f"Rows: {len(rows)} | Header: {rows[0] if rows else []}"
    if name == "hash_text": return hashlib.new(args["algo"].lower(), args["text"].encode()).hexdigest()
    if name == "base64_conv":
        t = args["text"].encode()
        return (base64.b64encode(t) if args["mode"] == "encode" else base64.b64decode(t)).decode()
    if name == "gen_password":
        chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*"
        return "".join(secrets.choice(chars) for _ in range(max(8, min(64, int(args["length"])))))
    if name == "now_time": return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S (%A)")
    if name == "remove_routine":
        cur = db.execute("DELETE FROM routines WHERE id=?", (int(args["id"]),)); db.commit()
        return f"Removed {cur.rowcount} routine."
    if name == "count_lines":
        p = Path(args["path"]).expanduser()
        t = p.read_text(encoding="utf-8", errors="ignore") if p.exists() else ""
        return f"Lines: {len(t.splitlines())} | Words: {len(t.split())} | Chars: {len(t)}"
    if name == "ping_host":
        with socket.create_connection((args["host"], int(args["port"])), timeout=4):
            return f"Reachable: {args['host']}:{args['port']}"
    if name == "parallel_tasks":
        return await run_parallel(args["tasks_pipe"].split("|"), client, db, home)
    if name == "run_sandbox":
        lang, code = args["lang"].lower(), args["code"]
        with tempfile.TemporaryDirectory() as td:
            if shutil.which("docker"):
                img = "python:3.12-slim" if "py" in lang else "alpine:3.20"
                cmd = ["docker", "run", "--rm", "--network=none", "--cap-drop=ALL", "--pids-limit=64", "-m", "256m", img,
                       "python3" if "py" in lang else "sh", "-c", code]
            else:
                cmd = ["python3" if "py" in lang else "sh", "-c", code]
            safe_env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": td, "TMPDIR": td}
            def _limits():
                try:
                    import resource
                    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
                    resource.setrlimit(resource.RLIMIT_FSIZE, (10 * 1024 * 1024, 10 * 1024 * 1024))
                except Exception:
                    pass
            kw = {"cwd": td, "capture_output": True, "text": True, "timeout": 15}
            if not shutil.which("docker"):
                kw["env"] = safe_env
                if os.name == "posix":
                    kw["preexec_fn"] = _limits
            p = subprocess.run(cmd, **kw)
            return ((p.stdout + p.stderr).strip()[:3000]) or "(no output)"
    return "Unknown extra tool."
