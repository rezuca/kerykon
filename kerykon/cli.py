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
    if cmd == "discord":
        from kerykon.discord_bot import run_discord_bot
        asyncio.run(run_discord_bot()); return
    if cmd == "skill":
        from kerykon.core import SKILLS
        SKILLS.mkdir(parents=True, exist_ok=True)
        sub = sys.argv[2] if len(sys.argv) > 2 else "list"
        if sub == "list":
            for p in sorted(SKILLS.glob("*.md")): print(p.stem)
        elif sub == "add" and len(sys.argv) >= 5:
            (SKILLS / f"{sys.argv[3]}.md").write_text(sys.argv[4] + "\n", encoding="utf-8")
            print(f"Saved skill: {sys.argv[3]}")
        elif sub == "import" and len(sys.argv) >= 5:
            import httpx
            txt = httpx.get(sys.argv[4], follow_redirects=True, timeout=20).raise_for_status().text
            (SKILLS / f"{sys.argv[3]}.md").write_text(txt, encoding="utf-8")
            print(f"Imported skill: {sys.argv[3]}")
        elif sub == "search" and len(sys.argv) >= 4:
            import httpx
            q = "+".join(sys.argv[3:])
            items = httpx.get(f"https://api.github.com/search/repositories?q={q}+skill+md&per_page=5", headers={"User-Agent": "kerykon"}, timeout=15).json().get("items", [])
            for it in items: print(f"{it['full_name']} — {(it.get('description') or '')[:60]}\n  {it['html_url']}")
        elif sub == "rm" and len(sys.argv) >= 4:
            (SKILLS / f"{sys.argv[3]}.md").unlink(missing_ok=True)
            print(f"Removed skill: {sys.argv[3]}")
        else:
            print("Usage: kerykon skill [list | add <name> <text> | import <name> <url> | rm <name>]")
        return
    if cmd == "slack":
        from kerykon.slack_bot import run_slack_bot
        asyncio.run(run_slack_bot()); return
    if cmd == "pair" and len(sys.argv) >= 3:
        from kerykon.security import approve_pair
        res = approve_pair(sys.argv[2])
        print(f"Approved: {res}" if res else "Invalid or expired pairing code"); return
    if cmd == "gateway":
        from kerykon.gateway import run_gateway
        asyncio.run(run_gateway()); return
    if cmd == "bot":
        from kerykon.bot import run_bot
        asyncio.run(run_bot()); return
    from kerykon.core import main as agent_main
    asyncio.run(agent_main())
