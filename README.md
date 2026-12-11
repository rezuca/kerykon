<div align="center">

# Kerykon

<img src="assets/demo.png" width="420" alt="Kerykon CLI" />

**Rezuca · Personal AI Agent**

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT" /></a>
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-3776AB.svg" alt="Python 3.10+" /></a>
  <a href="#installation"><img src="https://img.shields.io/badge/Platform-Termux%20%7C%20Linux%20%7C%20macOS%20%7C%20Windows-6366F1.svg" alt="Platforms" /></a>
  <a href="#claude-code--openai-codex-mcp"><img src="https://img.shields.io/badge/MCP-Claude%20Code%20%26%20Codex-8242F5.svg" alt="MCP Ready" /></a>
  <a href="https://github.com/rezuca"><img src="https://img.shields.io/badge/Built%20by-Rezuca-2E24FF.svg" alt="Built by Rezuca" /></a>
  <a href="https://instagram.com/rezucai"><img src="https://img.shields.io/badge/Instagram-%40rezucai-E4405F.svg" alt="Instagram @rezucai" /></a>
  <a href="https://youtube.com/@kerykon"><img src="https://img.shields.io/badge/YouTube-%40kerykon-FF0000.svg" alt="YouTube @kerykon" /></a>
</p>

</div>

**Kerykon** is a fast, mobile-first autonomous AI agent built to run natively on **Android (Termux), Linux, macOS, Windows, and any \$5 VPS** with only **one required dependency (`httpx`)**.

Use any OpenAI-compatible provider — **Groq** (default), OpenRouter, local `llama.cpp` (`127.0.0.1:8080`), or your own endpoint — with automatic `429` rate-limit fallback and zero framework bloat.

---

## Why Kerykon?

| Capability | How Kerykon Works |
|---|---|
| **A real terminal interface** | 24-bit RGB gradient TUI with custom 3D beveled header, Braille spinner, live token meter, and zero-wrap mobile layout. |
| **Lives where you do** | Run interactively in Termux/SSH, control 24/7 via **Telegram Bot** (`kerykon bot`), or bridge **WhatsApp** via webhook. |
| **A closed memory loop** | Multi-tier vault (`SOUL.md`, `USER.md`, `MEMORY.md`) + deduplicated **SQLite WAL + FTS5** BM25 search for facts, entities, and full chat archives. |
| **100+ cached skills** | 102+ built-in Markdown skills with an in-memory index that injects only the top 8 matched skills per turn. |
| **Delegates & parallelizes** | Spawn fast worker subagents (`/delegate`) on cheaper models (`gpt-oss-20b`) and run unattended background routines (`/routines`). |
| **Token-smart by design** | Dynamic tool pruning (sends only 3–6 needed tools/turn), auto-compaction of old turns, and zero-token local slash commands. |
| **Runs anywhere** | Zero C++ builds. Starts instantly on an Android phone in Termux or runs 24/7 on a 512 MB Linux VPS. |

---

## Installation

### Android (Termux)
Install Termux from F-Droid, then run:
~~~bash
pkg update && pkg upgrade -y
pkg install python git -y
git clone https://github.com/rezuca/kerykon.git
cd kerykon
./install.sh
~~~

### Linux & macOS
~~~bash
git clone https://github.com/rezuca/kerykon.git
cd kerykon
./install.sh
~~~

### Windows (PowerShell)
Requires Python 3.10+ and Git on `PATH`:
~~~powershell
git clone https://github.com/rezuca/kerykon.git
cd kerykon
.\install.ps1
~~~

### 24/7 VPS Hosting (Ubuntu / Debian)
Runs comfortably on any \$4–\$5/month (512 MB RAM) VPS:
~~~bash
git clone https://github.com/rezuca/kerykon.git && cd kerykon && ./install.sh
kerykon setup
# Keep the Telegram bot & background routines running 24/7:
nohup kerykon bot > ~/.kerykon/bot.log 2>&1 &
~~~

---

## Getting Started

~~~bash
kerykon setup    # Interactive wizard: API key, model, Telegram & bridge config
kerykon          # Launch the interactive CLI
kerykon bot      # Start the 24/7 Telegram control bot
kerykon mcp      # Start the stdio MCP server
kerykon doctor   # Verify Python, httpx, DB, skills, and env health
~~~

Update anytime with:
~~~bash
cd ~/kerykon && git pull && pip install -e .
~~~

---

## CLI & Command Quick Reference

| Action | Command |
|---|---|
| **Inbox priority brief** | `/brief` |
| **Rank urgent messages & draft replies** | `/triage` |
| **Run fast worker subagent** | `/delegate <task>` |
| **Save durable fact** | `/remember <key=value>` |
| **Search memory & FTS5 archive** | `/recall <query>` |
| **Remove a saved fact** | `/forget <query>` |
| **View vault & DB stats** | `/vault` · `/entities` |
| **Browse / read skills** | `/skills [filter]` · `/read <skill>` |
| **Review & send queued drafts** | `/drafts` · `/approve <id>` · `/reject <id>` |
| **Background schedules** | `/routines` |
| **Compress old chat history** | `/compact` |
| **Token & API cost breakdown** | `/cost` |
| **Switch agent persona** | `/personality <default\|concise\|coder\|marketer\|coach>` |
| **Clear active chat (keeps Vault)** | `/clear` · `quit` |

---

## Claude Code & OpenAI Codex (MCP)

Expose Kerykon's memory vault, skills, and tools directly inside Claude Code or Codex:
~~~bash
claude mcp add kerykon -- kerykon mcp
codex mcp add kerykon -- kerykon mcp
~~~

---

## Architecture & Data Layout (`~/.kerykon/`)

- `.env` — API keys and channel tokens (see `.env.example`; never committed to Git).
- `SOUL.md` — Core agent behavior and safety rules.
- `USER.md` — Owner profile and preferences.
- `MEMORY.md` — Auto-synced top-priority facts.
- `kerykon.db` — SQLite (`WAL` + `FTS5`) storing facts, entities, SHA-256 deduplicated archives, chat history, drafts, routines, and token logs.
- `skills/*.md` — 102+ auto-seeded skills plus your own custom skills.

## Security & Human-in-the-Loop

- **Draft-first messaging:** Outgoing WhatsApp/Telegram replies queue in `/drafts` and never send until you explicitly run `/approve <id>`.
- **Loop guard:** Blocks repeated identical tool calls in the same turn to prevent runaway API loops.
- **Shell safety:** Blocks destructive root-level shell commands automatically.

## Community & Support

- **Instagram:** [@rezucai](https://instagram.com/rezucai)
- **YouTube:** [@kerykon](https://youtube.com/@kerykon)
- **Support:** [support.zenx@gmail.com](mailto:support.zenx@gmail.com)
- **GitHub:** [rezuca/kerykon](https://github.com/rezuca/kerykon)

## License

MIT — see [LICENSE](LICENSE). Built by **Rishad Alam ([rezuca](https://github.com/rezuca))**.
