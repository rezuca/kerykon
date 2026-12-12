import hashlib, re, sqlite3, time
from pathlib import Path

PERSONALITIES = {
    "default": "Sharp, fast, direct personal AI agent. No fluff.",
    "concise": "Ultra-brief bullet answers only. Maximum signal.",
    "coder": "Senior engineer. Clean code, exact commands, zero filler.",
    "marketer": "Punchy copywriter focused on hooks, clarity, and conversion.",
    "coach": "Practical, disciplined strategist. Actionable next steps.",
}

def init_vault(home: Path) -> sqlite3.Connection:
    home.mkdir(parents=True, exist_ok=True)
    for fname, default in [
        ("SOUL.md", "# Kerykon Soul\nDirect, fast, honest. Never send external messages without user approval.\n"),
        ("USER.md", "# User Profile\nOwner: Rishad Alam (rezuca). Mobile-first Termux builder.\n"),
        ("MEMORY.md", "# Core Memory\n"),
    ]:
        p = home / fname
        if not p.exists(): p.write_text(default, encoding="utf-8")
    db = sqlite3.connect(home / "kerykon.db", check_same_thread=False)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=NORMAL")
    db.executescript("""
        CREATE TABLE IF NOT EXISTS facts(
            key TEXT PRIMARY KEY, value TEXT, tag TEXT DEFAULT 'general',
            importance INT DEFAULT 3, updated REAL);
        CREATE TABLE IF NOT EXISTS entities(
            name TEXT PRIMARY KEY, kind TEXT, details TEXT, updated REAL);
        CREATE TABLE IF NOT EXISTS vault_hashes(h TEXT PRIMARY KEY);
        CREATE VIRTUAL TABLE IF NOT EXISTS vault_fts USING fts5(kind, content, meta, ts UNINDEXED);
        CREATE TABLE IF NOT EXISTS history(
            id INTEGER PRIMARY KEY AUTOINCREMENT, role TEXT, content TEXT, ts REAL);
        CREATE TABLE IF NOT EXISTS token_stats(
            id INTEGER PRIMARY KEY AUTOINCREMENT, model TEXT, tin INT, tout INT, ts REAL);
        CREATE TABLE IF NOT EXISTS routines(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, every_min INT, prompt TEXT, last_run REAL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS reply_cache(h TEXT PRIMARY KEY, answer TEXT, ts REAL);
        CREATE TABLE IF NOT EXISTS drafts(
            id INTEGER PRIMARY KEY AUTOINCREMENT, platform TEXT, recipient TEXT, body TEXT, status TEXT DEFAULT 'pending', ts REAL);
    """)
    cols = {r[1] for r in db.execute("PRAGMA table_info(token_stats)")}
    if cols and "tin" not in cols:
        db.execute("DROP TABLE token_stats")
        db.execute("CREATE TABLE token_stats(id INTEGER PRIMARY KEY AUTOINCREMENT, model TEXT, tin INT, tout INT, ts REAL)")
    db.commit()
    return db

