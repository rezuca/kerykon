from __future__ import annotations
import hashlib, json, os, re, subprocess, sys, traceback
from pathlib import Path

HOME = Path.home() / ".kerykon"
CRASH_LOG = HOME / "crash.log"
HEAL_STATE = HOME / "heal_state.json"

def record_crash(exc: BaseException, context: str = "") -> dict:
    HOME.mkdir(parents=True, exist_ok=True)
    tb = "".join(traceback.format_exception(type(exc), exc, exc.__traceback__))
    sig = hashlib.sha256(f"{type(exc).__name__}:{exc}".encode()).hexdigest()[:12]
    entry = {"sig": sig, "type": type(exc).__name__, "msg": str(exc), "context": context, "traceback": tb}
    CRASH_LOG.write_text(json.dumps(entry, indent=2), encoding="utf-8")
    return entry

def _find_target_file(tb: str, repo_root: Path) -> Path | None:
    matches = re.findall(r'File "([^"]+kerykon[^"]*\.py)", line (\d+)', tb)
    for filepath, _ in reversed(matches):
        p = Path(filepath)
        if p.exists() and "tests" not in p.parts:
            return p
        rel = repo_root / "kerykon" / p.name
        if rel.exists():
            return rel
    return None

def _run_tests(repo_root: Path) -> tuple[bool, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(repo_root)
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
        cwd=str(repo_root), env=env, capture_output=True, text=True, timeout=60
    )
    return proc.returncode == 0, (proc.stdout + "\n" + proc.stderr).strip()

def attempt_heal(llm_fn, repo_root: Path | None = None, max_attempts: int = 2) -> str:
    from kerykon.tools import _save_ckpt, rollback_last
    repo = repo_root or Path(__file__).resolve().parent.parent
    if not CRASH_LOG.exists():
        return "No crash recorded in ~/.kerykon/crash.log — system is healthy."

    crash = json.loads(CRASH_LOG.read_text(encoding="utf-8"))
    sig = crash.get("sig", "unknown")
    state = json.loads(HEAL_STATE.read_text()) if HEAL_STATE.exists() else {}
    if state.get(sig, 0) >= max_attempts:
        return f"Heal loop guard: already tried {max_attempts}x for error {sig}. Manual check needed."

    target = _find_target_file(crash.get("traceback", ""), repo)
    if not target or not target.exists():
        return f"Could not locate local source file from traceback ({sig})."

    original = target.read_text(encoding="utf-8")
    _save_ckpt(HOME, target)

    for attempt in range(1, max_attempts + 1):
        state[sig] = state.get(sig, 0) + 1
        HEAL_STATE.write_text(json.dumps(state, indent=2), encoding="utf-8")

        prompt = (
            "You are Kerykon's self-healing engine. Fix the Python bug shown in the traceback.\n"
            "Return ONLY a JSON object with keys \"old\" (exact substring from the file) and \"new\" (replacement).\n\n"
            f"TRACEBACK:\n{crash['traceback'][-2500:]}\n\n"
            f"FILE ({target.name}):\n{original[:12000]}"
        )
        raw = llm_fn(prompt)
        m = re.search(r"\{[\s\S]*\}", raw)
        if not m:
            continue
        try:
            patch = json.loads(m.group(0))
            old, new = patch["old"], patch["new"]
        except Exception:
            continue

        if old not in original or old == new:
            continue

        patched = original.replace(old, new, 1)
        target.write_text(patched, encoding="utf-8")
        try:
            py_compile.compile(str(target), doraise=True)
        except Exception:
            target.write_text(original, encoding="utf-8")
            continue

        ok, out = _run_tests(repo)
        if ok:
            CRASH_LOG.unlink(missing_ok=True)
            return f"Healed {target.name} on attempt {attempt} (checkpoint saved, all unit tests passed)."
        else:
            rollback_last(HOME)
            target.write_text(original, encoding="utf-8")

    return f"Self-heal reverted changes after {max_attempts} failed attempts for {target.name}."
