## Quick Install (1 Line)

## Screenshots

<p align="center">
  <img src="assets/tui-v1-1-1.png" width="46%" alt="Kerykon v1.1.1 Termux TUI" />
  <img src="assets/web-ui.png" width="46%" alt="Kerykon Black/White/Red Web UI" />
</p>

```bash
curl -sSL [https://raw.githubusercontent.com/rezuca/kerykon/main/install.sh](https://raw.githubusercontent.com/rezuca/kerykon/main/install.sh) | bash
```


**Kerykon** is a 1-dependency (`httpx`) mobile-first Python CLI personal AI agent for Termux, Linux, macOS, and Windows. It includes **multi-model `20b`/`120b` smart routing** (with `429` auto-fallback and `gpt-oss-20b` auto-compaction), **self-writing skills (`auto_learn_skill` -> `auto_*.md`)** alongside 113+ lazy-loaded `SKILLS.md` skills, a **stdio MCP server (`kerykon mcp`)** for Claude Code & Codex, **`run_sandbox` / `/rollback` / `/heal`** guardrails, and **Telegram / WhatsApp** bot automation, live **Gmail IMAP/SMTP**, and 0-token **Termux:API** phone/SMS/voice controls backed by a local encrypted **KeryDB** vault.

<div align="center">

# Kerykon

<img src="assets/demo.png?v=2" width="420" alt="Kerykon CLI" />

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

