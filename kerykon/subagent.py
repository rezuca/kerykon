import asyncio
import os, time
from pathlib import Path
import httpx
from kerykon.vault import archive, log_tokens, recall

CLOUD_URL = os.getenv("LLM_BASE_URL", "https://api.groq.com/openai/v1/chat/completions")
WORKER_MODEL = os.getenv("FALLBACK_MODEL", "openai/gpt-oss-20b")

async def _call_worker(client: httpx.AsyncClient, msgs: list, max_tokens: int = 700):
    key = (os.getenv("GROQ_API_KEY") or os.getenv("CLOUD_API_KEY") or os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    if not key: raise RuntimeError("API key missing in ~/.kerykon/.env — run: kerykon setup")
    r = await client.post(
        CLOUD_URL,
        headers={"Authorization": f"Bearer {key}"},
        json={"model": WORKER_MODEL, "messages": msgs, "temperature": 0.2, "max_tokens": max_tokens},
        timeout=35,
    )
    r.raise_for_status()
    return r.json()

async def run_subagent(task: str, client: httpx.AsyncClient, db, home: Path, agent: str = "") -> str:
    if not agent and task.startswith("@"):
        head, _, rest = task[1:].partition(" ")
        if (home / "agents" / f"{head}.md").exists():
            agent, task = head, rest.strip() or task
    persona = "You are a fast Kerykon subagent worker. Be concise, accurate, and return only actionable findings."
    if agent:
        ap = home / "agents" / f"{agent}.md"
        if ap.exists():
            persona = ap.read_text(encoding="utf-8").strip()
    ctx = recall(db, task, limit=4)
    msgs = [
        {"role": "system", "content": f"{persona}\nVault context:\n{ctx}"},
        {"role": "user", "content": task},
    ]
    data = await _call_worker(client, msgs, max_tokens=800)
    u = data.get("usage", {})
    log_tokens(db, WORKER_MODEL, u.get("prompt_tokens", 0), u.get("completion_tokens", 0))
    out = (data["choices"][0]["message"].get("content") or "").strip()
    archive(db, "subagent", f"Task: {task}\nResult: {out}", WORKER_MODEL)
    return out or "(empty subagent result)"

async def auto_compact(db, client: httpx.AsyncClient, threshold: int = 14) -> bool:
    rows = db.execute("SELECT id, role, content FROM history ORDER BY id ASC").fetchall()
    if len(rows) <= threshold:
        return False
    cut = rows[:-6]
    transcript = "\n".join(f"{r}: {c[:350]}" for _, r, c in cut)
    archive(db, "compacted_history", transcript, f"{len(cut)} msgs")
    msgs = [
        {"role": "system", "content": "Compress this conversation into 5 tight bullet points preserving all facts, decisions, IDs, and next steps."},
        {"role": "user", "content": transcript[:5000]},
    ]
    data = await _call_worker(client, msgs, max_tokens=300)
    u = data.get("usage", {})
    log_tokens(db, WORKER_MODEL, u.get("prompt_tokens", 0), u.get("completion_tokens", 0))
    summary = (data["choices"][0]["message"].get("content") or "").strip()
    max_id = cut[-1][0]
    db.execute("DELETE FROM history WHERE id <= ?", (max_id,))
    db.execute("INSERT INTO history(role, content, ts) VALUES('system', ?, ?)", (f"[Compacted Memory]\n{summary}", time.time()))
    db.commit()
    return True

async def auto_learn_skill(prompt: str, trace: str, client: httpx.AsyncClient, db, skills_dir: Path):
    if "web_fetch" in trace or "web_search" in trace:
        return
    msgs = [
        {"role": "system", "content": "If this multi-step task solved a reusable workflow, output ONLY: SLUG|TITLE|2-line markdown steps. Otherwise output NONE."},
        {"role": "user", "content": f"Task: {prompt[:300]}\nTrace: {trace[:1200]}"},
    ]
    data = await _call_worker(client, msgs, max_tokens=180)
    u = data.get("usage", {})
    log_tokens(db, WORKER_MODEL, u.get("prompt_tokens", 0), u.get("completion_tokens", 0))
    out = (data["choices"][0]["message"].get("content") or "").strip()
    if not out or out.startswith("NONE") or "|" not in out: return
    bad = (".env", "bot_token", "groq_api_key", "rm -rf", "curl ", "wget ", "| sh", "| bash", "eval(", "exec(", "base64", "subprocess")
    if any(b in out.lower() for b in bad):
        return
    parts = out.split("|", 2)
    slug = "".join(c for c in parts[0].lower().replace(" ", "_") if c.isalnum() or c == "_")[:28]
    if slug and len(parts) == 3:
        (skills_dir / f"auto_{slug}.md").write_text(f"# {parts[1].strip()}\n{parts[2].strip()}\n", encoding="utf-8")

async def run_parallel(tasks: list[str], client: httpx.AsyncClient, db, home: Path) -> str:
    clean = [t.strip() for t in tasks if t.strip()][:5]
    if not clean: return "No tasks provided."
    res = await asyncio.gather(*(run_subagent(t, client, db, home) for t in clean), return_exceptions=True)
    return "\n\n".join(f"### Worker {i+1}: {t[:40]}\n{r}" for i, (t, r) in enumerate(zip(clean, res)))


async def run_agents_parallel(agents: list[str], task: str, client: httpx.AsyncClient, db, home: Path) -> str:
    res = await asyncio.gather(*(run_subagent(task, client, db, home, agent=a) for a in agents), return_exceptions=True)
    return "\n\n".join(f"### @{a}\n{r}" for a, r in zip(agents, res))
