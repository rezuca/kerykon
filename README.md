# Kerykon

**Rezuca · Personal AI Agent** — a fast, mobile-first autonomous CLI agent built for Termux (Android), Linux, macOS, Windows, Claude Code, and Codex with only **one dependency (`httpx`)**.

## Highlights
- **Ultra-light & fast:** Pure Python + `httpx`, instant startup on phones and desktops.
- **100+ built-in skills:** Cached lazy matching injects only the top 8 skills per turn.
- **Hermes-style memory vault:** `SOUL.md`, `USER.md`, `MEMORY.md`, plus a deduplicated SQLite `WAL` + `FTS5` archive with structured facts and entities.
- **Low API cost:** Dynamic tool pruning, automatic `429` fallback (`gpt-oss-120b` -> `gpt-oss-20b`), subagent delegation (`/delegate`), and automatic history compaction (`/compact`).
- **Human-in-the-loop safety:** Outgoing messages queue to `/drafts` until you `/approve <id>`.
- **Background routines & MCP:** Built-in scheduler (`/routines`), Telegram control bot (`kerykon bot`), and stdio MCP server (`kerykon mcp`).

## Quick Install

**Termux / macOS / Linux:**
~~~bash
git clone https://github.com/rezuca/kerykon.git
cd kerykon
./install.sh
~~~

**Windows (PowerShell):**
~~~powershell
git clone https://github.com/rezuca/kerykon.git
cd kerykon
.\install.ps1
~~~

## Usage
~~~bash
kerykon setup    # Configure API key & channels (~/.kerykon/.env)
kerykon          # Launch interactive CLI
kerykon bot      # Start Telegram control bot
kerykon doctor   # Run environment health check
~~~

## Claude Code & Codex (MCP)
~~~bash
claude mcp add kerykon -- kerykon mcp
codex mcp add kerykon -- kerykon mcp
~~~

## Key Slash Commands
- `/brief` · `/triage` — Summarize unread messages and draft replies
- `/delegate <task>` — Run a fast worker subagent
- `/remember <key=value>` · `/recall <query>` · `/forget <query>` · `/vault`
- `/skills [filter]` · `/read <skill>` · `/drafts` · `/approve <id>` · `/reject <id>`
- `/routines` · `/compact` · `/cost` · `/personality <mode>` · `quit`
