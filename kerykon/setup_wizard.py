import os
from pathlib import Path

HOME = Path.home() / ".kerykon"
ENV_FILE = HOME / ".env"

PRESETS = {
    "1": ("Groq", "https://api.groq.com/openai/v1/chat/completions", "openai/gpt-oss-120b"),
    "2": ("OpenRouter", "https://openrouter.ai/api/v1/chat/completions", "anthropic/claude-3.5-sonnet"),
    "3": ("OpenAI", "https://api.openai.com/v1/chat/completions", "gpt-4o-mini"),
}

def run_setup():
    HOME.mkdir(parents=True, exist_ok=True)
    print("Kerykon Setup\n1) Groq  2) OpenRouter  3) OpenAI  4) Custom")
    c = input("Provider [1]: ").strip() or "1"
    _, url, m = PRESETS[c] if c in PRESETS else ("", input("API URL: ").strip(), input("Model ID: ").strip())
    model = input(f"Model [{m}]: ").strip() or m
    key = input("API Key: ").strip()
    tg_id = input("Telegram API ID (blank to skip): ").strip()
    tg_hash = input("Telegram API Hash (blank to skip): ").strip() if tg_id else ""
    hook = input("WhatsApp Bridge URL (blank for demo): ").strip()
    bot = input("Control Bot Token from @BotFather (blank to skip): ").strip()
    admin = input("Your Telegram Admin Chat ID (blank to skip): ").strip() if bot else ""

    lines = [f'CLOUD_LLM_URL="{url}"', f'CLOUD_MODEL="{model}"', f'CLOUD_API_KEY="{key}"']
    if tg_id and tg_hash: lines += [f'TG_API_ID="{tg_id}"', f'TG_API_HASH="{tg_hash}"']
    if hook: lines.append(f'SOCIAL_WEBHOOK_URL="{hook}"')
    if bot: lines.append(f'BOT_TOKEN="{bot}"')
    if admin: lines.append(f'ADMIN_CHAT_ID="{admin}"')
    ENV_FILE.write_text("\n".join(lines) + "\n", encoding="utf-8")
    try: os.chmod(ENV_FILE, 0o600)
    except OSError: pass
    print("Saved! Run: kerykon  |  kerykon bot  |  kerykon doctor")
