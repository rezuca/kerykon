"""Termux daemon, HTTPS share tunnel, and OpenClaw-style security audit."""
from __future__ import annotations
import os, shutil, signal, subprocess, sys
from pathlib import Path

HOME = Path.home() / ".kerykon"
PID_FILE = HOME / "gateway.pid"
LOG_FILE = HOME / "gateway.log"
ENV_FILE = HOME / ".env"

def daemon_cmd(args: list[str]) -> int:
    sub = args[0] if args else "status"
    HOME.mkdir(parents=True, exist_ok=True)
    if sub == "start":
        if PID_FILE.exists():
            pid = int(PID_FILE.read_text().strip() or 0)
            try:
                os.kill(pid, 0)
                print(f"Already running (PID {pid})")
                return 0
            except OSError:
                PID_FILE.unlink(missing_ok=True)
        if shutil.which("termux-wake-lock"):
            subprocess.run(["termux-wake-lock"], check=False)
        log = open(LOG_FILE, "a", encoding="utf-8")
        proc = subprocess.Popen(
            [sys.executable, "-m", "kerykon.cli", "gateway"],
            stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True,
        )
        PID_FILE.write_text(str(proc.pid))
        print(f"✓ Kerykon daemon started (PID {proc.pid}) -> {LOG_FILE}")
        return 0
    if sub == "stop":
        if not PID_FILE.exists():
            print("Not running.")
            return 0
        pid = int(PID_FILE.read_text().strip() or 0)
        try:
            os.kill(pid, signal.SIGTERM)
            print(f"✓ Stopped daemon (PID {pid})")
        except OSError:
            print("Process already exited.")
        PID_FILE.unlink(missing_ok=True)
        if shutil.which("termux-wake-unlock"):
            subprocess.run(["termux-wake-unlock"], check=False)
        return 0
    if sub == "logs":
        if LOG_FILE.exists():
            print("\n".join(LOG_FILE.read_text(errors="ignore").splitlines()[-40:]))
        else:
            print("No logs yet.")
        return 0
    if PID_FILE.exists():
        pid = int(PID_FILE.read_text().strip() or 0)
        try:
            os.kill(pid, 0)
            print(f"● Running (PID {pid}) · log: {LOG_FILE}")
            return 0
        except OSError:
            pass
    print("○ Stopped (run: kerykon daemon start)")
    return 0

def share_cmd(port: int = 18789) -> int:
    if shutil.which("cloudflared"):
        print(f"Starting Cloudflare tunnel -> http://127.0.0.1:{port}/ui")
        return subprocess.call(["cloudflared", "tunnel", "--url", f"http://127.0.0.1:{port}"])
    if shutil.which("tailscale"):
        print(f"Starting Tailscale funnel -> :{port}")
        return subprocess.call(["tailscale", "funnel", str(port)])
    if shutil.which("ssh"):
        print(f"Starting SSH tunnel via localhost.run -> :18789")
        return subprocess.call(["ssh", "-R", f"80:127.0.0.1:{port}", "nokey@localhost.run"])
    print("Install cloudflared or openssh: pkg install cloudflared")
    return 1

def security_audit(fix: bool = False) -> int:
    issues = 0
    if ENV_FILE.exists():
        mode = ENV_FILE.stat().st_mode & 0o777
        if mode != 0o600:
            issues += 1
            if fix:
                os.chmod(ENV_FILE, 0o600)
                print("✓ Fixed ~/.kerykon/.env permissions -> 600")
            else:
                print(f"! ~/.kerykon/.env mode is {oct(mode)} (run --fix to set 600)")
        else:
            print("✓ .env permissions: 600")
        txt = ENV_FILE.read_text(encoding="utf-8", errors="ignore")
        for key, label in [("KERYKON_PAIRING=1", "Pairing mode"), ("KERYKON_SAFE_MODE=1", "Safe mode")]:
            if key in txt:
                print(f"✓ {label}: enabled")
            else:
                issues += 1
                if fix:
                    txt = txt.rstrip() + f"\n{key}\n"
                    ENV_FILE.write_text(txt, encoding="utf-8")
                    print(f"✓ Enabled {label}")
                else:
                    print(f"! {label}: disabled (run --fix to enable)")
    else:
        print("! ~/.kerykon/.env missing (run: kerykon onboard)")
        issues += 1
    print(f"\nAudit complete: {0 if fix else issues} remaining issue(s).")
    return 0
