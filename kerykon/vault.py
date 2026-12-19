"""
kerykon/vault.py — Drop-in KeryDB-backed memory, BM25 recall, SQLite-compatible execute() shim,
token log, and 0-token reply cache.

Wraps KeryDB cleanly so existing Kerykon modules (core.py, subagent.py, tools.py,
tools_extra.py, gateway.py) keep calling db.execute(...), .fetchone(), .fetchall(),
.description, .rowcount, and db.commit() with zero edits.
"""

from __future__ import annotations

import hashlib
import os
import re
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

from kerykon.kerydb import KeryDB

PERSONALITIES = {
    "default": "Sharp, fast, direct personal AI agent. No fluff.",
    "concise": "Ultra-brief bullet answers only. Maximum signal.",
    "coder": "Senior engineer. Clean code, exact commands, zero filler.",
    "marketer": "Punchy copywriter focused on hooks, clarity, and conversion.",
    "coach": "Practical, disciplined strategist. Actionable next steps.",
}

_SKIP_CACHE_RE = re.compile(
    r"\b(email|emails|gmail|inbox|unread|mail|today|now|latest|current|live|"
    r"weather|time|date|news|price|send|reply|delete|remove|run|exec|git|status|my|me|mine|usual|favorite|favourite|remember|recall|order|call|sms|text)\b",
    re.I,
)

_INSERT_RE = re.compile(
    r"^\s*INSERT\s+INTO\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(([^)]+)\)\s*VALUES\s*\((.+)\)\s*;?\s*$",
    re.I | re.S,
)

_TABLE_COLS: Dict[str, List[str]] = {
    "history": ["id", "role", "content", "ts"],
    "facts": ["id", "key", "value", "tag", "importance", "ts"],
    "drafts": ["id", "platform", "recipient", "body", "status", "ts"],
    "routines": ["id", "name", "prompt", "interval_sec", "next_run", "status", "ts"],
    "token_usage": ["id", "model", "tin", "tout", "ts"],
}


