import sys, termios, tty
from pathlib import Path

C, G, D, R = "\033[36m", "\033[32m", "\033[90m", "\033[0m"
O = "\033[38;2;255;95;65m"
MASCOT = (
    "\033[38;2;255;105;75m    ██      ██\n"
    "\033[38;2;255;72;52m    ██████████\n"
    "\033[38;2;245;42;38m    ██  ██  ██\n"
    "\033[38;2;220;24;32m  ██████████████\n"
    "\033[38;2;185;16;28m    ██████████\n"
    "\033[38;2;145;10;22m    ██      ██\033[0m"
)
URLS = {
    "Groq (Recommended)": ("https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
    "OpenRouter": ("https://openrouter.ai/api/v1/chat/completions", "anthropic/claude-3.5-sonnet"),
    "Gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/chat/completions", "gemini-2.5-flash"),
    "OpenAI": ("https://api.openai.com/v1/chat/completions", "gpt-4o-mini"),
    "Ollama (Local)": ("http://127.0.0.1:11434/v1/chat/completions", "qwen2.5:7b"),
}

def _pick(title: str, opts: list[str]) -> int:
    idx = 0
    print(f"{C}◆{R}  {O}{title}{R}")
    if not sys.stdin.isatty():
        print(f"{D}│{R}  {G}●{R} {opts[0]}\n{D}│{R}")
        return 0
    fd = sys.stdin.fileno(); old = termios.tcgetattr(fd)
    try:
        while True:
            for i, o in enumerate(opts):
                print(f"{D}│{R}  {G + '●' + R if i == idx else D + '○' + R} {o}")
            tty.setraw(fd)
            ch = sys.stdin.read(1)
            if ch == "\x1b": ch += sys.stdin.read(2)
            termios.tcsetattr(fd, termios.TCSADRAIN, old)
            if ch in ("\r", "\n"): break
            if ch == "\x03": raise KeyboardInterrupt
            if ch == "\x1b[A": idx = (idx - 1) % len(opts)
            elif ch == "\x1b[B": idx = (idx + 1) % len(opts)
            sys.stdout.write(f"\033[{len(opts)}A")
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)
    print(f"{D}│{R}")
    return idx

def _ask(label: str) -> str:
    val = input(f"{C}◇{R}  {O}{label}{R}: ").strip()
    print(f"{D}│{R}")
    return val

def run_onboard() -> None:
    print(f"\n{MASCOT}  {C}KERYKON ONBOARD{R}\n{D}┌──────────────────────────────────────────────┐\n│ Security baseline:                           │\n│ - Pairing / allowlists for unknown chats     │\n│ - Safe mode & /rollback for file protection  │\n│ - Secrets stored locally in ~/.kerykon/.env  │\n└──────────────────────────────────────────────┘\n│{R}")
    if _pick("I understand this agent can run local tools", ["Yes, continue", "Exit"]) == 1:
        print(f"{D}└  Cancelled.{R}"); return
    mode = _pick("Onboarding mode", ["QuickStart (Recommended)", "Manual (Channels & Security)"])
    provs = list(URLS); pidx = _pick("Select AI Provider", provs)
    url, model = URLS[provs[pidx]]
    key = "" if "Ollama" in provs[pidx] else _ask("API Key")
    env = {"CLOUD_LLM_URL": f'"{url}"', "CLOUD_MODEL": f'"{model}"', "CLOUD_API_KEY": f'"{key}"'}
    if mode == 1:
        tg = _ask("Telegram Bot Token (optional)")
        dc = _ask("Discord Bot Token (optional)")
        if tg: env["BOT_TOKEN"] = f'"{tg}"'
        if dc: env["DISCORD_BOT_TOKEN"] = f'"{dc}"'
        if _pick("Enable Pairing Mode for unknown users?", ["Yes (Recommended)", "No"]) == 0:
            env["KERYKON_PAIRING"] = "1"
    home = Path.home() / ".kerykon"; home.mkdir(parents=True, exist_ok=True)
    ef = home / ".env"
    old = dict(l.split("=", 1) for l in ef.read_text(encoding="utf-8").splitlines() if "=" in l) if ef.exists() else {}
    old.update(env)
    ef.write_text("\n".join(f"{k}={v}" for k, v in old.items()) + "\n", encoding="utf-8")
    print(f"{G}└  Saved {ef} — Run: kerykon gateway{R}")
