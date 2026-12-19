"""OpenClaw-complete, mobile-friendly TUI onboarding wizard for Kerykon."""
from __future__ import annotations

import os
import platform
import re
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
RAIL = f"\033[38;2;130;86;255m│{RESET}"
FOOT = f"\033[38;2;130;86;255m└{RESET}"


def render_mascot(indent: str = "  ") -> str:
    return "\n".join(f"{indent}{c}{row}{RESET}" for c, row in zip(GRADIENT, MASCOT))


def _width() -> int:
    return max(36, min(shutil.get_terminal_size((46, 24)).columns, 68))



PURPLE_RAIL = "\033[38;2;130;86;255m"


def note(title: str, lines: list[str]) -> None:
    """Clack-style rounded note box sized dynamically to terminal width."""
    inner = max(24, _width() - 6)
    wrapped: list[str] = []
    for ln in lines:
        wrapped.extend(textwrap.wrap(ln, width=inner) or [""])
    box_w = min(inner, max([len(title) + 2] + [len(w) for w in wrapped])) + 2
    top_dashes = max(1, box_w - len(title) - 2)
    print(f"{GREEN}◇{RESET}  {ACCENT}{BOLD}{title}{RESET} {PURPLE_RAIL}{'─' * top_dashes}╮{RESET}")
    for w in wrapped:
        pad = " " * max(0, box_w - len(w) - 1)
        print(f"{PURPLE_RAIL}│{RESET}  {DIM}{w}{RESET}{pad}{PURPLE_RAIL}│{RESET}")
    print(f"{PURPLE_RAIL}├{'─' * (box_w + 1)}╯{RESET}")
    print(f"{RAIL}")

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
            return {"[A": "UP", "[B": "DOWN", "[C": "RIGHT", "[D": "LEFT"}.get(nxt, "ESC")
        if ch in ("\r", "\n"):
            return "ENTER"
        if ch == " ": return "SPACE"
        if ch in ("k", "K"):
            return "UP"
        if ch in ("j", "J"):
            return "DOWN"
        if ch == "\x03":
            raise KeyboardInterrupt
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)



def confirm(title: str, default: bool = True) -> bool:
    if not sys.stdin.isatty():
        return default
    val, t_lines, drawn = default, _wrap(title), 0
    sys.stdout.write("\033[?25l"); sys.stdout.flush()
    try:
        while True:
            if drawn: sys.stdout.write(f"\033[{drawn}A\033[J")
            buf = [f"{ACCENT if i == 0 else DIM}{'◆' if i == 0 else '\033[38;2;130;86;255m│'}{RESET}  {BOLD}{t}{RESET}" for i, t in enumerate(t_lines)]
            y = f"{GREEN}◉{RESET} {BOLD}Yes{RESET}" if val else f"{DIM}◦ Yes{RESET}"
            n = f"{GREEN}◉{RESET} {BOLD}No{RESET}" if not val else f"{DIM}◦ No{RESET}"
            buf += [f"{RAIL}  {y} {DIM}/{RESET} {n}", FOOT]
            drawn = len(buf)
            sys.stdout.write("\n".join(buf) + "\n"); sys.stdout.flush()
            k = _read_key()
            if k in ("LEFT", "RIGHT", "UP", "DOWN", "SPACE"): val = not val
            elif k in ("y", "Y"): val, k = True, "ENTER"
            elif k in ("n", "N"): val, k = False, "ENTER"
            if k == "ENTER":
                sys.stdout.write(f"\033[{drawn}A\033[J{GREEN}◇{RESET}  {BOLD}{t_lines[0]}{RESET}\n{RAIL}  {DIM}{'Yes' if val else 'No'}{RESET}\n{RAIL}\n")
                sys.stdout.flush()
                return val
    finally:
        sys.stdout.write("\033[?25h"); sys.stdout.flush()

