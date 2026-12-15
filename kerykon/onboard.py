"""Friendly OpenClaw-style rail TUI onboarding wizard for Kerykon."""
from __future__ import annotations

import os
import re
import secrets
import shutil
import sys
import textwrap
import time
from pathlib import Path

ENV_PATH = Path.home() / ".kerykon" / ".env"

# Rich CRT purple phosphor gradient (6 pixel rows: bright electric violet -> deep CRT purple)
CRT_PURPLE = [
    (198, 132, 255),  # row 0: bright CRT lavender
    (176, 98, 252),   # row 1: electric violet
    (154, 66, 240),   # row 2: core purple
    (132, 42, 214),   # row 3: mid phosphor
    (104, 26, 178),   # row 4: deep purple
    (74, 14, 132),    # row 5: CRT shadow
]

DEFAULT_GRID = [
    "0100010",
    "0111110",
    "1101011",
    "1111111",
    "0111110",
    "0100010",
]

P_ACCENT = "\033[38;2;176;98;252m"
P_BRIGHT = "\033[38;2;214;168;255m"
DIM = "\033[90m"
GREEN = "\033[38;2;80;220;140m"
BOLD = "\033[1m"
RESET = "\033[0m"
RAIL = f"{DIM}│{RESET}"


def _term_width() -> int:
    return max(36, min(shutil.get_terminal_size((46, 24)).columns, 68))


