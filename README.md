# Kerykon

<img src="assets/demo.png" width="420" alt="Kerykon CLI" />

**Rezuca · Personal AI Agent** — a fast, mobile-first autonomous CLI agent built for **Android (Termux), Windows, macOS, Linux, Claude Code, and OpenAI Codex** with only **one required dependency (`httpx`)**.

## Features
- **Instant & lightweight:** Pure Python + `httpx` — zero heavy frameworks or C++ builds.
- **100+ built-in skills:** Cached lazy matcher injects only the top 8 relevant skills per turn.
- **Multi-tier memory vault:** `SOUL.md`, `USER.md`, `MEMORY.md`, plus a deduplicated SQLite `WAL` + `FTS5` archive with structured facts and entities (`~/.kerykon/kerykon.db`).
- **Token & cost efficiency:** Dynamic tool pruning, automatic `429` fallback (`gpt-oss-120b` → `gpt-oss-20b`), cheap worker subagents (`/delegate`), and automatic history compaction (`/compact`).
- **Human-in-the-loop safety:** Outgoing messages queue to `/drafts` until you explicitly `/approve <id>`.
- **Automation & integrations:** Background routine scheduler (`/routines`), Telegram control bot (`kerykon bot`), and stdio MCP server (`kerykon mcp`).

## Installation

### 1. Android (Termux)
Install Termux from F-Droid, then run:
~~~bash
pkg update && pkg upgrade -y
pkg install python git -y
git clone https://github.com/rezuca/kerykon.git
cd kerykon
./install.sh
~~~

### 2. Windows (PowerShell)
Requires Python 3.10+ and Git installed on PATH:
~~~powershell
git clone https://github.com/rezuca/kerykon.git
cd kerykon
.\install.ps1
~~~

### 3. macOS & Linux
~~~bash
git clone https://github.com/rezuca/kerykon.git
cd kerykon
./install.sh
~~~

## First-Time Setup
1. Grab a free API key from **Groq Console** (`https://console.groq.com`) or any OpenAI-compatible provider.
2. Run the interactive setup wizard (writes securely to `~/.kerykon/.env`):
~~~bash
kerykon setup
~~~
3. Verify your environment and launch Kerykon:
~~~bash
kerykon doctor
kerykon
~~~

## Telegram Control Bot
1. Message `@BotFather` on Telegram and run `/newbot` to get your `BOT_TOKEN`.
2. Add `BOT_TOKEN` and your `ADMIN_CHAT_ID` during `kerykon setup` (or in `~/.kerykon/.env`).
3. Start the bot:
~~~bash
kerykon bot
~~~

## Claude Code & OpenAI Codex (MCP)
Expose Kerykon's memory vault, skills, and tools directly inside Claude Code or Codex:
~~~bash
claude mcp add kerykon -- kerykon mcp
codex mcp add kerykon -- kerykon mcp
~~~

## Slash Commands
- `/brief` · `/triage` — Priority summary of unread messages and queued reply drafts
- `/delegate <task>` — Offload research or summaries to a fast worker subagent
- `/remember <key=value>` · `/recall <query>` · `/forget <query>` — Manage long-term memory
- `/vault` · `/entities` — View SQLite FTS5 vault stats and saved profiles
- `/skills [filter]` · `/read <skill>` — Browse or inspect your 100+ markdown skills
- `/drafts` · `/approve <id>` · `/reject <id>` — Review and dispatch outgoing replies
- `/routines` · `/compact` · `/cost` · `/personality <mode>` · `/clear` · `/help` · `quit`

## Data Layout (`~/.kerykon/`)
- `.env` — API keys and channel config (never committed to Git)
- `SOUL.md`, `USER.md`, `MEMORY.md` — Editable persona, profile, and top facts
- `kerykon.db` — SQLite WAL + FTS5 unlimited archive, history, drafts, routines, and token logs
- `skills/*.md` — Auto-seeded and custom reusable skills

## Updating
~~~bash
cd kerykon && git pull && pip install -e .
~~~