def multi_pick(title: str, options: list[tuple[str, str, bool]]) -> list[str]:
    if not sys.stdin.isatty(): return [o[0] for o in options if o[2]]
    idx, sel, t_lines, drawn = 0, [o[2] for o in options], _wrap(title), 0
    sys.stdout.write("\033[?25l"); sys.stdout.flush()
    try:
        while True:
            if drawn: sys.stdout.write(f"\033[{drawn}A\033[J")
            buf = [f"{ACCENT if i == 0 else DIM}{'◆' if i == 0 else '\033[38;2;130;86;255m│'}{RESET}  {BOLD}{t}{RESET}" for i, t in enumerate(t_lines)]
            for i, (lbl, desc, _) in enumerate(options):
                b = f"{GREEN}◼{RESET}" if sel[i] else f"{DIM}◻{RESET}"
                c = f"{BRIGHT}›{RESET}" if i == idx else " "
                nm = f"{BOLD}{lbl}{RESET}" if i == idx else f"{DIM}{lbl}{RESET}"
                buf.append(f"{RAIL} {c}{b} {nm}" + (f" {DIM}· {desc}{RESET}" if desc else ""))
            buf.append(FOOT); drawn = len(buf)
            sys.stdout.write("\n".join(buf) + "\n"); sys.stdout.flush()
            k = _read_key()
            if k == "UP": idx = (idx - 1) % len(options)
            elif k == "DOWN": idx = (idx + 1) % len(options)
            elif k == "SPACE": sel[idx] = not sel[idx]
            elif k == "ENTER":
                chosen = [options[i][0] for i, x in enumerate(sel) if x]
                sys.stdout.write(f"\033[{drawn}A\033[J{GREEN}◇{RESET}  {BOLD}{t_lines[0]}{RESET}\n{RAIL}  {DIM}{', '.join(chosen) or 'None'}{RESET}\n{RAIL}\n")
                sys.stdout.flush()
                return chosen
    finally:
        sys.stdout.write("\033[?25h"); sys.stdout.flush()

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
                buf.append(f"{ACCENT if i == 0 else DIM}{'◆' if i == 0 else '\033[38;2;130;86;255m│'}{RESET}  {BOLD}{tl}{RESET}")
            max_w = _width() - 8
            for i, (lbl, desc) in enumerate(options):
                dot = f"{GREEN}◉{RESET}" if i == idx else f"{DIM}◦{RESET}"
                name = f"{BOLD}{lbl}{RESET}" if i == idx else f"{DIM}{lbl}{RESET}"
                line = f"{RAIL}  {dot} {name}"
                if desc and len(lbl) + len(desc) + 5 <= max_w:
                    line += f" {DIM}· {desc}{RESET}"
                buf.append(line)
            drawn = len(buf)
            sys.stdout.write("\n".join(buf) + "\n")
            sys.stdout.flush()

            k = _read_key()
            if k == "UP":
                idx = (idx - 1) % len(options)
            elif k == "DOWN":
                idx = (idx + 1) % len(options)
            elif k.isdigit() and 1 <= int(k) <= min(9, len(options)):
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



YELLOW = "[38;2;255;205;90m"
RED = "[38;2;255;95;110m"


def _detect_key_provider(key: str) -> str | None:
    if key.startswith("gsk_"):
        return "Groq"
    if key.startswith("sk-or-"):
        return "OpenRouter"
    if key.startswith("sk-ant-"):
        return "Anthropic"
    if key.startswith("AIza"):
        return "Google Gemini"
    if key.startswith("sk-"):
        return "OpenAI"
    return None


def _validate_api_key(provider: str, key: str) -> str | None:
    if not key:
        return "bro u didn't paste anything 💀 drop a key or pick Skip"
    if len(key) < 12 or " " in key:
        return "nah that doesn't look like a real API key fr 😭"
    detected = _detect_key_provider(key)
    expected = {
        "Groq": "Groq",
        "OpenAI": "OpenAI",
        "OpenRouter": "OpenRouter",
        "Anthropic": "OpenRouter",
        "Google Gemini": "OpenRouter",
    }.get(provider)
    if detected and expected and detected != expected:
        if provider in ("Anthropic", "Google Gemini") and detected == "Anthropic" and provider == "Anthropic":
            return None
        return f"yo that's a {detected} key, not {provider} 💀 wrong vibe, try again"
    return None


def _validate_tg_token(tok: str) -> str | None:
    if not tok:
        return None
    if not re.match(r"^\d{6,}:[A-Za-z0-9_-]{20,}$", tok):
        return "bestie that's not a @BotFather token 💀 needs 123456:ABC... format"
    return None


def _validate_port(val: str) -> str | None:
    if not val.isdigit() or not (1 <= int(val) <= 65535):
        return "bro ports gotta be 1-65535, not whatever that is 😭"
    return None


