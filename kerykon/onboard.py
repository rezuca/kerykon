"""Simple, friendly onboarding wizard for Kerykon."""
from __future__ import annotations

import os
import secrets
import shutil
import sys
import textwrap
import time
from pathlib import Path

ENV_PATH = Path.home() / ".kerykon" / ".env"

# Exact blue-indigo -> violet -> magenta-purple gradient from Kerykon banner
GRADIENT = [
    "\033[38;2;59;68;255m",
    "\033[38;2;96;76;255m",
    "\033[38;2;130;86;255m",
    "\033[38;2;164;98;255m",
    "\033[38;2;196;112;255m",
    "\033[38;2;226;128;255m",
]

MASCOT = [
    "  ██      ██  ",
    "  ██████████  ",
    "  ██  ██  ██  ",
    "██████████████",
    "  ██████████  ",
    "  ██      ██  ",
]

ACCENT = "\033[38;2;164;98;255m"
BRIGHT = "\033[38;2;214;140;255m"
BLUE = "\033[38;2;96;110;255m"
DIM = "\033[90m"
GREEN = "\033[38;2;80;220;140m"
BOLD = "\033[1m"
RESET = "\033[0m"
RAIL = f"{DIM}│{RESET}"


def render_mascot(indent: str = "  ") -> str:
    return "\n".join(f"{indent}{c}{row}{RESET}" for c, row in zip(GRADIENT, MASCOT))


def _width() -> int:
    return max(36, min(shutil.get_terminal_size((46, 24)).columns, 68))


def _wrap(text: str) -> list[str]:
    return textwrap.wrap(text, width=max(24, _width() - 6)) or [""]


def _read_key() -> str:
    if not sys.stdin.isatty():
        return "ENTER"
    import termios
    import tty

    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            nxt = sys.stdin.read(2)
            return "UP" if nxt == "[A" else ("DOWN" if nxt == "[B" else "ESC")
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch in ("k", "K"):
            return "UP"
        if ch in ("j", "J"):
            return "DOWN"
        if ch == "\x03":
            raise KeyboardInterrupt
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)


def pick(title: str, options: list[tuple[str, str]], default: int = 0) -> int:
    if not sys.stdin.isatty():
        print(f"{ACCENT}◆{RESET}  {BOLD}{title}{RESET}")
        for i, (lbl, desc) in enumerate(options, 1):
            hint = f" {DIM}({desc}){RESET}" if desc else ""
            print(f"{RAIL}  {i}) {lbl}{hint}")
        raw = input(f"{RAIL}  Choose [1-{len(options)}]: ").strip()
        return int(raw) - 1 if raw.isdigit() and 1 <= int(raw) <= len(options) else default

    idx = default
    t_lines = _wrap(title)
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()
    drawn = 0
    try:
        while True:
            if drawn:
                sys.stdout.write(f"\033[{drawn}A\033[J")
            buf: list[str] = []
            for i, tl in enumerate(t_lines):
                buf.append(f"{ACCENT if i == 0 else DIM}{'◆' if i == 0 else '│'}{RESET}  {BOLD}{tl}{RESET}")
            max_w = _width() - 8
            for i, (lbl, desc) in enumerate(options):
                dot = f"{BRIGHT}●{RESET}" if i == idx else f"{DIM}○{RESET}"
                name = f"{BOLD}{lbl}{RESET}" if i == idx else f"{DIM}{lbl}{RESET}"
                line = f"{RAIL}  {dot} {name}"
                if desc and len(lbl) + len(desc) + 5 <= max_w:
                    line += f" {DIM}· {desc}{RESET}"
                buf.append(line)
            buf.append(f"{RAIL}  {DIM}↑/↓ or 1-{len(options)} · Enter{RESET}")
            drawn = len(buf)
            sys.stdout.write("\n".join(buf) + "\n")
            sys.stdout.flush()

            k = _read_key()
            if k == "UP":
                idx = (idx - 1) % len(options)
            elif k == "DOWN":
                idx = (idx + 1) % len(options)
            elif k.isdigit() and 1 <= int(k) <= len(options):
                idx = int(k) - 1
                k = "ENTER"
            if k == "ENTER":
                sys.stdout.write(f"\033[{drawn}A\033[J")
                sys.stdout.write(f"{GREEN}◇{RESET}  {BOLD}{t_lines[0]}{RESET}\n")
                sys.stdout.write(f"{RAIL}  {DIM}{options[idx][0]}{RESET}\n{RAIL}\n")
                sys.stdout.flush()
                return idx
    finally:
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


