"""Interactive OpenClaw-style TUI onboarding wizard for Kerykon."""
from __future__ import annotations

import os
import secrets
import sys
from pathlib import Path

ENV_PATH = Path.home() / ".kerykon" / ".env"

# Purple CRT phosphor gradient (top bright lavender -> bottom deep CRT violet)
CRT_PURPLE = [
    "\033[38;2;228;190;255m",
    "\033[38;2;202;140;255m",
    "\033[38;2;172;92;250m",
    "\033[38;2;142;54;228m",
    "\033[38;2;110;32;192m",
    "\033[38;2;78;18;148m",
]

MASCOT_PIXELS = [
    "  █   █  ",
    " ███████ ",
    "██ ███ ██",
    "█████████",
    " ███████ ",
    " ██   ██ ",
]

P_ACCENT = "\033[38;2;186;120;255m"
P_BRIGHT = "\033[38;2;224;186;255m"
DIM = "\033[90m"
GREEN = "\033[38;2;80;220;140m"
BOLD = "\033[1m"
RESET = "\033[0m"
RAIL = f"{DIM}│{RESET}"


def render_mascot(indent: str = "  ") -> str:
    lines = []
    for color, row in zip(CRT_PURPLE, MASCOT_PIXELS):
        # Double-width pixels for crisp terminal aspect ratio
        wide = "".join("██" if ch == "█" else "  " for ch in row)
        lines.append(f"{indent}{color}{wide}{RESET}")
    return "\n".join(lines)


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
            if nxt == "[A":
                return "UP"
            if nxt == "[B":
                return "DOWN"
            return "ESC"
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