def _sync_memory_md(db, home: Path):
    rows = db.execute("SELECT key, value, tag FROM facts ORDER BY importance DESC, updated DESC LIMIT 30").fetchall()
    lines = ["# Core Memory"] + [f"- [{t}] {k}: {v}" for k, v, t in rows]
    (home / "MEMORY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

def archive(db, kind: str, content: str, meta: str = ""):
    text = (content or "").strip()
    if len(text) < 4: return
    h = hashlib.sha256(f"{kind}:{text[:400]}".encode()).hexdigest()
    if db.execute("SELECT 1 FROM vault_hashes WHERE h=?", (h,)).fetchone(): return
    db.execute("INSERT INTO vault_hashes(h) VALUES(?)", (h,))
    db.execute("INSERT INTO vault_fts(kind, content, meta, ts) VALUES(?,?,?,?)", (kind, text[:4000], meta, time.time()))
    db.commit()

def remember(db, home: Path, key: str, value: str, tag: str = "general", importance: int = 3):
    db.execute("INSERT OR REPLACE INTO facts(key,value,tag,importance,updated) VALUES(?,?,?,?,?)",
               (key.strip(), value.strip(), tag.strip() or "general", max(1, min(5, int(importance))), time.time()))
    archive(db, "fact", f"{key}: {value}", tag)
    _sync_memory_md(db, home)
    db.commit()

def save_entity(db, name: str, kind: str, details: str):
    db.execute("INSERT OR REPLACE INTO entities(name,kind,details,updated) VALUES(?,?,?,?)",
               (name.strip(), kind.strip() or "topic", details.strip(), time.time()))
    archive(db, "entity", f"{name} ({kind}): {details}", kind)
    db.commit()

def forget(db, home: Path, query: str) -> int:
    q = f"%{query.strip()}%"
    cur = db.execute("DELETE FROM facts WHERE key LIKE ? OR value LIKE ? OR tag LIKE ?", (q, q, q))
    _sync_memory_md(db, home); db.commit()
    return cur.rowcount

def recall(db, query: str, limit: int = 6) -> str:
    tokens = re.findall(r"[A-Za-z0-9_]+", query or "")
    out = []
    if tokens:
        like = f"%{tokens[0]}%"
        for k, v, t in db.execute("SELECT key,value,tag FROM facts WHERE key LIKE ? OR value LIKE ? LIMIT 4", (like, like)):
            out.append(f"[fact:{t}] {k} = {v}")
        for n, k, d in db.execute("SELECT name,kind,details FROM entities WHERE name LIKE ? OR details LIKE ? LIMIT 3", (like, like)):
            out.append(f"[entity:{k}] {n}: {d}")
        fts_q = " OR ".join(f'"{t}"' for t in tokens[:6])
        try:
            for k, c in db.execute("SELECT kind, substr(content,1,240) FROM vault_fts WHERE vault_fts MATCH ? ORDER BY bm25(vault_fts) LIMIT ?", (fts_q, limit)):
                out.append(f"[{k}] {c}")
        except sqlite3.OperationalError:
            pass
    return "\n".join(dict.fromkeys(out))[:1800] or "No matching memories."

def vault_stats(db, home: Path) -> dict:
    f = db.execute("SELECT COUNT(*) FROM facts").fetchone()[0]
    e = db.execute("SELECT COUNT(*) FROM entities").fetchone()[0]
    a = db.execute("SELECT COUNT(*) FROM vault_fts").fetchone()[0]
    kb = int((home / "kerykon.db").stat().st_size / 1024) if (home / "kerykon.db").exists() else 0
    return {"facts": f, "entities": e, "archive": a, "total": f + e + a, "kb": kb}

def get_soul(home: Path, mode: str = "default") -> str:
    soul = (home / "SOUL.md").read_text(encoding="utf-8", errors="ignore")[:700]
    user = (home / "USER.md").read_text(encoding="utf-8", errors="ignore")[:500]
    mem = (home / "MEMORY.md").read_text(encoding="utf-8", errors="ignore")[:900]
    return f"{soul}\n{user}\n{mem}\nMode ({mode}): {PERSONALITIES.get(mode, PERSONALITIES['default'])}"

def log_tokens(db, model: str, tin: int, tout: int):
    db.execute("INSERT INTO token_stats(model,tin,tout,ts) VALUES(?,?,?,?)", (model, tin, tout, time.time()))
    db.commit()

def cost_report(db) -> str:
    rows = db.execute("SELECT model, COUNT(*), COALESCE(SUM(tin),0), COALESCE(SUM(tout),0) FROM token_stats GROUP BY model").fetchall()
    if not rows: return "No API usage logged yet."
    lines = []
    for m, calls, tin, tout in rows:
        rate = (0.17, 0.36) if "20b" in m else (0.33, 0.71)
        usd = (tin * rate[0] + tout * rate[1]) / 1_000_000
        lines.append(f"{m}: {calls} calls | {tin:,} in / {tout:,} out (~${usd:.4f})")
    return "\n".join(lines)

_NO_CACHE = ("my ", " my", "me ", " me", "i ", "i'm", "i've", "remember", "forget", "usual", "favorite", "order", "send", "book", "skill", "vault", "draft", "approve", "who is", "who am", "what do", "today", "now", "time", "date")

def _skip_cache(prompt: str) -> bool:
    t = f" {prompt.strip().lower()} "
    return any(k in t for k in _NO_CACHE)

def get_cached(db, prompt: str, ttl: int = 86400):
    if _skip_cache(prompt): return None
    h = hashlib.sha256(prompt.strip().lower().encode()).hexdigest()
    row = db.execute("SELECT answer, ts FROM reply_cache WHERE h=?", (h,)).fetchone()
    if row and (time.time() - row[1]) < ttl:
        return row[0]
    return None

def set_cached(db, prompt: str, answer: str):
    if _skip_cache(prompt): return
    if len(answer) < 10 or len(prompt) > 240: return
    h = hashlib.sha256(prompt.strip().lower().encode()).hexdigest()
    db.execute("INSERT OR REPLACE INTO reply_cache(h,answer,ts) VALUES(?,?,?)", (h, answer, time.time()))
    db.commit()
