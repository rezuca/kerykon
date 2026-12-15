import sys as _sys
from kerykon.heal import record_crash, attempt_heal
_orig_excepthook = _sys.excepthook
def _kerykon_excepthook(exc_type, exc, tb):
    if not issubclass(exc_type, KeyboardInterrupt):
        entry = record_crash(exc, context='uncaught')
        print(f'\nCrash logged ({entry["sig"]}). Run kerykon and type /heal to auto-fix.')
    _orig_excepthook(exc_type, exc, tb)
_sys.excepthook = _kerykon_excepthook
import asyncio, os, sys
from pathlib import Path
from kerykon.setup_wizard import ENV_FILE, HOME, run_setup

def load_env():
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"'))

def doctor():
    print(f"Kerykon Doctor (Python {sys.version.split()[0]})")
    print(f"- Config: {'OK' if ENV_FILE.exists() else 'Missing (run kerykon setup)'}")
    print(f"- Cloud Key: {'Set' if os.getenv('CLOUD_API_KEY') else 'Missing'}")
    print(f"- Model: {os.getenv('CLOUD_MODEL', 'default')}")
    print(f"- Telegram Account: {'Configured' if os.getenv('TG_API_ID') else 'Demo'}")
    print(f"- WhatsApp Bridge: {os.getenv('SOCIAL_WEBHOOK_URL', 'Demo')}")
    print(f"- Control Bot: {'Configured' if os.getenv('BOT_TOKEN') else 'Not set'}")
    skills = list((HOME / "skills").glob("*.md")) if (HOME / "skills").exists() else []
    print(f"- Skills loaded: {len(skills)}")

def _install_clean_errors():
    import threading
    def _hook(etype, value, tb):
        if issubclass(etype, KeyboardInterrupt):
            print("\nStopped.")
            return
        try:
            from kerykon.core import _friendly_err
            msg = _friendly_err(value)
        except Exception:
            msg = str(value) or etype.__name__
        print(f"\nError: {msg}")
    sys.excepthook = _hook
    threading.excepthook = lambda a: _hook(a.exc_type, a.exc_value, a.exc_traceback)

def main():
    _install_clean_errors()
    try:
        _main()
    except (KeyboardInterrupt, asyncio.CancelledError):
        print("\nStopped.")
    except Exception as e:
        try:
            from kerykon.core import _friendly_err
            msg = _friendly_err(e)
        except Exception:
            msg = f"{type(e).__name__}: {e}"
        print(f"\n\033[38;2;255;110;180mError:\033[0m {msg}")
        sys.exit(1)

def _main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "setup": run_setup(); return
    load_env()
    if cmd == "doctor": doctor(); return
    if cmd == "mcp":
        from kerykon.mcp_server import run_mcp
        run_mcp(); return
    if cmd == "gateway":
        from kerykon.gateway import run_gateway
        asyncio.run(run_gateway()); return
    if cmd == "bot":
        from kerykon.bot import run_bot
        asyncio.run(run_bot()); return
    from kerykon.core import main as agent_main
    asyncio.run(agent_main())