def select_menu(title: str, options: list[tuple[str, str]], default: int = 0) -> int:
    """Clack-style single-select rail prompt with arrow keys."""
    if not sys.stdin.isatty():
        print(f"{P_ACCENT}◆{RESET}  {BOLD}{title}{RESET}")
        for i, (label, desc) in enumerate(options, 1):
            hint = f" {DIM}({desc}){RESET}" if desc else ""
            print(f"{RAIL}  {i}) {label}{hint}")
        raw = input(f"{RAIL}  Choose [1-{len(options)}] (default {default + 1}): ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return int(raw) - 1
        return default

    idx = default
    total_lines = len(options) + 1
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()
    first = True
    try:
        while True:
            if not first:
                sys.stdout.write(f"\033[{total_lines}A\033[J")
            first = False
            sys.stdout.write(f"{P_ACCENT}◆{RESET}  {BOLD}{title}{RESET}\n")
            for i, (label, desc) in enumerate(options):
                if i == idx:
                    dot = f"{P_BRIGHT}●{RESET}"
                    text = f"{BOLD}{label}{RESET}"
                else:
                    dot = f"{DIM}○{RESET}"
                    text = f"{DIM}{label}{RESET}"
                hint = f" {DIM}({desc}){RESET}" if desc else ""
                sys.stdout.write(f"{RAIL}  {dot} {text}{hint}\n")
            sys.stdout.flush()

            key = _read_key()
            if key == "UP":
                idx = (idx - 1) % len(options)
            elif key == "DOWN":
                idx = (idx + 1) % len(options)
            elif key == "ENTER":
                sys.stdout.write(f"\033[{total_lines}A\033[J")
                chosen_label = options[idx][0]
                sys.stdout.write(f"{GREEN}◇{RESET}  {BOLD}{title}{RESET}\n")
                sys.stdout.write(f"{RAIL}  {DIM}{chosen_label}{RESET}\n")
                sys.stdout.write(f"{RAIL}\n")
                sys.stdout.flush()
                return idx
    finally:
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


def prompt_input(title: str, default: str = "", secret: bool = False) -> str:
    print(f"{P_ACCENT}◆{RESET}  {BOLD}{title}{RESET}")
    hint = f" {DIM}[keep existing]{RESET}" if (secret and default) else (f" {DIM}[{default}]{RESET}" if default else "")
    val = input(f"{RAIL}  {P_BRIGHT}›{RESET}{hint} ").strip()
    final = val if val else default
    shown = ("*" * 8 + final[-4:]) if (secret and len(final) > 4) else (final or "(skipped)")
    print(f"{RAIL}  {DIM}{shown}{RESET}")
    print(f"{RAIL}")
    return final


def _load_env() -> dict[str, str]:
    data: dict[str, str] = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8", errors="ignore").splitlines():
            s = line.strip()
            if not s or s.startswith("#") or "=" not in s:
                continue
            k, v = s.split("=", 1)
            data[k.strip()] = v.strip().strip('"').strip("'")
    return data


def _save_env(data: dict[str, str]) -> None:
    ENV_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"{k}={v}" for k, v in data.items() if v != ""]
    ENV_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def run_onboard() -> int:
    os.system("clear" if os.name != "nt" else "cls")
    print()
    print(render_mascot())
    print()
    print(f"  {P_BRIGHT}{BOLD}Kerykon{RESET} {DIM}v1.0.0 — Lightweight Personal AI Agent{RESET}")
    print(f"  {DIM}Termux · Linux · macOS · 1-dependency Python runtime{RESET}")
    print()
    print(f"{DIM}┌─ Security ────────────────────────────────────────────────┐{RESET}")
    print(f"{DIM}│{RESET} Recommended baseline:                                     {DIM}│{RESET}")
    print(f"{DIM}│{RESET} - Pairing / allowlists for external chat channels         {DIM}│{RESET}")
    print(f"{DIM}│{RESET} - Safe mode & sandboxed shell execution                   {DIM}│{RESET}")
    print(f"{DIM}│{RESET} - Keep ~/.kerykon/.env secrets out of untrusted prompts   {DIM}│{RESET}")
    print(f"{DIM}└───────────────────────────────────────────────────────────┘{RESET}")
    print(f"{RAIL}")

    ack = select_menu(
        "I understand this is powerful and inherently risky. Continue?",
        [("Yes", "Proceed with Kerykon setup"), ("No", "Exit onboarding")],
        default=0,
    )
    if ack != 0:
        print(f"{DIM}└  Onboarding cancelled.{RESET}")
        return 0

    mode = select_menu(
        "Onboarding mode",
        [
            ("QuickStart", "Configure essentials, start right away"),
            ("Manual", "Customize model, channels, security & gateway"),
        ],
        default=0,
    )

    env = _load_env()

    providers = [
        ("Groq", "Fast free tier — GPT-OSS 120B / Llama 3.3", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
        ("OpenAI", "GPT-4o / GPT-4.1 / o-series", "https://api.openai.com/v1/chat/completions", "gpt-4o"),
        ("Anthropic (via OpenRouter)", "Claude Sonnet / Opus", "https://openrouter.ai/api/v1/chat/completions", "anthropic/claude-sonnet-4"),
        ("OpenRouter", "Multi-provider router", "https://openrouter.ai/api/v1/chat/completions", "openai/gpt-4o-mini"),
        ("Custom / Local (Ollama)", "OpenAI-compatible endpoint", "http://127.0.0.1:11434/v1/chat/completions", "qwen2.5:7b"),
        ("Skip for now", "Keep existing config", "", ""),
    ]
    p_idx = select_menu("Model / auth provider", [(p[0], p[1]) for p in providers], default=0)
    if p_idx < 5:
        p_name, _, p_url, p_default_model = providers[p_idx]
        if p_idx == 4:
            p_url = prompt_input("Endpoint URL", default=env.get("CLOUD_LLM_URL", p_url))
        env["CLOUD_LLM_URL"] = p_url
        api_key = prompt_input(f"Enter {p_name} API key", default=env.get("CLOUD_API_KEY", ""), secret=True)
        if api_key:
            env["CLOUD_API_KEY"] = api_key

        model_choices = {
            0: [("openai/gpt-oss-120b", "Default smart model"), ("llama-3.3-70b-versatile", "Fast general"), ("openai/gpt-oss-20b", "Ultra-fast low cost"), ("Enter manually", "")],
            1: [("gpt-4o", "Flagship"), ("gpt-4.1-mini", "Fast & light"), ("Enter manually", "")],
            2: [("anthropic/claude-sonnet-4", "Recommended"), ("anthropic/claude-3.7-sonnet", "Balanced"), ("Enter manually", "")],
            3: [("openai/gpt-4o-mini", "Low cost"), ("google/gemini-2.5-flash", "Fast"), ("Enter manually", "")],
            4: [(p_default_model, "Local default"), ("Enter manually", "")],
        }[p_idx]
        m_idx = select_menu("Default model", model_choices, default=0)
        if model_choices[m_idx][0] == "Enter manually":
            env["CLOUD_MODEL"] = prompt_input("Model ID", default=env.get("CLOUD_MODEL", p_default_model))
        else:
            env["CLOUD_MODEL"] = model_choices[m_idx][0]

    ch_idx = select_menu(
        "Select channel",
        [
            ("Telegram (Bot API)", "Recommended for mobile"),
            ("Discord (Bot API)", "Gateway v10"),
            ("Slack (Socket Mode)", "App + Bot tokens"),
            ("WhatsApp (Meta / QR)", "Webhook or bridge"),
            ("Skip for now", "Use CLI & Web UI only"),
        ],
        default=0,
    )

    if ch_idx == 0:
        print(f"{RAIL}  {DIM}1) Open Telegram -> @BotFather -> /newbot{RESET}")
        print(f"{RAIL}  {DIM}2) Copy the HTTP API token below{RESET}")
        print(f"{RAIL}")
        bot_tok = prompt_input("Enter Telegram bot token", default=env.get("BOT_TOKEN", ""), secret=True)
        if bot_tok:
            env["BOT_TOKEN"] = bot_tok
        admin_id = prompt_input("Enter your Telegram user ID (optional)", default=env.get("ADMIN_CHAT_ID", ""))
        if admin_id:
            env["ADMIN_CHAT_ID"] = admin_id
    elif ch_idx == 1:
        tok = prompt_input("Enter Discord bot token", default=env.get("DISCORD_BOT_TOKEN", ""), secret=True)
        if tok:
            env["DISCORD_BOT_TOKEN"] = tok
    elif ch_idx == 2:
        bt = prompt_input("Enter Slack Bot token (xoxb-...)", default=env.get("SLACK_BOT_TOKEN", ""), secret=True)
        at = prompt_input("Enter Slack App token (xapp-...)", default=env.get("SLACK_APP_TOKEN", ""), secret=True)
        if bt:
            env["SLACK_BOT_TOKEN"] = bt
        if at:
            env["SLACK_APP_TOKEN"] = at

    if not env.get("KERYKON_GATEWAY_TOKEN"):
        env["KERYKON_GATEWAY_TOKEN"] = secrets.token_hex(16)

    if mode == 1:
        sec_idx = select_menu(
            "Security hardening",
            [
                ("Pairing + Safe Mode (Recommended)", "Require pairing code & confirm risky ops"),
                ("Standard", "Local-only defaults"),
            ],
            default=0,
        )
        if sec_idx == 0:
            env["KERYKON_PAIRING"] = "1"
            env["KERYKON_SAFE_MODE"] = "1"

    _save_env(env)
    print(f"{GREEN}◇{RESET}  {BOLD}Config saved{RESET} {DIM}->{RESET} {ENV_PATH}")
    print(f"{RAIL}  {DIM}Gateway token: {env['KERYKON_GATEWAY_TOKEN'][:8]}...{RESET}")
    print(f"{RAIL}")

    hatch = select_menu(
        "How do you want to hatch your bot?",
        [
            ("Hatch in TUI / Chat", "recommended — interactive CLI"),
            ("Open the Web UI", "starts Gateway on :18789"),
            ("Do this later", "exit to shell"),
        ],
        default=0,
    )

    print(f"{P_BRIGHT}└  Setup complete.{RESET}\n")
    if hatch == 0:
        from kerykon import cli as _cli
        sys.argv = ["kerykon"]
        _cli.main()
    elif hatch == 1:
        print(f"  Web UI -> {P_BRIGHT}http://127.0.0.1:18789/ui?token={env['KERYKON_GATEWAY_TOKEN']}{RESET}\n")
        from kerykon import gateway as _gw
        _gw.serve()
    else:
        print(f"  Run {P_BRIGHT}kerykon{RESET}, {P_BRIGHT}kerykon gateway{RESET}, or {P_BRIGHT}kerykon doctor{RESET} anytime.\n")
    return 0
