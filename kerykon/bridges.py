import asyncio, json, os, shutil, sqlite3, subprocess, sys
from pathlib import Path
import httpx
from kerykon.core import ask
from kerykon.security import check_pairing

async def run_signal() -> None:
    phone = os.getenv("SIGNAL_PHONE", "").strip()
    if not phone or not shutil.which("signal-cli"):
        raise RuntimeError("Requires signal-cli installed and SIGNAL_PHONE set in ~/.kerykon/.env")
    async with httpx.AsyncClient() as client:
        print(f"Signal bridge active for {phone}", flush=True)
        while True:
            raw = subprocess.run(["signal-cli", "-u", phone, "-o", "json", "receive", "-t", "3"], capture_output=True, text=True).stdout
            for line in raw.splitlines():
                try:
                    env = json.loads(line).get("envelope") or {}
                    txt = (env.get("dataMessage") or {}).get("message", "").strip()
                    src = env.get("sourceNumber") or env.get("source")
                    if not txt or not src: continue
                    gate = check_pairing("signal", src)
                    out = gate or (await ask(txt, client=client))[0]
                    subprocess.run(["signal-cli", "-u", phone, "send", "-m", out[:3500], src], check=False)
                except Exception: pass
            await asyncio.sleep(2)

async def run_imessage() -> None:
    if sys.platform != "darwin":
        raise RuntimeError("iMessage bridge only runs on macOS")
    dbp = Path.home() / "Library/Messages/chat.db"
    if not dbp.exists():
        raise RuntimeError("chat.db not found (grant Full Disk Access to terminal)")
    con = sqlite3.connect(f"file:{dbp}?mode=ro", uri=True)
    last_id = con.execute("SELECT COALESCE(MAX(ROWID), 0) FROM message").fetchone()[0]
    async with httpx.AsyncClient() as client:
        print("iMessage bridge active (macOS)", flush=True)
        while True:
            rows = con.execute("SELECT m.ROWID, m.text, h.id FROM message m JOIN handle h ON m.handle_id=h.ROWID WHERE m.ROWID>? AND m.is_from_me=0 AND m.text IS NOT NULL", (last_id,)).fetchall()
            for rid, txt, sender in rows:
                last_id = max(last_id, rid)
                gate = check_pairing("imessage", sender)
                out = gate or (await ask(txt.strip(), client=client))[0]
                sc = f'tell application "Messages" to send {json.dumps(out[:3500])} to buddy {json.dumps(sender)}'
                subprocess.run(["osascript", "-e", sc], check=False)
            await asyncio.sleep(3)