**Kerykon** is an ultra-lightweight, mobile-first autonomous AI agent built by [Rezuca](https://github.com/rezuca) to bring Hermes-class memory, skills, subagents, and automation to **Android (Termux), Linux, macOS, Windows, and any \$5 VPS** — powered by just **one required dependency (`httpx`)**.

Unlike heavy desktop frameworks that choke on mobile or burn through API credits, Kerykon starts instantaneously, remembers your projects and conversations across sessions in a deduplicated **encrypted KeryDB** vault, and keeps token bills low over long runs through dynamic tool pruning, lazy skill loading, and automatic history compaction.

Use any OpenAI-compatible backend — **Groq** (default), OpenRouter, local `llama.cpp` (`127.0.0.1:8080`), or custom endpoints — with automatic `429` rate-limit fallback and zero vendor lock-in.

### Main Features
- **Zero-Bloat Speed:** Pure Python + `httpx` with no C++ build steps; launches in milliseconds on Termux and low-RAM VPS instances.
- **Persistent Multi-Tier Memory:** Combines `SOUL.md`, `USER.md`, and `MEMORY.md` with an unlimited SQLite `FTS5` BM25 search archive for facts, entities, web fetches, and chat history.
- **102+ Cached Built-In Skills:** In-memory skill matcher injects only the top 8 relevant skills per turn — plus `save_skill` so Kerykon learns new workflows as you work.
- **44 Built-In Tools ([browse catalog](TOOLS.md)):** File editing, Git, HTTP/DNS checks, math, hashing, CSV, vault search, and routines — pruned dynamically per turn.
- **5-Layer Token & Cost Optimization:** Dynamic tool pruning, lazy skill injection, cheap `gpt-oss-20b` worker subagents (`/delegate`), automatic compaction (`/compact`), 0-token local cache, and clean 1-line offline/API error recovery.
- **24/7 Automation & Messaging:** Built-in background routine scheduler (`/routines`), Telegram control bot (`kerykon bot`), WhatsApp webhook bridge, and human-in-the-loop `/drafts` + `/approve` safety gates.
- **MCP Native:** Plug Kerykon's memory vault and tools straight into **Claude Code** and **OpenAI Codex CLI** via `kerykon mcp`.

---

## Why Kerykon?

| Capability | How Kerykon Works |
|---|---|
| **A real terminal interface** | 24-bit RGB gradient TUI with custom 3D beveled header, Braille spinner, live token meter, and zero-wrap mobile layout. |
| **Lives where you do** | Run interactively in Termux/SSH, control 24/7 via **Telegram Bot** (`kerykon bot`), or bridge **WhatsApp** via webhook. |
| **A closed memory loop** | Multi-tier vault (`SOUL.md`, `USER.md`, `MEMORY.md`) + deduplicated **encrypted KeryDB** BM25 search for facts, entities, and full chat archives. |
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
- `skills/*.md` — 102+ auto-seeded skills plus your own custom skills ([browse full catalog](SKILLS.md)).

## Security & Human-in-the-Loop

- **Draft-first messaging:** Outgoing WhatsApp/Telegram replies queue in `/drafts` and never send until you explicitly run `/approve <id>`.
- **Loop guard:** Blocks repeated identical tool calls in the same turn to prevent runaway API loops.
- **Shell safety:** Blocks destructive root-level shell commands automatically.

## Community & Support

- **Instagram:** [@rezucai](https://instagram.com/rezucai)
- **YouTube:** [@kerykon](https://youtube.com/@kerykon)
- **Support:** [support.zenx@gmail.com](mailto:support.zenx@gmail.com)
- **GitHub:** [rezuca/kerykon](https://github.com/rezuca/kerykon)

## Benchmarks (Measured on Android Termux)

| Metric | Kerykon |
|---|---|
| **Cold Module Startup** | `414.4 ms` |
| **Peak RSS Memory** | `31.5 MB` |
| **Required Dependencies** | `1` (`httpx` + Python stdlib) |
| **Simple Turn Latency** | `0.8s – 1.1s` (~1K prompt tokens) |
| **Tools / Skills** | `46` pruned tools · `102+` cached skills |

## License

MIT — see [LICENSE](LICENSE). Built by **Rishad Alam ([rezuca](https://github.com/rezuca))**.

## Always-On Gateway & Control UI

Run `kerykon gateway` and open `http://127.0.0.1:18789/ui` for the Web Control UI, `@coder`/`@ops`/`@researcher` routing, `HEARTBEAT.md` check-ins, `/approve`, and Telegram/Discord/Slack/ntfy.sh alerts.

## Full Stack & Benchmarks (Tested on Android Termux)

| Metric | Measured Result |
| :--- | :--- |
| **Core Dependencies** | `1` (`httpx`) |
| **Cold Import / Boot** | `510 ms` |
| **SQLite FTS5+WAL Vault** | `166` entries (`276 KB`) |
| **Single-Agent `/ask`** | `2.03s` |
| **Parallel `@coder+@researcher`** | `0.75s` |

### Capabilities
- **Gateway & Frosted-Glass PWA (`/ui`):** Real-time SSE token streaming, voice mic input, searchable SQLite chat history, remote `/approve`, `HEARTBEAT.md` editor, and `.env` Config modal.
- **Multi-Agent Routing:** `@coder`, `@ops`, `@researcher`, `@a+@b`, and `@all` parallel fan-out.
- **Channels:** Two-way Telegram, Discord (Gateway v10), Slack (Socket Mode), WhatsApp (Meta Cloud & QR bridge), Signal (`signal-cli`), macOS iMessage, and `ntfy.sh`.
- **Skills, Models & Safety:** `kerykon skill add/import/search`, `kerykon migrate` (OpenClaw/Hermes), `kerykon model` switcher, `browse_page`, `/rollback` file undo, pairing mode, `bwrap` sandbox, and 24/7 `Dockerfile`.

## What's New in v1.1.1

- **KeryDB Storage** — Migrated from SQLite to KeryDB, a zero-dependency single-file encrypted embedded database with WAL crash recovery, BM25 vault search, and O(1) reply caching.
- **Zero-Token Android Controls (Termux:API)** — Instant local shortcuts with no LLM tokens spent:
  - `call <name|num>` & `calls` — Dial contacts/numbers and view recent call logs
  - `sms` & `sms <name|num> <msg>` — Read latest inbox or send SMS directly
  - `sms tr <lang>` & `callscript <lang> <goal>` — Translate SMS and generate natural call scripts
  - `say <lang> <text>` & `listen` — Non-blocking multilingual TTS (Hindi, Bengali, English, Urdu, Tamil, Telugu, Spanish, French, Arabic, Japanese) and mic speech-to-text
  - `morning` — 1-tap brief combining battery, recent calls, SMS, and unread Gmail
  - `voice` — Hands-free mic loop (speak → reply → speaks back; say `stop` to exit)
  - `battery`, `torch on|off`, `vol <0-15>`, `notify`, `buzz`, `clip`, and natural phrasing (`"who called me?"`, `"what's my battery?"`, `"read my texts"`)
- **Live Gmail (IMAP/SMTP)** — Native read/send support in `SocialHub` using Python stdlib.
- **Refreshed TUI** — Midnight Violet 3-tier chat cards (dark input → lighter reply → dark token meter), tighter spacing, and `v1.1.1` banner.
- **113+ Skills** — Added 10 new skills covering phone automation, multilingual calling, morning briefs, KeryDB ops, voice notes, short video scripts, releases, and Hinglish/Banglish replies.

## Web UI & Local Controls

- **Embedded 3-pane workspace** (`http://127.0.0.1:18789/ui`): matte black, white, and red UI with frosted-glass composer, searchable & categorized **Skills** pills, and a masked **System → Config** secrets toggle.
- **Responsive phone layout**: auto-collapses into full-width chat with slide-out drawers at `<= 1024px` (including landscape phones) and Android swipe-back panel handling.
- **Zero-token local router** (`kerykon/jarvis.py`): compound phone commands (`check battery and read last 3 sms`), natural SMS queries, and instant Android app launching (`open yt`, `play lofi on yt`, `open camera`, URLs).
- **Native Termux:API voice endpoints**: `POST /listen` (`termux-speech-to-text`) and `POST /speak` (`termux-tts-speak`), plus live KeryDB `kb` reporting in `GET /health` and low-battery alerts in `_heartbeat_loop()`.
- **Optional Twilio VoIP bridge** (`kerykon/voip.py`): outbound TwiML `<Say>` calls when `TWILIO_SID`, `TWILIO_AUTH_TOKEN`, and `TWILIO_FROM` are configured in `~/.kerykon/.env`.
