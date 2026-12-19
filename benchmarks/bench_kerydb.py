#!/usr/bin/env python3
"""Reproducible benchmark: KeryDB vs SQLite (WAL + FTS5)."""
from __future__ import annotations

import os
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from kerykon.kerydb import KeryDB  # noqa: E402


def bench_kery(path: str, multi_process: bool, n_docs: int, n_cache: int, n_search: int, n_pk: int):
    db = KeryDB(
        path,
        passphrase="bench-key",
        cipher="auto",
        sync_wal=False,
        multi_process=multi_process,
        compact_every=2000,
    )
    with db.transaction():
        for i in range(n_docs):
            db.put_doc(
                "memory",
                f"Memory entry {i} about Kerykon agent Termux skill routing and caching",
                title=f"mem_{i}",
                tags=["agent"],
            )
        for i in range(100):
            db.cache_set(f"prompt number {i}", f"cached reply {i}", ttl=3600)
        db.sql("CREATE TABLE kv_sql (id INT PRIMARY KEY, val TEXT)")
        for i in range(500):
            db.sql("INSERT INTO kv_sql VALUES (?, ?)", (i, f"row_{i}"))
    db.compact()

    t0 = time.perf_counter()
    for i in range(n_cache):
        db.cache_get(f"prompt number {i % 100}")
    cache_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    for _ in range(n_search):
        db.search("Kerykon Termux skill routing", namespace="memory", limit=8)
    bm25_ms = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    for i in range(n_pk):
        db.sql("SELECT val FROM kv_sql WHERE id = ?", (i % 500,))
    pk_ms = (time.perf_counter() - t0) * 1000

    kb = db.stats()["total_bytes"] / 1024.0
    cipher = db.cipher_name
    db.close()
    return kb, cache_ms, bm25_ms, pk_ms, cipher


def main(n_docs: int = 500, n_cache: int = 2000, n_search: int = 200, n_pk: int = 1000) -> None:
    with tempfile.TemporaryDirectory() as td:
        fk, fc, fb, fp, cipher = bench_kery(os.path.join(td, "fast.kdb"), False, n_docs, n_cache, n_search, n_pk)
        mk, mc, mb, mp, _ = bench_kery(os.path.join(td, "mp.kdb"), True, n_docs, n_cache, n_search, n_pk)

        sp = os.path.join(td, "s.sqlite")
        sq = sqlite3.connect(sp)
        sq.execute("PRAGMA journal_mode=WAL;")
        sq.execute("PRAGMA synchronous=OFF;")
        sq.execute("CREATE VIRTUAL TABLE mem_fts USING fts5(title, body, tags);")
        sq.execute("CREATE TABLE reply_cache (k TEXT PRIMARY KEY, v TEXT, exp REAL);")
        sq.execute("CREATE TABLE kv_sql (id INTEGER PRIMARY KEY, val TEXT);")
        with sq:
            sq.executemany(
                "INSERT INTO mem_fts VALUES (?, ?, ?)",
                [(f"mem_{i}", f"Memory entry {i} about Kerykon agent Termux skill routing and caching", "agent") for i in range(n_docs)],
            )
            sq.executemany(
                "INSERT INTO reply_cache VALUES (?, ?, ?)",
                [(f"prompt number {i}", f"cached reply {i}", time.time() + 3600) for i in range(100)],
            )
            sq.executemany("INSERT INTO kv_sql VALUES (?, ?)", [(i, f"row_{i}") for i in range(500)])
        sq.execute("PRAGMA wal_checkpoint(TRUNCATE);")

        t0 = time.perf_counter()
        for i in range(n_cache):
            sq.execute("SELECT v FROM reply_cache WHERE k = ?", (f"prompt number {i % 100}",)).fetchone()
        sc = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        for _ in range(n_search):
            sq.execute(
                "SELECT title, body FROM mem_fts WHERE mem_fts MATCH ? ORDER BY bm25(mem_fts) LIMIT 8",
                ("Kerykon Termux skill routing",),
            ).fetchall()
        sb = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        for i in range(n_pk):
            sq.execute("SELECT val FROM kv_sql WHERE id = ?", (i % 500,)).fetchone()
        sp_ms = (time.perf_counter() - t0) * 1000
        sq.close()
        sk = sum(os.path.getsize(p) for p in (sp, sp + "-wal", sp + "-shm") if os.path.exists(p)) / 1024.0

    print(f"Python {sys.version.split()[0]} | OS: {os.uname().sysname} {os.uname().machine} | Cipher: {cipher}")
    print(f"Docs: {n_docs} | Cache reads: {n_cache} | Searches: {n_search} | PK queries: {n_pk}\n")
    print("| Metric | KeryDB (fast) | KeryDB (MP) | SQLite WAL+FTS5 |")
    print("| --- | ---: | ---: | ---: |")
    print(f"| Disk size | {fk:.1f} KB | {mk:.1f} KB | {sk:.1f} KB |")
    print(f"| Cache reads ({n_cache}) | {fc:.2f} ms | {mc:.2f} ms | {sc:.2f} ms |")
    print(f"| BM25 search ({n_search}) | {fb:.2f} ms | {mb:.2f} ms | {sb:.2f} ms |")
    print(f"| SQL PK query ({n_pk}) | {fp:.2f} ms | {mp:.2f} ms | {sp_ms:.2f} ms |")


if __name__ == "__main__":
    main()