def _load_mascot_grid() -> list[str]:
    """Read exact mascot rects from gateway.py icon.svg if available."""
    gw = Path(__file__).with_name("gateway.py")
    if gw.exists():
        src = gw.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r"<svg[^>]*>.*?</svg>", src, re.DOTALL)
        if m:
            rects = re.findall(r'<rect[^>]*x="(\d+)"[^>]*y="(\d+)"', m.group(0))
            if rects:
                pts = [(int(x), int(y)) for x, y in rects]
                xs = sorted({x for x, _ in pts})
                ys = sorted({y for _, y in pts})
                if len(xs) >= 5 and len(ys) >= 5:
                    step_x = xs[1] - xs[0] if len(xs) > 1 else 1
                    step_y = ys[1] - ys[0] if len(ys) > 1 else 1
                    min_x, min_y = xs[0], ys[0]
                    w = (max(xs) - min_x) // step_x + 1
                    h = (max(ys) - min_y) // step_y + 1
                    grid = [["0"] * w for _ in range(h)]
                    for x, y in pts:
                        grid[(y - min_y) // step_y][(x - min_x) // step_x] = "1"
                    return ["".join(r) for r in grid]
    return DEFAULT_GRID


def render_mascot(indent: str = "  ") -> str:
    """Render pixel mascot using 2x vertical half-blocks with CRT purple gradient."""
    grid = _load_mascot_grid()
    if len(grid) % 2 == 1:
        grid.append("0" * len(grid[0]))
    lines = []
    for r in range(0, len(grid), 2):
        top_row = grid[r]
        bot_row = grid[r + 1]
        c_top = CRT_PURPLE[min(r, len(CRT_PURPLE) - 1)]
        c_bot = CRT_PURPLE[min(r + 1, len(CRT_PURPLE) - 1)]
        out = [indent]
        for tc, bc in zip(top_row, bot_row):
            t_on, b_on = tc == "1", bc == "1"
            if t_on and b_on:
                out.append(f"\033[38;2;{c_top[0]};{c_top[1]};{c_top[2]};48;2;{c_bot[0]};{c_bot[1]};{c_bot[2]}m▀▀{RESET}")
            elif t_on:
                out.append(f"\033[38;2;{c_top[0]};{c_top[1]};{c_top[2]}m▀▀{RESET}")
            elif b_on:
                out.append(f"\033[38;2;{c_bot[0]};{c_bot[1]};{c_bot[2]}m▄▄{RESET}")
            else:
                out.append("  ")
        lines.append("".join(out))
    return "\n".join(lines)


def _wrap(text: str, prefix: str = "") -> list[str]:
    w = _term_width() - 6
    return textwrap.wrap(text, width=max(24, w)) or [""]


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
    """Mobile-safe Clack-style single-select rail prompt (arrows, j/k, or 1-9)."""
    if not sys.stdin.isatty():
        print(f"{P_ACCENT}◆{RESET}  {BOLD}{title}{RESET}")
        for i, (label, desc) in enumerate(options, 1):
            hint = f" {DIM}· {desc}{RESET}" if desc else ""
            print(f"{RAIL}  {i}) {label}{hint}")
        raw = input(f"{RAIL}  Choose [1-{len(options)}] (Enter={default + 1}): ").strip()
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return int(raw) - 1
        return default

    idx = default
    title_lines = _wrap(title)
    sys.stdout.write("\033[?25l")
    sys.stdout.flush()
    rendered_lines = 0
    try:
        while True:
            if rendered_lines:
                sys.stdout.write(f"\033[{rendered_lines}A\033[J")
            buf: list[str] = []
            for i, tl in enumerate(title_lines):
                head = f"{P_ACCENT}◆{RESET}  " if i == 0 else f"{RAIL}  "
                buf.append(f"{head}{BOLD}{tl}{RESET}")
            max_w = _term_width() - 8
            for i, (label, desc) in enumerate(options):
                dot = f"{P_BRIGHT}●{RESET}" if i == idx else f"{DIM}○{RESET}"
                lbl = f"{BOLD}{label}{RESET}" if i == idx else f"{DIM}{label}{RESET}"
                line = f"{RAIL}  {dot} {lbl}"
                if desc and len(label) + len(desc) + 5 <= max_w:
                    line += f" {DIM}· {desc}{RESET}"
                buf.append(line)
            buf.append(f"{RAIL}  {DIM}↑/↓ or 1-{len(options)} · Enter to confirm{RESET}")
            rendered_lines = len(buf)
            sys.stdout.write("\n".join(buf) + "\n")
            sys.stdout.flush()

            key = _read_key()
            if key == "UP":
                idx = (idx - 1) % len(options)
            elif key == "DOWN":
                idx = (idx + 1) % len(options)
            elif key.isdigit() and 1 <= int(key) <= len(options):
                idx = int(key) - 1
                key = "ENTER"
            if key == "ENTER":
                sys.stdout.write(f"\033[{rendered_lines}A\033[J")
                chosen_label = options[idx][0]
                sys.stdout.write(f"{GREEN}◇{RESET}  {BOLD}{title_lines[0]}{RESET}\n")
                sys.stdout.write(f"{RAIL}  {DIM}{chosen_label}{RESET}\n")
                sys.stdout.write(f"{RAIL}\n")
                sys.stdout.flush()
                return idx
    finally:
        sys.stdout.write("\033[?25h")
        sys.stdout.flush()


def prompt_input(title: str, default: str = "", secret: bool = False) -> str:
    for i, tl in enumerate(_wrap(title)):
        head = f"{P_ACCENT}◆{RESET}  " if i == 0 else f"{RAIL}  "
        print(f"{head}{BOLD}{tl}{RESET}")
    hint = f" {DIM}[Enter = keep saved]{RESET}" if (secret and default) else (f" {DIM}[{default}]{RESET}" if default else "")
    val = input(f"{RAIL}  {P_BRIGHT}›{RESET}{hint} ").strip()
    final = val if val else default
    shown = ("••••" + final[-4:]) if (secret and len(final) > 4) else (final or "(skipped)")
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
    print(f"  {P_BRIGHT}{BOLD}Kerykon{RESET} {DIM}v1.0.0 · Personal AI Agent{RESET}")
    print()
    print(f"{DIM}┌─ Quick Safety Note{RESET}")
    for line in _wrap("Kerykon can run shell commands and message tools. Pairing & Safe Mode keep your keys and system protected."):
        print(f"{RAIL}  {DIM}{line}{RESET}")
    print(f"{RAIL}")

    env = _load_env()
    if env.get("CLOUD_API_KEY"):
        print(f"{GREEN}◇{RESET}  {DIM}Existing config detected at ~/.kerykon/.env{RESET}")
        print(f"{RAIL}")

    mode = select_menu(
        "Setup mode",
        [
            ("QuickStart", "Fastest setup"),
            ("Manual", "Customize everything"),
        ],
        default=0,
    )

    providers = [
        ("Groq", "Fast free tier", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
        ("OpenAI", "GPT-4o / 4.1", "https://api.openai.com/v1/chat/completions", "gpt-4o"),
        ("Anthropic", "Claude via OpenRouter", "https://openrouter.ai/api/v1/chat/completions", "anthropic/claude-sonnet-4"),
        ("OpenRouter", "Multi-model", "https://openrouter.ai/api/v1/chat/completions", "openai/gpt-4o-mini"),
        ("Ollama / Local", "Local endpoint", "http://127.0.0.1:11434/v1/chat/completions", "qwen2.5:7b"),
        ("Keep current", "Skip provider", "", ""),
    ]
    p_idx = select_menu("Model provider", [(p[0], p[1]) for p in providers], default=0)
    if p_idx < 5:
        p_name, _, p_url, p_default_model = providers[p_idx]
        if p_idx == 4:
            p_url = prompt_input("Endpoint URL", default=env.get("CLOUD_LLM_URL", p_url))
        env["CLOUD_LLM_URL"] = p_url
        api_key = prompt_input(f"{p_name} API key", default=env.get("CLOUD_API_KEY", ""), secret=True)
        if api_key:
            env["CLOUD_API_KEY"] = api_key

        model_choices = {
            0: [("openai/gpt-oss-120b", "Best quality"), ("llama-3.3-70b-versatile", "Fast"), ("openai/gpt-oss-20b", "Ultra-light"), ("Custom", "")],
            1: [("gpt-4o", "Flagship"), ("gpt-4.1-mini", "Light"), ("Custom", "")],
            2: [("anthropic/claude-sonnet-4", "Recommended"), ("anthropic/claude-3.7-sonnet", "Balanced"), ("Custom", "")],
            3: [("openai/gpt-4o-mini", "Low cost"), ("google/gemini-2.5-flash", "Fast"), ("Custom", "")],
            4: [(p_default_model, "Default"), ("Custom", "")],
        }[p_idx]
        m_idx = select_menu("Default model", model_choices, default=0)
        if model_choices[m_idx][0] == "Custom":
            env["CLOUD_MODEL"] = prompt_input("Model ID", default=env.get("CLOUD_MODEL", p_default_model))
        else:
            env["CLOUD_MODEL"] = model_choices[m_idx][0]

    ch_idx = select_menu(
        "Connect a chat channel",
        [
            ("Telegram", "@BotFather token"),
            ("Discord", "Bot token"),
            ("Slack", "Socket mode"),
            ("Skip for now", "CLI & Web UI only"),
        ],
        default=0,
    )

    if ch_idx == 0:
        print(f"{RAIL}  {DIM}Tip: Open @BotFather in Telegram -> /newbot{RESET}")
        bot_tok = prompt_input("Telegram bot token", default=env.get("BOT_TOKEN", ""), secret=True)
        if bot_tok:
            env["BOT_TOKEN"] = bot_tok
        admin_id = prompt_input("Your Telegram user ID (optional)", default=env.get("ADMIN_CHAT_ID", ""))
        if admin_id:
            env["ADMIN_CHAT_ID"] = admin_id
    elif ch_idx == 1:
        tok = prompt_input("Discord bot token", default=env.get("DISCORD_BOT_TOKEN", ""), secret=True)
        if tok:
            env["DISCORD_BOT_TOKEN"] = tok
    elif ch_idx == 2:
        bt = prompt_input("Slack Bot token (xoxb-...)", default=env.get("SLACK_BOT_TOKEN", ""), secret=True)
        at = prompt_input("Slack App token (xapp-...)", default=env.get("SLACK_APP_TOKEN", ""), secret=True)
        if bt:
            env["SLACK_BOT_TOKEN"] = bt
        if at:
            env["SLACK_APP_TOKEN"] = at

    if not env.get("KERYKON_GATEWAY_TOKEN"):
        env["KERYKON_GATEWAY_TOKEN"] = secrets.token_hex(16)

    if mode == 1:
        sec_idx = select_menu(
            "Security mode",
            [
                ("Pairing + Safe Mode", "Recommended"),
                ("Standard", "Local defaults"),
            ],
            default=0,
        )
        if sec_idx == 0:
            env["KERYKON_PAIRING"] = "1"
            env["KERYKON_SAFE_MODE"] = "1"

    _save_env(env)
    sys.stdout.write(f"{P_BRIGHT}◐{RESET}  Saving ~/.kerykon/.env...")
    sys.stdout.flush()
    time.sleep(0.25)
    sys.stdout.write(f"\r{GREEN}◇{RESET}  {BOLD}Saved{RESET} {DIM}-> ~/.kerykon/.env{RESET}        \n")
    print(f"{RAIL}")

    hatch = select_menu(
        "How do you want to start?",
        [
            ("Open CLI chat", "Recommended"),
            ("Launch Web UI", "Starts :18789"),
            ("Finish & exit", "Run kerykon later"),
        ],
        default=0,
    )

    print(f"{P_BRIGHT}└  Ready!{RESET}\n")
    if hatch == 0:
        from kerykon import cli as _cli
        sys.argv = ["kerykon"]
        _cli.main()
    elif hatch == 1:
        print(f"  Web UI -> {P_BRIGHT}http://127.0.0.1:18789/ui?token={env['KERYKON_GATEWAY_TOKEN']}{RESET}\n")
        from kerykon import gateway as _gw
        _gw.serve()
    else:
        print(f"  Run {P_BRIGHT}kerykon{RESET}, {P_BRIGHT}kerykon gateway{RESET}, or {P_BRIGHT}kerykon doctor{RESET}.\n")
    return 0