def ask_text(title: str, default: str = "", secret: bool = False) -> str:
    for i, tl in enumerate(_wrap(title)):
        print(f"{ACCENT if i == 0 else DIM}{'◆' if i == 0 else '│'}{RESET}  {BOLD}{tl}{RESET}")
    hint = f" {DIM}[Enter = keep saved]{RESET}" if (secret and default) else (f" {DIM}[Enter = skip]{RESET}" if not default else f" {DIM}[{default}]{RESET}")
    val = input(f"{RAIL}  {BRIGHT}›{RESET}{hint} ").strip()
    final = val if val else default
    shown = ("••••" + final[-4:]) if (secret and len(final) > 4) else (final or "Skipped")
    print(f"{RAIL}  {DIM}{shown}{RESET}\n{RAIL}")
    return final


def _load_env() -> dict[str, str]:
    data: dict[str, str] = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if s and not s.startswith("#") and "=" in s:
                k, v = s.split("=", 1)
                data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def _save_env(data: dict[str, str]) -> None:
    ENV_PATH.parent.mkdir(parents=True, exist_ok=True)
    ENV_PATH.write_text("\n".join(f"{k}={v}" for k, v in data.items() if v != "") + "\n", encoding="utf-8")


def run_onboard() -> int:
    os.system("clear" if os.name != "nt" else "cls")
    print()
    print(render_mascot())
    print()
    print(f"  {BLUE}{BOLD}Kerykon{RESET} {DIM}· Quick Setup{RESET}")
    print(f"{RAIL}")

    env = _load_env()

    # Step 1: AI Provider + Key
    providers = [
        ("Groq", "Fast & free", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
        ("OpenAI", "GPT-4o", "https://api.openai.com/v1/chat/completions", "gpt-4o"),
        ("OpenRouter", "Claude / Gemini / GPT", "https://openrouter.ai/api/v1/chat/completions", "anthropic/claude-sonnet-4"),
        ("Ollama", "Local on device", "http://127.0.0.1:11434/v1/chat/completions", "qwen2.5:7b"),
    ]
    if env.get("CLOUD_API_KEY"):
        providers.append(("Keep current", env.get("CLOUD_MODEL", "saved"), "", ""))

    p_idx = pick("1. Choose your AI provider", [(p[0], p[1]) for p in providers], default=len(providers) - 1 if env.get("CLOUD_API_KEY") else 0)
    if providers[p_idx][2]:
        name, _, url, model = providers[p_idx]
        env["CLOUD_LLM_URL"] = url
        env["CLOUD_MODEL"] = env.get("CLOUD_MODEL") or model
        if name != "Ollama":
            key = ask_text(f"Paste your {name} API key", default=env.get("CLOUD_API_KEY", ""), secret=True)
            if key:
                env["CLOUD_API_KEY"] = key

    # Step 2: Optional Telegram
    tg = pick(
        "2. Connect Telegram bot? (optional)",
        [
            ("Yes, add token", "Control Kerykon from Telegram"),
            ("Skip for now", "Use terminal or Web UI"),
        ],
        default=1,
    )
    if tg == 0:
        tok = ask_text("Paste @BotFather token", default=env.get("BOT_TOKEN", ""), secret=True)
        if tok:
            env["BOT_TOKEN"] = tok

    if not env.get("KERYKON_GATEWAY_TOKEN"):
        env["KERYKON_GATEWAY_TOKEN"] = secrets.token_hex(16)

    _save_env(env)
    sys.stdout.write(f"{BRIGHT}◐{RESET}  Saving...")
    sys.stdout.flush()
    time.sleep(0.2)
    sys.stdout.write(f"\r{GREEN}◇{RESET}  {BOLD}All set!{RESET} {DIM}Saved to ~/.kerykon/.env{RESET}\n{RAIL}\n")

    # Step 3: Start
    go = pick(
        "3. Start Kerykon now?",
        [
            ("Open Chat", "Interactive terminal"),
            ("Open Web UI", "Browser on :18789"),
            ("Exit", "Run 'kerykon' later"),
        ],
        default=0,
    )

    print(f"{BRIGHT}└  Enjoy Kerykon!{RESET}\n")
    if go == 0:
        from kerykon import cli as _cli
        sys.argv = ["kerykon"]
        _cli.main()
    elif go == 1:
        print(f"  Web UI -> {BRIGHT}http://127.0.0.1:18789/ui?token={env['KERYKON_GATEWAY_TOKEN']}{RESET}\n")
        from kerykon import gateway as _gw
        _gw.serve()
    return 0
