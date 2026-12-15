import json, os, secrets
from kerykon.core import HOME

PAIR_FILE = HOME / "paired.json"

def _load() -> dict:
    if PAIR_FILE.exists():
        try: return json.loads(PAIR_FILE.read_text(encoding="utf-8"))
        except Exception: pass
    return {"approved": [], "pending": {}}

def _save(d: dict) -> None:
    PAIR_FILE.write_text(json.dumps(d, indent=2), encoding="utf-8")

def check_pairing(channel: str, user_id: str) -> str | None:
    if os.getenv("KERYKON_PAIRING", "").strip() != "1":
        return None
    key = f"{channel}:{user_id}"
    d = _load()
    if key in d["approved"]:
        return None
    for code, target in d["pending"].items():
        if target == key:
            return f"Pairing required. Ask owner to run: kerykon pair {code}"
    code = secrets.token_hex(3).upper()
    d["pending"][code] = key
    _save(d)
    return f"Pairing required. Ask owner to run: kerykon pair {code}"

def approve_pair(code: str) -> str | None:
    d = _load()
    target = d["pending"].pop(code.strip().upper(), None)
    if not target:
        return None
    if target not in d["approved"]:
        d["approved"].append(target)
    _save(d)
    return target

def safe_mode() -> bool:
    return os.getenv("KERYKON_SAFE_MODE", "").strip() == "1"

import shutil
def sandbox_cmd(cmd: str) -> str:
    if safe_mode() and shutil.which("bwrap"):
        return f"bwrap --ro-bind / / --dev /dev --proc /proc --tmpfs /tmp --unshare-all sh -c {cmd!r}"
    return cmd