def _validate_url(val: str) -> str | None:
    if not val.startswith(("http://", "https://")):
        return "lowkey needs http:// or https:// at the start 💀"
    return None


def _ping_api(url: str, key: str) -> str:
    try:
        import httpx, time as _t
        t0 = _t.perf_counter()
        models_url = url.rsplit("/chat/completions", 1)[0] + "/models"
        r = httpx.get(models_url, headers={"Authorization": f"Bearer {key}"}, timeout=5)
        ms = int((_t.perf_counter() - t0) * 1000)
        return f"{GREEN}✓ Connected ({ms}ms){RESET}" if r.status_code < 400 else f"{YELLOW}! HTTP {r.status_code}{RESET}"
    except Exception:
        return f"{DIM}(offline — skipped live check){RESET}"

def _ping_tg(tok: str) -> str:
    try:
        import httpx
        r = httpx.get(f"https://api.telegram.org/bot{tok}/getMe", timeout=5).json()
        return f"{GREEN}✓ @{r['result']['username']} verified{RESET}" if r.get("ok") else f"{YELLOW}! Invalid bot token{RESET}"
    except Exception:
        return f"{DIM}(offline — skipped live check){RESET}"

def ask_text(title: str, default: str = "", secret: bool = False, validator=None) -> str:
    for i, tl in enumerate(_wrap(title)):
        print(f"{ACCENT if i == 0 else DIM}{'◆' if i == 0 else '\033[38;2;130;86;255m│'}{RESET}  {BOLD}{tl}{RESET}")
    hint = f" {DIM}[Enter = keep saved]{RESET}" if (secret and default) else (f" {DIM}[Enter = skip]{RESET}" if not default else f" {DIM}[{default}]{RESET}")
    while True:
        val = input(f"{RAIL}  {BRIGHT}›{RESET}{hint} ").strip()
        final = val if val else default
        if validator:
            err = validator(final)
            if err:
                print(f"{RAIL}  {YELLOW}! {err}{RESET}")
                continue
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
    print(f"  {BLUE}{BOLD}Kerykon{RESET} {DIM}v1.0.0 · Onboarding{RESET}")
    print(f"{RAIL}")
    for line in _wrap("Recommended: enable Pairing & Safe Mode for untrusted chats and keep ~/.kerykon/.env private."):
        print(f"{RAIL}  {DIM}{line}{RESET}")
    print(f"{RAIL}")

    if not confirm("I understand this is powerful. Continue?", default=True):
        print(f"{FOOT}  {DIM}Cancelled.{RESET}\n"); return 0
    env = _load_env()

    mode = select_mode = pick(
        "Onboarding mode",
        [
            ("QuickStart", "Fast essentials"),
            ("Manual", "Configure every option"),
        ],
        default=0,
    )

    # Model / Auth Provider
    providers = [
        ("Groq", "Fast free tier", "https://api.groq.com/openai/v1/chat/completions", [
            ("openai/gpt-oss-120b", "Default smart"),
            ("llama-3.3-70b-versatile", "Fast general"),
            ("openai/gpt-oss-20b", "Ultra-light"),
            ("Enter manually", ""),
        ]),
        ("OpenAI", "GPT-4o / 4.1", "https://api.openai.com/v1/chat/completions", [
            ("gpt-4o", "Flagship"),
            ("gpt-4.1-mini", "Fast"),
            ("o3-mini", "Reasoning"),
            ("Enter manually", ""),
        ]),
        ("Anthropic", "Claude via OpenRouter", "https://openrouter.ai/api/v1/chat/completions", [
            ("anthropic/claude-sonnet-4", "Recommended"),
            ("anthropic/claude-3.7-sonnet", "Balanced"),
            ("Enter manually", ""),
        ]),
        ("Google Gemini", "Gemini 2.5 via OpenRouter", "https://openrouter.ai/api/v1/chat/completions", [
            ("google/gemini-2.5-flash", "Fast"),
            ("google/gemini-2.5-pro", "Pro"),
            ("Enter manually", ""),
        ]),
        ("OpenRouter", "Multi-provider", "https://openrouter.ai/api/v1/chat/completions", [
            ("openai/gpt-4o-mini", "Low cost"),
            ("deepseek/deepseek-chat", "DeepSeek"),
            ("Enter manually", ""),
        ]),
        ("Ollama / Local", "Local OpenAI-compatible", "http://127.0.0.1:11434/v1/chat/completions", [
            ("qwen2.5:7b", "Local default"),
            ("llama3.2:3b", "Mobile light"),
            ("Enter manually", ""),
        ]),
        ("Skip for now", "Keep current config", "", []),
    ]

    p_idx = pick("Model / auth provider", [(p[0], p[1]) for p in providers], default=6 if (mode == 0 and env.get("CLOUD_API_KEY")) else 0)
    if p_idx < 6:
        p_name, _, p_url, models = providers[p_idx]
        if p_idx == 5:
            p_url = ask_text("Endpoint URL", default=env.get("CLOUD_LLM_URL", p_url), validator=_validate_url)
        env["CLOUD_LLM_URL"] = p_url
        if p_idx != 5:
            saved_key = env.get("CLOUD_API_KEY", "")
            if saved_key and _validate_api_key(p_name, saved_key):
                print(f"{RAIL}  {YELLOW}! saved key doesn't match {p_name}, paste a fresh one{RESET}")
                saved_key = ""
            key = ask_text(f"Enter {p_name} API key", default=saved_key, secret=True, validator=lambda k, pn=p_name: _validate_api_key(pn, k))
            if key:
                env["CLOUD_API_KEY"] = key
                print(f"{RAIL}  {_ping_api(p_url, key)}")
        m_idx = pick("Default model", models, default=0)
        if models[m_idx][0] == "Enter manually":
            env["CLOUD_MODEL"] = ask_text("Model ID", default=env.get("CLOUD_MODEL", models[0][0]))
        else:
            env["CLOUD_MODEL"] = models[m_idx][0]

    # Channels (all OpenClaw-equivalent channels)
    ch_idx = pick(
        "Select channel",
        [
            ("Telegram (Bot API)", "Mobile-friendly"),
            ("WhatsApp (Meta / QR)", "Graph API or Baileys"),
            ("Discord (Bot API)", "Gateway v10"),
            ("Slack (Socket Mode)", "App + Bot token"),
            ("Signal (signal-cli)", "Local bridge"),
            ("iMessage (macOS)", "AppleScript bridge"),
            ("Skip for now", "CLI & Web UI only"),
        ],
        default=0,
    )

    if ch_idx == 0:
        print(f"{RAIL}  {DIM}1) Open @BotFather in Telegram -> /newbot{RESET}")
        print(f"{RAIL}  {DIM}2) Copy the HTTP API token{RESET}\n{RAIL}")
        bt = ask_text("Enter Telegram bot token", default=env.get("BOT_TOKEN", ""), secret=True, validator=_validate_tg_token)
        if bt:
            env["BOT_TOKEN"] = bt
            print(f"{RAIL}  {_ping_tg(bt)}")
        aid = ask_text("Telegram Admin Chat ID (optional)", default=env.get("ADMIN_CHAT_ID", ""))
        if aid:
            env["ADMIN_CHAT_ID"] = aid
    elif ch_idx == 1:
        wt = ask_text("WhatsApp Graph Token (or Enter for QR bridge)", default=env.get("WHATSAPP_TOKEN", ""), secret=True)
        if wt:
            env["WHATSAPP_TOKEN"] = wt
            pid = ask_text("WhatsApp Phone Number ID", default=env.get("WHATSAPP_PHONE_ID", ""))
            if pid:
                env["WHATSAPP_PHONE_ID"] = pid
    elif ch_idx == 2:
        dt = ask_text("Discord Bot Token", default=env.get("DISCORD_BOT_TOKEN", ""), secret=True)
        if dt:
            env["DISCORD_BOT_TOKEN"] = dt
    elif ch_idx == 3:
        sb = ask_text("Slack Bot Token (xoxb-...)", default=env.get("SLACK_BOT_TOKEN", ""), secret=True)
        sa = ask_text("Slack App Token (xapp-...)", default=env.get("SLACK_APP_TOKEN", ""), secret=True)
        if sb:
            env["SLACK_BOT_TOKEN"] = sb
        if sa:
            env["SLACK_APP_TOKEN"] = sa
    elif ch_idx == 4:
        sn = ask_text("Signal phone number (+...)", default=env.get("SIGNAL_NUMBER", ""))
        if sn:
            env["SIGNAL_NUMBER"] = sn

    # Skills & Security (exposed in Manual, auto-configured in QuickStart)
    note("Security & Setup Warning", [
        "Never share ~/.kerykon/.env, API keys, bot tokens, or Gmail App Passwords.",
        "Kerykon can run shell commands, dial calls, and send SMS or emails when asked — review prompts carefully.",
        "On Android Termux, install Fira Code for clean art and the Termux:API app (same source) for phone shortcuts.",
    ])
    note("Skills status", [
        f"Loaded: 113   Tools: 51",
        f"Platform: {platform.system().lower()}",
    ])
    if confirm("Configure skills & security now? (recommended)", default=True):
        c = multi_pick("Enable features", [("pairing", "Channel pairing", True), ("safe-mode", "Confirm risky ops", True), ("auto-skills", "Auto-learn skills", True)])
        env["KERYKON_PAIRING"] = "1" if "pairing" in c else "0"
        env["KERYKON_SAFE_MODE"] = "1" if "safe-mode" in c else "0"
        env["KERYKON_AUTO_SKILLS"] = "1" if "auto-skills" in c else "0"
    if not env.get("KERYKON_GATEWAY_TOKEN"):
        env["KERYKON_GATEWAY_TOKEN"] = secrets.token_hex(16)

    uname = ask_text("Your name (for USER.md, optional)", default="")
    if uname:
        udir = Path.home() / ".kerykon"
        udir.mkdir(parents=True, exist_ok=True)
        (udir / "USER.md").write_text(f"# User\nName: {uname}\n", encoding="utf-8")

    note("Hooks", [
        "Automate actions on boot, tool runs, and chat memory.",
    ])
    hooks = multi_pick(
        "Enable hooks?",
        [
            ("boot-md", "Load SOUL.md & HEARTBEAT.md on boot", True),
            ("command-logger", "Log tool & shell runs", True),
            ("session-memory", "Auto-save chats to FTS5 vault", True),
        ],
    )
    env["KERYKON_HOOKS"] = ",".join(hooks)

    if confirm("Start background daemon now?", default=False):
        from kerykon.daemon import daemon_cmd
        daemon_cmd(["start"])
        print(f"{RAIL}")
    if mode == 1:
        sk = pick("Configure skills & tools?", [("Enable all built-in (47 tools)", "Recommended"), ("Keep current", "")], default=0)
        if sk == 0:
            env["KERYKON_AUTO_SKILLS"] = "1"
        sec = pick("Security & pairing", [("Pairing + Safe Mode", "Recommended"), ("Standard", "Local defaults")], default=0)
        if sec == 0:
            env["KERYKON_PAIRING"] = "1"
            env["KERYKON_SAFE_MODE"] = "1"
        port = ask_text("Gateway port", default=env.get("KERYKON_PORT", "18789"), validator=_validate_port)
        env["KERYKON_PORT"] = port or "18789"

    _save_env(env)
    sys.stdout.write(f"{BRIGHT}◐{RESET}  Saving config...")
    sys.stdout.flush()
    time.sleep(0.2)
    sys.stdout.write(f"\r{GREEN}◇{RESET}  {BOLD}Config saved{RESET} {DIM}-> ~/.kerykon/.env{RESET}\n")
    print(f"{RAIL}  {DIM}Gateway token: {env['KERYKON_GATEWAY_TOKEN'][:8]}...{RESET}\n{RAIL}")

    hatch = pick(
        "How do you want to hatch your bot?",
        [
            ("Hatch in TUI", "recommended — interactive chat"),
            ("Open the Web UI", f"starts Gateway on :{env.get('KERYKON_PORT', '18789')}"),
            ("Do this later", "exit to shell"),
        ],
        default=0,
    )

    print(f"{BRIGHT}└  Ready!{RESET}\n")
    if hatch == 0:
        from kerykon import cli as _cli
        sys.argv = ["kerykon"]
        _cli.main()
    elif hatch == 1:
        p = env.get("KERYKON_PORT", "18789")
        print(f"  Web UI -> {BRIGHT}http://127.0.0.1:{p}/ui?token={env['KERYKON_GATEWAY_TOKEN']}{RESET}\n")
        from kerykon import gateway as _gw
        _gw.serve(port=int(p))
    else:
        print(f"  Run {BRIGHT}kerykon{RESET}, {BRIGHT}kerykon gateway{RESET}, or {BRIGHT}kerykon doctor{RESET}.\n")
    return 0