def _norm_key(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").strip().lower())


def _cache_key(prompt: str) -> str:
    return "rc:" + hashlib.sha256(_norm_key(prompt).encode("utf-8")).hexdigest()[:24]


class _CompatCursor:
    def __init__(
        self,
        rows: List[Tuple[Any, ...]],
        description: Optional[List[Tuple[str, None, None, None, None, None, None]]] = None,
        rowcount: int = 0,
        lastrowid: int = 0,
    ) -> None:
        self._rows = list(rows)
        self._idx = 0
        self.description = description or []
        self.rowcount = rowcount
        self.lastrowid = lastrowid

    def fetchall(self) -> List[Tuple[Any, ...]]:
        out = self._rows[self._idx :]
        self._idx = len(self._rows)
        return out

    def fetchone(self) -> Optional[Tuple[Any, ...]]:
        if self._idx >= len(self._rows):
            return None
        row = self._rows[self._idx]
        self._idx += 1
        return row

    def fetchmany(self, size: int = 1) -> List[Tuple[Any, ...]]:
        out = self._rows[self._idx : self._idx + max(0, int(size))]
        self._idx += len(out)
        return out

    def __iter__(self):
        return iter(self.fetchall())


def _extract_select_cols(query: str) -> List[Tuple[str, None, None, None, None, None, None]]:
    m = re.match(r"^\s*SELECT\s+(.*?)\s+FROM\s+([A-Za-z_][A-Za-z0-9_]*)", query, re.I | re.S)
    if not m:
        return []
    cols_raw = m.group(1).strip()
    table = m.group(2).strip().lower()
    if cols_raw == "*":
        return [(c, None, None, None, None, None, None) for c in _TABLE_COLS.get(table, [])]
    names: List[Tuple[str, None, None, None, None, None, None]] = []
    for part in cols_raw.split(","):
        p = part.strip()
        alias_m = re.search(r"\bAS\s+([A-Za-z_][A-Za-z0-9_]*)\s*$", p, re.I)
        name = alias_m.group(1) if alias_m else p.split(".")[-1].strip()
        names.append((name, None, None, None, None, None, None))
    return names


class _KeryDBCompat:
    """Thin SQLite-compatible adapter over KeryDB."""

    def __init__(self, db: KeryDB) -> None:
        self._db = db

    def __getattr__(self, name: str) -> Any:
        return getattr(self._db, name)

    def _next_id(self, table: str) -> int:
        key = f"seq:{table.lower()}"
        seq = int(self._db.kv_get(key, 0) or 0) + 1
        self._db.kv_set(key, seq)
        return seq

    def _rewrite_insert(self, query: str, params: Tuple[Any, ...]) -> Tuple[str, Tuple[Any, ...], int]:
        m = _INSERT_RE.match(query)
        if not m:
            return query, params, 0
        table, cols_str, vals_str = m.group(1), m.group(2), m.group(3)
        cols = [c.strip() for c in cols_str.split(",")]
        t_low = table.lower()
        new_id = 0
        if "id" not in [c.lower() for c in cols] and t_low in _TABLE_COLS:
            new_id = self._next_id(t_low)
            cols = ["id"] + cols
            vals_str = "?, " + vals_str
            params = (new_id,) + params
        # Supply default ts when omitted for known tables
        if "ts" in _TABLE_COLS.get(t_low, []) and "ts" not in [c.lower() for c in cols]:
            cols.append("ts")
            vals_str = vals_str + ", ?"
            params = params + (time.time(),)
        # Supply default status='pending' for drafts when omitted
        if t_low == "drafts" and "status" not in [c.lower() for c in cols]:
            cols.append("status")
            vals_str = vals_str + ", ?"
            params = params + ("pending",)
        rebuilt = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({vals_str})"
        return rebuilt, params, new_id

    def execute(self, query: str, params: Sequence[Any] = ()) -> _CompatCursor:
        q = (query or "").strip()
        if not q or q.upper().startswith("PRAGMA"):
            return _CompatCursor([])

        p = tuple(params) if params is not None else ()
        q_up = q.upper()

        if q_up.startswith("INSERT"):
            q, p, new_id = self._rewrite_insert(q, p)
            self._db.sql(q, p)
            return _CompatCursor([], rowcount=1, lastrowid=new_id)

        if q_up.startswith(("SELECT", "WITH")):
            desc = _extract_select_cols(q)
            rows = self._db.sql(q, p)
            return _CompatCursor(rows, description=desc, rowcount=len(rows))

        rows = self._db.sql(q, p)
        return _CompatCursor(rows, rowcount=len(rows) if rows else 0)

    def executemany(self, query: str, seq_of_params: Iterable[Sequence[Any]]) -> _CompatCursor:
        count = 0
        for row_params in seq_of_params:
            self.execute(query, row_params)
            count += 1
        return _CompatCursor([], rowcount=count)

    def cursor(self) -> "_KeryDBCompat":
        return self

    def commit(self) -> None:
        pass

    def close(self) -> None:
        self._db.close()


def init_vault(home: Path) -> _KeryDBCompat:
    home = Path(home)
    home.mkdir(parents=True, exist_ok=True)

    for fname, default in [
        ("SOUL.md", "# Kerykon Soul\nDirect, fast, honest. Never send external messages without user approval.\n"),
        ("USER.md", "# User Profile\n"),
        ("MEMORY.md", "# Kerykon Memory\n"),
    ]:
        p = home / fname
        if not p.exists():
            p.write_text(default, encoding="utf-8")

    db_path = home / "kerykon.kdb"
    passphrase = os.getenv("KERYDB_PASSPHRASE", "").strip() or None
    raw_db = KeryDB(str(db_path), passphrase=passphrase, multi_process=True)
    db = _KeryDBCompat(raw_db)

    raw_db.sql(
        """
        CREATE TABLE IF NOT EXISTS history (
            id INTEGER PRIMARY KEY,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            ts REAL
        )
        """
    )
    raw_db.sql(
        """
        CREATE TABLE IF NOT EXISTS facts (
            id INTEGER PRIMARY KEY,
            key TEXT NOT NULL,
            value TEXT NOT NULL,
            tag TEXT,
            importance INTEGER,
            ts REAL
        )
        """
    )
    raw_db.sql(
        """
        CREATE TABLE IF NOT EXISTS drafts (
            id INTEGER PRIMARY KEY,
            platform TEXT,
            recipient TEXT,
            body TEXT,
            status TEXT,
            ts REAL
        )
        """
    )
    raw_db.sql(
        """
        CREATE TABLE IF NOT EXISTS routines (
            id INTEGER PRIMARY KEY,
            name TEXT,
            prompt TEXT,
            interval_sec INTEGER,
            next_run REAL,
            status TEXT,
            ts REAL
        )
        """
    )
    raw_db.sql(
        """
        CREATE TABLE IF NOT EXISTS token_usage (
            id INTEGER PRIMARY KEY,
            model TEXT NOT NULL,
            tin INTEGER NOT NULL,
            tout INTEGER NOT NULL,
            ts REAL NOT NULL
        )
        """
    )

    legacy_sqlite = home / "kerykon.db"
    if legacy_sqlite.exists() and not raw_db.kv_get("sqlite_migrated"):
        try:
            summary = raw_db.migrate_from_sqlite(str(legacy_sqlite))
            raw_db.kv_set("sqlite_migrated", {"ts": time.time(), "summary": summary})
        except Exception as exc:
            raw_db.kv_set("sqlite_migrate_error", str(exc))

    return db


def _sync_memory_md(db: _KeryDBCompat, home: Path) -> None:
    home = Path(home)
    try:
        docs = db.list_docs(namespace="memory", limit=200)
        docs.sort(
            key=lambda d: (
                -int((d.get("meta") or {}).get("importance", 3)),
                -float(d.get("updated_at", 0.0) or 0.0),
            )
        )
        lines: List[str] = ["# Kerykon Memory", ""]
        for d in docs:
            title = (d.get("title") or "").strip()
            body = (d.get("text") or "").strip()
            tags = d.get("tags") or []
            tag_str = f" [{', '.join(tags)}]" if tags else ""
            if title:
                lines.append(f"- **{title}**{tag_str}: {body}")
            elif body:
                lines.append(f"- {body}")
        (home / "MEMORY.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    except Exception:
        pass


def archive(db: _KeryDBCompat, kind: str, content: str, meta: str = "") -> str:
    text = (content or "").strip()
    if not text:
        return ""
    return db.put_doc(
        "archive",
        text,
        title=(kind or "note").strip(),
        tags=[(kind or "note").strip().lower()],
        meta={"meta": meta, "kind": kind},
    )


def remember(
    db: _KeryDBCompat,
    home: Path,
    key: str,
    value: str,
    tag: str = "general",
    importance: int = 3,
) -> str:
    clean_key = (key or "").strip()
    clean_val = (value or "").strip()
    doc_id = f"mem:{_norm_key(clean_key)[:80]}" if clean_key else None
    saved = db.put_doc(
        "memory",
        clean_val,
        doc_id=doc_id,
        title=clean_key,
        tags=[(tag or "general").strip().lower()],
        meta={"importance": int(importance), "tag": tag, "key": clean_key},
    )
    try:
        db.execute(
            "INSERT INTO facts (key, value, tag, importance) VALUES (?, ?, ?, ?)",
            (clean_key, clean_val, tag, int(importance)),
        )
    except Exception:
        pass
    _sync_memory_md(db, home)
    return saved


def save_entity(db: _KeryDBCompat, name: str, kind: str, details: str) -> str:
    clean_name = (name or "").strip()
    clean_kind = (kind or "entity").strip().lower()
    doc_id = f"ent:{_norm_key(clean_name)[:80]}" if clean_name else None
    return db.put_doc(
        "entities",
        (details or "").strip(),
        doc_id=doc_id,
        title=clean_name,
        tags=[clean_kind],
        meta={"kind": clean_kind, "name": clean_name},
    )


def forget(db: _KeryDBCompat, home: Path, query: str) -> int:
    q = (query or "").strip()
    if not q:
        return 0
    hits = db.search(q, limit=25)
    removed = 0
    q_low = q.lower()
    for hit in hits:
        doc_id = hit.get("id") or hit.get("doc_id")
        if not doc_id:
            continue
        hay = f"{hit.get('title', '')} {hit.get('text', '')}".lower()
        if q_low in hay or float(hit.get("score", 0.0) or 0.0) > 0.25:
            if db.delete_doc(doc_id):
                removed += 1
    if removed:
        _sync_memory_md(db, home)
    return removed


def recall(db: _KeryDBCompat, query: str, limit: int = 6) -> str:
    q = (query or "").strip()
    if not q:
        return ""
    hits = db.search(q, limit=max(1, int(limit)))
    if not hits:
        return "No matching memories found."
    lines: List[str] = []
    for h in hits:
        ns = h.get("namespace", "memory")
        title = (h.get("title") or "").strip()
        text = (h.get("text") or "").strip().replace("\n", " ")
        if len(text) > 220:
            text = text[:219] + "…"
        label = f"[{ns}] {title}: " if title else f"[{ns}] "
        lines.append(f"- {label}{text}")
    return "\n".join(lines)


def vault_stats(db: _KeryDBCompat, home: Path) -> Dict[str, Any]:
    s = db.stats()
    n_mem = len(db.list_docs(namespace="memory", limit=5000))
    n_ent = len(db.list_docs(namespace="entities", limit=5000))
    n_arc = len(db.list_docs(namespace="archive", limit=5000))
    total = int(s.get("docs", n_mem + n_ent + n_arc))
    return {
        "engine": "kerydb",
        "memories": n_mem,
        "entities": n_ent,
        "archive": n_arc,
        "docs": total,
        "cache": int(s.get("cache_entries", s.get("cache", 0))),
        "total": total,
        "encrypted": bool(getattr(db, "encrypted", False)),
        "path": str(Path(home) / "kerykon.kdb"),
    }


def get_soul(home: Path, mode: str = "default") -> str:
    home = Path(home)
    parts: List[str] = []
    for fname in ("SOUL.md", "USER.md", "MEMORY.md"):
        p = home / fname
        if p.exists():
            try:
                content = p.read_text(encoding="utf-8", errors="ignore").strip()
                if content:
                    parts.append(content)
            except OSError:
                continue
    persona = PERSONALITIES.get(mode, PERSONALITIES["default"])
    parts.append(f"Personality ({mode}): {persona}")
    return "\n\n".join(parts)


def log_tokens(db: _KeryDBCompat, model: str, tin: int, tout: int) -> None:
    try:
        db.execute(
            "INSERT INTO token_usage (model, tin, tout) VALUES (?, ?, ?)",
            (str(model or "unknown"), int(tin or 0), int(tout or 0)),
        )
    except Exception:
        pass


def cost_report(db: _KeryDBCompat) -> str:
    try:
        rows = db.execute(
            "SELECT model, COUNT(*), SUM(tin), SUM(tout) FROM token_usage GROUP BY model"
        ).fetchall()
    except Exception as exc:
        return f"Token report unavailable: {exc}"
    if not rows:
        return "No token usage recorded yet."
    lines = ["Token usage (KeryDB):"]
    grand_in = 0
    grand_out = 0
    for model, calls, s_in, s_out in rows:
        ti = int(s_in or 0)
        to = int(s_out or 0)
        grand_in += ti
        grand_out += to
        lines.append(f"- {model}: {calls} calls · {ti} in / {to} out ({ti + to} total)")
    lines.append(f"Total: {grand_in} in / {grand_out} out ({grand_in + grand_out} tokens)")
    return "\n".join(lines)


def _skip_cache(prompt: str) -> bool:
    p = (prompt or "").strip()
    if not p or p.startswith("/") or len(p) > 320:
        return True
    return bool(_SKIP_CACHE_RE.search(p))


def get_cached(db: _KeryDBCompat, prompt: str, ttl: int = 86400) -> Optional[str]:
    if _skip_cache(prompt):
        return None
    if hasattr(db, "cache_get"):
        hit = db.cache_get(_cache_key(prompt))
        return hit if isinstance(hit, str) else None
    try:
        row = db.execute("SELECT answer, ts FROM reply_cache_compat WHERE k=?", (_cache_key(prompt),)).fetchone()
        return row[0] if row and (time.time() - row[1]) < ttl else None
    except Exception:
        return None


def set_cached(db: _KeryDBCompat, prompt: str, answer: str) -> None:
    if _skip_cache(prompt) or not answer:
        return
    if hasattr(db, "cache_set"):
        db.cache_set(_cache_key(prompt), str(answer), ttl=86400)
        return
    try:
        db.execute("CREATE TABLE IF NOT EXISTS reply_cache_compat(k TEXT PRIMARY KEY, answer TEXT, ts REAL)")
        db.execute("INSERT OR REPLACE INTO reply_cache_compat(k, answer, ts) VALUES(?, ?, ?)", (_cache_key(prompt), str(answer), time.time()))
        db.commit()
    except Exception:
        pass