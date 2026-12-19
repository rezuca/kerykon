from urllib.parse import parse_qs, urlparse
import asyncio
import hmac
import json
import os
import time
from pathlib import Path
import httpx

from kerykon.core import (
    DB,
    HOME,
    SKILLS,
    HUB,
    CLOUD_MODEL,
    FALLBACK_MODEL,
    CLOUD_URL,
    ask,
    _scheduler,
    vault_stats,
    recall,
)
from kerykon.subagent import run_agents_parallel, run_subagent

_LOCKS: dict[str, asyncio.Lock] = {}

DEFAULT_HEARTBEAT = """# HEARTBEAT.md
Check if there are any pending drafts, overdue routines, or urgent reminders.
If nothing needs the user's attention right now, reply with exactly: HEARTBEAT_OK
"""

DEFAULT_AGENTS = {
    "coder.md": "You are Kerykon Coder. Write clean, minimal, bug-free code, commands, and patches. Prefer exact diffs and verification steps.",
    "researcher.md": "You are Kerykon Researcher. Synthesize concise, fact-checked answers with clear trade-offs and zero fluff.",
    "ops.md": "You are Kerykon Ops. Focus on Termux, Linux, git, process management, and safe reversible shell diagnostics.",
}

CONTROL_UI_HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover,interactive-widget=resizes-content" />
<title>Kerykon</title>
<link rel="manifest" href="/manifest.json" />
<link rel="icon" href="/icon.svg" />
<link rel="preconnect" href="https://fonts.googleapis.com" />
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;500&family=IBM+Plex+Sans:wght@400;500;600&family=Space+Grotesk:wght@500;600;700&display=swap" rel="stylesheet" />
<style>
  :root {
    --bg: #080808;
    --bg-rail: #050505;
    --bg-sidebar: #0b0b0b;
    --bg-panel: #080808;
    --bg-elev: #121212;
    --bg-active: #1a1a1a;
    --user-bubble: #1a1113;
    --user-bubble-border: rgba(230, 34, 67, 0.24);
    --line: rgba(255, 255, 255, 0.09);
    --line-strong: rgba(255, 255, 255, 0.18);
    --text: #ffffff;
    --text-dim: #a3a3a3;
    --text-muted: #6b6b6b;
    --accent: #e62243;
    --accent-soft: rgba(230, 34, 67, 0.14);
    --font-display: 'Space Grotesk', 'IBM Plex Sans', sans-serif;
    --font-sans: 'IBM Plex Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --font-mono: 'IBM Plex Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; -webkit-tap-highlight-color: transparent; }
  html, body { height: 100%; background: var(--bg); color: var(--text); font-family: var(--font-sans); font-size: 14px; line-height: 1.5; overflow: hidden; -webkit-font-smoothing: antialiased; }
  .shell { display: grid; grid-template-columns: 52px 236px minmax(0, 1fr) 360px; height: 100dvh; width: 100%; overflow: hidden; }
  .shell.hide-left { grid-template-columns: 52px 0px minmax(0, 1fr) 360px; }
  .shell.hide-right { grid-template-columns: 52px 236px minmax(0, 1fr) 0px; }
  .shell.hide-left.hide-right { grid-template-columns: 52px 0px minmax(0, 1fr) 0px; }

  .rail { background: var(--bg-rail); border-right: 1px solid var(--line); display: flex; flex-direction: column; align-items: center; padding: 7px 0 14px; gap: 6px; z-index: 30; }
  .rail-brand { width: 34px; height: 34px; border-radius: 8px; background: transparent; border: none; display: grid; place-items: center; cursor: pointer; margin-bottom: 14px; }
  .rail-brand:hover { background: var(--bg-active); }
  .rail-btn { width: 34px; height: 34px; border-radius: 8px; background: transparent; border: none; color: var(--text-muted); display: grid; place-items: center; cursor: pointer; transition: color 120ms ease, background 120ms ease; }
  .rail-btn:hover { color: var(--text); background: var(--bg-elev); }
  .rail-btn.active { color: var(--text); background: var(--bg-active); }
  .rail-spacer { flex: 1; }
  .avatar-chip { width: 28px; height: 28px; border-radius: 50%; background: #1a1a1a; border: 1px solid var(--line-strong); color: var(--text); font-size: 11px; font-weight: 600; display: grid; place-items: center; margin-top: 6px; cursor: pointer; }

  .sidebar { background: var(--bg-sidebar); border-right: 1px solid var(--line); display: flex; flex-direction: column; overflow: hidden; min-width: 0; }
  .sidebar-top { height: 48px; padding: 0 10px 0 14px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--line); flex-shrink: 0; }
  .owner-btn { background: transparent; border: none; color: var(--text); font-family: inherit; font-size: 13px; font-weight: 500; display: inline-flex; align-items: center; gap: 5px; cursor: pointer; padding: 4px 6px; margin-left: -6px; border-radius: 6px; }
  .owner-btn:hover { background: var(--bg-elev); }
  .sidebar-tools { display: flex; align-items: center; gap: 2px; }
  .icon-btn { width: 30px; height: 30px; border-radius: 7px; background: transparent; border: none; color: var(--text-muted); display: grid; place-items: center; cursor: pointer; transition: color 120ms ease, background 120ms ease; flex-shrink: 0; }
  .icon-btn:hover { color: var(--text); background: var(--bg-elev); }
  .sidebar-search { padding: 8px 10px 4px; display: none; }
  .sidebar-search.show { display: block; }
  .sidebar-search input, .field-input, .field-textarea { width: 100%; background: var(--bg-elev); border: 1px solid var(--line); border-radius: 7px; color: var(--text); font-family: var(--font-mono); font-size: 12px; padding: 7px 9px; outline: none; }
  .sidebar-search input:focus, .field-input:focus, .field-textarea:focus { border-color: var(--line-strong); }
  .field-textarea { min-height: 110px; resize: vertical; line-height: 1.45; }
  .thread-list { flex: 1; overflow-y: auto; padding: 10px 8px 16px; display: flex; flex-direction: column; gap: 2px; }
  .thread-empty { padding: 20px 12px; font-size: 12px; color: var(--text-muted); line-height: 1.5; }
  .thread-row { display: flex; align-items: center; gap: 4px; border-radius: 7px; padding-right: 4px; }
  .thread-row:hover { background: var(--bg-elev); }
  .thread-row.active { background: var(--bg-active); }
  .thread-item { flex: 1; min-width: 0; text-align: left; background: transparent; border: none; color: var(--text-dim); font-family: inherit; font-size: 13px; padding: 8px 6px 8px 10px; cursor: pointer; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .thread-row.active .thread-item, .thread-row:hover .thread-item { color: var(--text); }
  .thread-del { width: 24px; height: 24px; border: none; background: transparent; color: var(--text-muted); border-radius: 5px; cursor: pointer; display: grid; place-items: center; opacity: 0.7; }
  .thread-del:hover { color: var(--accent); background: rgba(230, 34, 67, 0.12); opacity: 1; }

  .chat-pane { display: flex; flex-direction: column; background: var(--bg); min-width: 0; overflow: hidden; position: relative; }
  .bg-lines { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; z-index: 0; opacity: 0.9; }
  .chat-header { height: 48px; padding: 0 14px; border-bottom: 1px solid var(--line); display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-shrink: 0; background: rgba(8, 8, 8, 0.78); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px); z-index: 12; }
  .chat-header-left { display: flex; align-items: center; gap: 8px; min-width: 0; }
  .chat-title { font-family: var(--font-display); font-size: 14px; font-weight: 600; letter-spacing: -0.015em; color: var(--text); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .chat-header-right { display: flex; align-items: center; gap: 2px; flex-shrink: 0; }
  .chat-scroll { flex: 1; overflow-y: auto; padding: 24px 24px 132px; -webkit-overflow-scrolling: touch; position: relative; z-index: 2; }
  .chat-stream { max-width: 680px; margin: 0 auto; display: flex; flex-direction: column; gap: 22px; min-height: 100%; }

  .empty-state { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 32px 12px 24px; gap: 10px; }
  .empty-title { font-family: var(--font-display); font-size: 26px; font-weight: 700; letter-spacing: -0.03em; color: var(--text); margin-top: 8px; }

  .msg-user-wrap { display: flex; flex-direction: column; align-items: flex-end; gap: 5px; }
  .msg-user { background: var(--user-bubble); border: 1px solid var(--user-bubble-border); color: var(--text); padding: 11px 15px; border-radius: 12px; max-width: 82%; font-size: 13.5px; line-height: 1.5; word-break: break-word; }
  .msg-meta-label { font-size: 11px; color: var(--text-muted); padding-right: 4px; }
  .msg-bot { display: flex; align-items: flex-start; gap: 12px; max-width: 94%; }
  .bot-avatar { width: 24px; height: 24px; flex-shrink: 0; margin-top: 2px; display: grid; place-items: center; }
  .bot-body { flex: 1; min-width: 0; font-size: 13.5px; line-height: 1.62; color: #dfdfdf; word-break: break-word; }
  .bot-body strong { color: #ffffff; font-weight: 600; }
  .bot-body code { font-family: var(--font-mono); font-size: 12px; color: #fff; background: var(--bg-elev); border: 1px solid var(--line); padding: 1px 5px; border-radius: 4px; }
  .bot-body pre { font-family: var(--font-mono); font-size: 11.5px; background: var(--bg-elev); border: 1px solid var(--line); border-radius: 8px; padding: 10px 12px; margin-top: 8px; overflow-x: auto; white-space: pre-wrap; color: #e5e5e5; }
  .bot-foot { margin-top: 7px; font-family: var(--font-mono); font-size: 10.5px; color: var(--text-muted); display: flex; align-items: center; gap: 10px; }
  .bot-foot button { background: transparent; border: none; color: var(--text-muted); font-family: inherit; font-size: 10.5px; cursor: pointer; padding: 2px 0; }
  .bot-foot button:hover { color: var(--text); }
  .typing-dots { display: inline-flex; gap: 4px; padding: 6px 0; }
  .typing-dots span { width: 5px; height: 5px; border-radius: 50%; background: var(--text-muted); animation: blink 1.1s infinite ease-in-out; }
  .typing-dots span:nth-child(2) { animation-delay: 0.16s; }
  .typing-dots span:nth-child(3) { animation-delay: 0.32s; }
  @keyframes blink { 0%, 80%, 100% { opacity: 0.25; } 40% { opacity: 1; } }

  .composer-wrap { position: absolute; left: 0; right: 0; bottom: 0; padding: 10px 20px; padding-bottom: max(16px, env(safe-area-inset-bottom)); background: linear-gradient(180deg, rgba(8, 8, 8, 0) 0%, rgba(8, 8, 8, 0.55) 45%, rgba(8, 8, 8, 0.85) 100%); pointer-events: none; z-index: 15; }
  .composer-outer { max-width: 680px; margin: 0 auto; position: relative; pointer-events: auto; }
  .quick-popover { position: absolute; left: 0; bottom: calc(100% + 8px); width: 224px; background: rgba(16, 16, 16, 0.90); backdrop-filter: blur(22px) saturate(160%); -webkit-backdrop-filter: blur(22px) saturate(160%); border: 1px solid var(--line-strong); border-radius: 12px; padding: 6px; display: none; flex-direction: column; gap: 2px; box-shadow: 0 18px 40px rgba(0, 0, 0, 0.6); z-index: 25; }
  .quick-popover.open { display: flex; }
  .popover-item { width: 100%; text-align: left; background: transparent; border: none; color: var(--text-dim); font-family: inherit; font-size: 12.5px; padding: 8px 10px; border-radius: 7px; cursor: pointer; display: flex; align-items: center; justify-content: space-between; }
  .popover-item:hover { background: rgba(255, 255, 255, 0.08); color: var(--text); }
  .popover-item span { font-family: var(--font-mono); font-size: 10.5px; color: var(--text-muted); }

  .composer { background: rgba(18, 18, 18, 0.62); backdrop-filter: blur(24px) saturate(165%); -webkit-backdrop-filter: blur(24px) saturate(165%); border: 1px solid rgba(255, 255, 255, 0.16); border-radius: 16px; padding: 11px 11px 9px 14px; display: flex; flex-direction: column; gap: 8px; box-shadow: 0 12px 32px rgba(0, 0, 0, 0.52); transition: border-color 140ms ease, background 140ms ease; }
  .composer:focus-within { border-color: rgba(255, 255, 255, 0.30); background: rgba(20, 20, 20, 0.74); }
  .composer input { width: 100%; background: transparent; border: none; outline: none; color: var(--text); font-family: inherit; font-size: 14px; padding: 2px; }
  .composer input::placeholder { color: #858585; }
  .composer-bar { display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-wrap: nowrap; }
  .bar-group { display: flex; align-items: center; gap: 3px; min-width: 0; }
  .select-chip { background: transparent; border: none; color: var(--text-dim); font-family: inherit; font-size: 12px; font-weight: 500; padding: 5px 8px; border-radius: 7px; display: inline-flex; align-items: center; gap: 4px; cursor: pointer; white-space: nowrap; }
  .select-chip:hover { background: rgba(255, 255, 255, 0.08); color: var(--text); }
  .send-circle { width: 30px; height: 30px; border-radius: 50%; border: 1px solid rgba(255, 255, 255, 0.22); background: rgba(255, 255, 255, 0.06); color: #fff; display: grid; place-items: center; cursor: pointer; flex-shrink: 0; transition: background 140ms ease, border-color 140ms ease; }
  .send-circle:hover, .composer.has-text .send-circle { background: var(--accent); border-color: var(--accent); }
  .mic-active { color: #fff !important; background: var(--accent) !important; animation: micPulse 1.2s infinite ease-in-out; }
  @keyframes micPulse { 0%, 100% { box-shadow: 0 0 0 0 rgba(230, 34, 67, 0.5); } 50% { box-shadow: 0 0 0 6px rgba(230, 34, 67, 0); } }

  .right-pane { background: var(--bg-panel); border-left: 1px solid var(--line); display: flex; flex-direction: column; overflow: hidden; min-width: 0; }
  .right-tabs { height: 48px; padding: 0 12px; border-bottom: 1px solid var(--line); display: flex; align-items: center; justify-content: space-between; gap: 6px; flex-shrink: 0; }
  .tab-strip { display: flex; align-items: center; gap: 4px; overflow-x: auto; scrollbar-width: none; }
  .pane-tab { background: transparent; border: 1px solid transparent; color: var(--text-muted); font-family: inherit; font-size: 12.5px; font-weight: 500; padding: 5px 10px; border-radius: 7px; cursor: pointer; white-space: nowrap; }
  .pane-tab:hover { color: var(--text-dim); }
  .pane-tab.active { background: var(--bg-elev); border-color: var(--line); color: var(--text); }
  .right-body { flex: 1; overflow-y: auto; padding: 18px 16px 24px; display: flex; flex-direction: column; gap: 18px; }

  .kpi-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 10px; }
  .kpi-card { border: 1px solid var(--line); border-radius: 10px; padding: 13px 14px; }
  .kpi-label { font-size: 11.5px; color: var(--text-dim); }
  .kpi-value { font-family: var(--font-display); font-size: 26px; font-weight: 700; letter-spacing: -0.03em; font-variant-numeric: tabular-nums; color: #fff; margin-top: 6px; line-height: 1.1; }
  .kpi-sub { font-size: 11px; color: var(--text-muted); margin-top: 6px; font-family: var(--font-mono); }
  .section-head { font-size: 12.5px; font-weight: 600; color: var(--text); margin-bottom: 10px; display: flex; align-items: center; justify-content: space-between; }
  .section-head span { font-family: var(--font-mono); font-size: 10.5px; font-weight: 400; color: var(--text-muted); }

  .draft-item { border: 1px solid var(--line); border-radius: 9px; padding: 10px 11px; display: flex; flex-direction: column; gap: 8px; background: var(--bg-elev); }
  .draft-actions { display: flex; gap: 6px; }
  .btn-save { background: var(--accent); border: none; color: #fff; font-family: inherit; font-size: 11.5px; font-weight: 600; padding: 6px 12px; border-radius: 6px; cursor: pointer; }
  .btn-outline { background: transparent; border: 1px solid var(--line-strong); color: var(--text-dim); font-family: inherit; font-size: 11.5px; padding: 6px 11px; border-radius: 6px; cursor: pointer; }
  .btn-outline:hover { color: var(--text); background: var(--bg-elev); }

  .note-box { border: 1px solid var(--line-strong); border-radius: 9px; padding: 11px 12px; background: var(--bg-elev); font-size: 11.5px; color: var(--text-dim); line-height: 1.5; }
  .note-box strong { display: block; color: var(--text); font-size: 12px; margin-bottom: 4px; }
  .field-label { display: block; font-family: var(--font-mono); font-size: 10.5px; color: var(--text-muted); margin-bottom: 5px; }
  .mobile-backdrop { display: none; position: fixed; inset: 0; background: rgba(0, 0, 0, 0.65); backdrop-filter: blur(4px); z-index: 25; }
  .toast { position: fixed; left: 50%; bottom: 112px; transform: translate(-50%, 8px); background: rgba(24, 24, 24, 0.94); border: 1px solid var(--line-strong); color: var(--text); font-size: 12px; padding: 7px 13px; border-radius: 999px; opacity: 0; pointer-events: none; transition: opacity 160ms ease, transform 160ms ease; z-index: 90; white-space: nowrap; }
  .toast.show { opacity: 1; transform: translate(-50%, 0); }

  @media (max-width: 1080px) {
    .shell, .shell.hide-left { grid-template-columns: 52px 210px minmax(0, 1fr) 310px; }
    .shell.hide-right { grid-template-columns: 52px 210px minmax(0, 1fr) 0px; }
  }
  @media (max-width: 1024px) {
    .shell, .shell.hide-left, .shell.hide-right, .shell.hide-left.hide-right { grid-template-columns: 1fr; }
    .rail { display: none; }
    .sidebar { position: fixed; top: 0; left: 0; bottom: 0; width: 268px; z-index: 40; transform: translateX(-100%); transition: transform 220ms cubic-bezier(0.22, 1, 0.36, 1); }
    .sidebar.mobile-open { transform: translateX(0); }
    .right-pane { position: fixed; top: 0; right: 0; bottom: 0; width: min(340px, 92vw); z-index: 40; transform: translateX(100%); transition: transform 220ms cubic-bezier(0.22, 1, 0.36, 1); }
    .right-pane.mobile-open { transform: translateX(0); }
    .mobile-backdrop.open { display: block; }
    .chat-scroll { padding: 16px 14px 136px; }
    .composer-wrap { padding: 8px 12px max(14px, env(safe-area-inset-bottom)); }
    .msg-user { max-width: 88%; }
  }
#composerInput::-webkit-search-cancel-button{display:none;}

/* Keep send button cleanly inside composer on phone & landscape 3-pane */
.composer { overflow: hidden; }
.composer-tools, .composer-right { min-width: 0; gap: 4px !important; }
@media (max-width: 900px) {
  .live-label, .composer-status { display: none !important; }
  #liveVoiceBtn { padding: 3px 8px !important; font-size: 10.5px !important; margin-right: 2px !important; }
}


#composerForm .live-label { display: none !important; }
#composerForm { overflow: hidden; }
</style>
</head>
<body>
<div class="shell" id="shell">
  <nav class="rail" aria-label="Workspace navigation">
    <button class="rail-brand" id="railHome" type="button" title="Kerykon">
      <svg width="22" height="19" viewBox="0 0 7 6" aria-hidden="true"><path fill="#ffffff" d="M1 0h1v1H1zM5 0h1v1H5zM1 1h5v1H1zM1 2h1v1H1zM3 2h1v1H3zM5 2h1v1H5zM0 3h7v1H0zM1 4h5v1H1zM1 5h1v1H1zM5 5h1v1H5z"/></svg>
    </button>
    <button class="rail-btn active" id="railChats" type="button" title="Chats"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"/></svg></button>
    <button class="rail-btn" id="railSkills" type="button" title="Skills"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/></svg></button>
    <button class="rail-btn" id="railDash" type="button" title="Dashboard"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></svg></button>
    <button class="rail-btn" id="railSystem" type="button" title="System"><svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg></button>
    <div class="rail-spacer"></div>
    <button class="avatar-chip" id="avatarBtn" type="button" title="Kerykon">K</button>
  </nav>

  <aside class="sidebar" id="sidebar" aria-label="Sessions">
    <div class="sidebar-top">
      <button class="owner-btn" id="personaFilterBtn" type="button"><span id="personaFilterLabel">All sessions</span></button>
      <div class="sidebar-tools">
        <button class="icon-btn" id="toggleSearchBtn" type="button" title="Filter"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M3 6h18"/><path d="M7 12h10"/><path d="M10 18h4"/></svg></button>
        <button class="icon-btn" id="newChatBtn" type="button" title="New chat"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M12 5v14"/><path d="M5 12h14"/></svg></button>
      </div>
    </div>
    <div class="sidebar-search" id="sidebarSearchWrap"><input id="sidebarSearchInput" type="text" placeholder="Filter chats..." /></div>
    <div class="thread-list" id="threadList"></div>
  </aside>

  <main class="chat-pane">
    <svg class="bg-lines" viewBox="0 0 1200 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true">
      <defs><pattern id="fineGrid" width="80" height="80" patternUnits="userSpaceOnUse"><path d="M 80 0 L 0 0 0 80" fill="none" stroke="rgba(255,255,255,0.032)" stroke-width="1"/></pattern></defs>
      <rect width="1200" height="900" fill="url(#fineGrid)"/>
      <line x1="-60" y1="860" x2="720" y2="-60" stroke="rgba(255,255,255,0.085)" stroke-width="1"/>
      <line x1="420" y1="960" x2="1280" y2="40" stroke="rgba(255,255,255,0.07)" stroke-width="1"/>
      <line x1="120" y1="-40" x2="1120" y2="960" stroke="rgba(255,255,255,0.045)" stroke-width="1"/>
      <circle cx="600" cy="430" r="210" fill="none" stroke="rgba(255,255,255,0.065)" stroke-width="1"/>
      <circle cx="600" cy="430" r="340" fill="none" stroke="rgba(255,255,255,0.035)" stroke-width="1" stroke-dasharray="6 10"/>
      <line x1="600" y1="160" x2="600" y2="195" stroke="rgba(255,255,255,0.16)" stroke-width="1"/>
      <line x1="600" y1="665" x2="600" y2="700" stroke="rgba(255,255,255,0.16)" stroke-width="1"/>
      <line x1="330" y1="430" x2="365" y2="430" stroke="rgba(255,255,255,0.16)" stroke-width="1"/>
      <line x1="835" y1="430" x2="870" y2="430" stroke="rgba(255,255,255,0.16)" stroke-width="1"/>
    </svg>

    <header class="chat-header">
      <div class="chat-header-left">
        <button class="icon-btn" id="toggleLeftBtn" type="button" title="Toggle sidebar"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M9 3v18"/></svg></button>
        <span class="chat-title" id="chatTitle">New chat</span>
      </div>
      <div class="chat-header-right">
        <button class="icon-btn" id="headerNewBtn" type="button" title="New chat"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8"><path d="M12 5v14"/><path d="M5 12h14"/></svg></button>
        <button class="icon-btn" id="toggleRightBtn" type="button" title="Toggle panel"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><rect width="18" height="18" x="3" y="3" rx="2"/><path d="M15 3v18"/></svg></button>
      </div>
    </header>

    <div class="chat-scroll" id="chatScroll">
      <div class="chat-stream" id="chatStream"></div>
    </div>

    <div class="composer-wrap">
      <div class="composer-outer">
        <div class="quick-popover" id="quickPopover">
          <button class="popover-item" data-insert="morning brief" type="button">Morning brief <span>0 tok</span></button>
          <button class="popover-item" data-insert="summarise my emails" type="button">Summarise Gmail <span>IMAP</span></button>
          <button class="popover-item" data-insert="battery" type="button">Battery status <span>API</span></button>
          <button class="popover-item" data-insert="/vault" type="button">Vault status <span>KeryDB</span></button>
        </div>
        <form class="composer" id="composerForm" autocomplete="off">
          <input id="composerInput" type="search" name="k_msg" autocomplete="new-password" enterkeyhint="send" placeholder="Message Kerykon..." aria-label="Message Kerykon" />
          <div class="composer-bar">
            <div class="bar-group">
              <button class="icon-btn" id="quickPlusBtn" type="button" title="Quick commands"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 5v14"/><path d="M5 12h14"/></svg></button>
              <button class="select-chip" id="agentCycleBtn" type="button" title="Switch agent"><span id="agentLabel">default</span><svg width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="m6 9 6 6 6-6"/></svg></button>
            </div>
            <div class="bar-group">
              <span class="select-chip" id="statusBadge" style="cursor:default;color:var(--text-muted);font-family:var(--font-mono);font-size:11px;">connecting</span>
              <button class="icon-btn" id="micBtn" type="button" title="Voice input"><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" x2="12" y1="19" y2="22"/></svg></button>
              <button class="send-circle" id="sendBtn" type="submit" title="Send"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M12 19V5"/><path d="m5 12 7-7 7 7"/></svg></button>
            </div>
          </div>
        </form>
      </div>
    </div>
  </main>

  <aside class="right-pane" id="rightPane" aria-label="Inspector">
    <div class="right-tabs">
      <div class="tab-strip">
        <button class="pane-tab active" data-tab="dashboard" type="button">Dashboard</button>
        <button class="pane-tab" data-tab="skills" type="button">Skills</button>
        <button class="pane-tab" data-tab="system" type="button">System</button>
      </div>
      <button class="icon-btn" id="closeRightBtn" type="button" title="Close panel"><svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"><path d="M18 6 6 18"/><path d="m6 6 12 12"/></svg></button>
    </div>
    <div class="right-body" id="rightBody"></div>
  </aside>
</div>

<div class="mobile-backdrop" id="mobileBackdrop"></div>
<div class="toast" id="toast" role="status" aria-live="polite"></div>

<script>
(() => {
  const qs = new URLSearchParams(location.search);
  if (qs.get('token')) {
    try { localStorage.setItem('k_tok', qs.get('token')); } catch (_) {}
  }
  const getTok = () => { try { return localStorage.getItem('k_tok') || ''; } catch (_) { return ''; } };
  const hdr = () => {
    const h = { 'Content-Type': 'application/json' };
    const t = getTok();
    if (t) h['Authorization'] = 'Bearer ' + t;
    return h;
  };
  const sidKey = 'k_sid';
  let sessionId = '';
  try {
    sessionId = localStorage.getItem(sidKey) || ('s_' + Math.random().toString(36).slice(2, 10));
    localStorage.setItem(sidKey, sessionId);
  } catch (_) { sessionId = 's_local'; }

  const state = {
    agent: '',
    agents: [''],
    vaultTotal: 0,
    vaultKb: null,
    skills: [],
    drafts: [],
    threads: [],
    activeThreadId: null,
    activeTab: 'dashboard',
    busy: false,
    listening: false,
    recognition: null
  };

  try {
    const saved = JSON.parse(localStorage.getItem('k_threads_v2') || '[]');
    if (Array.isArray(saved)) state.threads = saved;
  } catch (_) {}

  const shell = document.getElementById('shell');
  const sidebar = document.getElementById('sidebar');
  const rightPane = document.getElementById('rightPane');
  const mobileBackdrop = document.getElementById('mobileBackdrop');
  const threadList = document.getElementById('threadList');
  const chatTitle = document.getElementById('chatTitle');
  const chatScroll = document.getElementById('chatScroll');
  const chatStream = document.getElementById('chatStream');
  const rightBody = document.getElementById('rightBody');
  const composerForm = document.getElementById('composerForm');
  const composerInput = document.getElementById('composerInput');
  const agentLabel = document.getElementById('agentLabel');
  const statusBadge = document.getElementById('statusBadge');
  const quickPopover = document.getElementById('quickPopover');
  const micBtn = document.getElementById('micBtn');
  const toastEl = document.getElementById('toast');
  const isMobile = () => window.matchMedia('(max-width: 1024px)').matches;

  const esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const fmtKb = kb => Number.isFinite(Number(kb)) ? `${Number(kb).toFixed(1)} KB` : 'KeryDB';

  function md(src) {
    let h = esc(src || '');
    h = h.replace(/```([\s\S]*?)```/g, (_, c) => `<pre>${c.trim()}</pre>`);
    h = h.replace(/`([^`]+)`/g, '<code>$1</code>');
    h = h.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    h = h.replace(/\n/g, '<br>');
    return h;
  }

  let toastTimer = null;
  function toast(msg) {
    toastEl.textContent = msg;
    toastEl.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => toastEl.classList.remove('show'), 2200);
  }

  function mascotSvg(size) {
    return `<svg width="${size}" height="${Math.round(size * 0.86)}" viewBox="0 0 7 6" aria-hidden="true"><path fill="#ffffff" d="M1 0h1v1H1zM5 0h1v1H5zM1 1h5v1H1zM1 2h1v1H1zM3 2h1v1H3zM5 2h1v1H5zM0 3h7v1H0zM1 4h5v1H1zM1 5h1v1H1zM5 5h1v1H5z"/></svg>`;
  }

  function persistThreads() {
    try { localStorage.setItem('k_threads_v2', JSON.stringify(state.threads.slice(0, 30))); } catch (_) {}
  }

  function getActiveThread() {
    return state.threads.find(t => t.id === state.activeThreadId) || null;
  }

  function hasOpenMobile() {
    return sidebar.classList.contains('mobile-open') || rightPane.classList.contains('mobile-open') || quickPopover.classList.contains('open');
  }
  function pushPanelState() {
    if (isMobile() && !(history.state && history.state.kPanel)) {
      history.pushState({ kPanel: true }, '');
    }
  }
  function closeMobile(fromPop) {
    const wasOpen = hasOpenMobile();
    sidebar.classList.remove('mobile-open');
    rightPane.classList.remove('mobile-open');
    quickPopover.classList.remove('open');
    mobileBackdrop.classList.remove('open');
    if (wasOpen && !fromPop && history.state && history.state.kPanel) {
      history.back();
    }
  }
  window.addEventListener('popstate', () => {
    if (hasOpenMobile()) closeMobile(true);
  });

  function copyText(txt) {
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(txt).then(() => toast('Copied')).catch(() => fallbackCopy(txt));
    } else fallbackCopy(txt);
  }
  function fallbackCopy(txt) {
    const ta = document.createElement('textarea');
    ta.value = txt; ta.style.position = 'fixed'; ta.style.opacity = '0';
    document.body.appendChild(ta); ta.select();
    try { document.execCommand('copy'); toast('Copied'); } catch (_) {}
    document.body.removeChild(ta);
  }
  async function speakText(txt) {
    const clean = (txt || '').replace(/[\u{1F300}-\u{1FAFF}]/gu, '').replace(/\s+/g, ' ').trim();
    if (!clean) return;
    toast('Speaking…');
    try {
      const r = await fetch('/speak', {
        method: 'POST',
        headers: hdr(),
        body: JSON.stringify({ text: clean.slice(0, 500) })
      });
      if (!r.ok) toast('Speak error ' + r.status);
    } catch (_) {
      toast('Speak failed');
    }
  }

  async function refreshHealth() {
    try {
      const r = await fetch('/health');
      if (!r.ok) throw new Error();
      const h = await r.json();
      state.vaultTotal = (h.vault && Number.isFinite(Number(h.vault.total))) ? Number(h.vault.total) : 0;
      state.vaultKb = (h.vault && Number.isFinite(Number(h.vault.kb))) ? Number(h.vault.kb) : null;
      state.agents = ['', ...(h.agents || [])];
      statusBadge.textContent = 'live';
      statusBadge.style.color = '#a3a3a3';
      const dr = await fetch('/drafts', { headers: hdr() });
      if (dr.ok) {
        const j = await dr.json();
        state.drafts = j.drafts || [];
      }
    } catch (_) {
      statusBadge.textContent = 'offline';
      statusBadge.style.color = '#e62243';
    }
    if (state.activeTab === 'dashboard') renderRightPane();
  }

  function renderThreads() {
    const q = document.getElementById('sidebarSearchInput').value.trim().toLowerCase();
    const list = state.threads.filter(t => !q || t.title.toLowerCase().includes(q));
    if (!list.length) {
      threadList.innerHTML = `<div class="thread-empty">${state.threads.length ? 'No matching chats.' : 'No recent chats yet.<br>Send a message to start.'}</div>`;
      return;
    }
    threadList.innerHTML = list.map(t => `
      <div class="thread-row ${t.id === state.activeThreadId ? 'active' : ''}">
        <button class="thread-item" data-tid="${t.id}" type="button">${esc(t.title)}</button>
        <button class="thread-del" data-del="${t.id}" type="button" title="Delete">×</button>
      </div>
    `).join('');
    threadList.querySelectorAll('[data-tid]').forEach(b => b.addEventListener('click', () => {
      state.activeThreadId = b.dataset.tid;
      renderThreads(); renderChat();
      if (isMobile()) closeMobile();
    }));
    threadList.querySelectorAll('[data-del]').forEach(b => b.addEventListener('click', e => {
      e.stopPropagation();
      state.threads = state.threads.filter(t => t.id !== b.dataset.del);
      if (state.activeThreadId === b.dataset.del) state.activeThreadId = null;
      persistThreads(); renderThreads(); renderChat();
    }));
  }

  function renderChat() {
    const th = getActiveThread();
    if (!th || !th.messages.length) {
      chatTitle.textContent = 'New chat';
      chatStream.innerHTML = `<div class="empty-state">${mascotSvg(44)}<div class="empty-title">Kerykon</div></div>`;
      return;
    }
    chatTitle.textContent = th.title;
    chatStream.innerHTML = th.messages.map((m, idx) => {
      if (m.r === 'u') {
        return `<div class="msg-user-wrap"><div class="msg-user">${esc(m.t)}</div><div class="msg-meta-label">${esc(m.a || 'default')}</div></div>`;
      }
      return `
        <div class="msg-bot">
          <div class="bot-avatar">${mascotSvg(20)}</div>
          <div class="bot-body">
            <div>${m.pending ? '<span class="typing-dots"><span></span><span></span><span></span></span>' : md(m.t)}</div>
            ${m.pending ? '' : `<div class="bot-foot"><span>${esc(m.m || '')}</span><button type="button" data-copy="${idx}">Copy</button><button type="button" data-speak="${idx}">Speak</button></div>`}
          </div>
        </div>
      `;
    }).join('');
    chatStream.querySelectorAll('[data-copy]').forEach(b => b.addEventListener('click', () => copyText(th.messages[Number(b.dataset.copy)].t || '')));
    chatStream.querySelectorAll('[data-speak]').forEach(b => b.addEventListener('click', () => speakText(th.messages[Number(b.dataset.speak)].t || '')));
    chatScroll.scrollTop = chatScroll.scrollHeight;
  }

  async function actDraft(id, action) {
    try {
      await fetch('/approve', { method: 'POST', headers: hdr(), body: JSON.stringify({ id, action }) });
      toast(action === 'approve' ? 'Approved' : 'Rejected');
      refreshHealth();
  window.addEventListener('offline', () => toast("You're offline"));
  window.addEventListener('online', () => toast('Back online'));
    } catch (_) { toast('Request failed'); }
  }

  async function renderRightPane() {
    document.querySelectorAll('.pane-tab').forEach(t => t.classList.toggle('active', t.dataset.tab === state.activeTab));
    if (state.activeTab === 'dashboard') {
      rightBody.innerHTML = `
        <div class="kpi-grid">
          <div class="kpi-card"><div class="kpi-label">Vault entries</div><div class="kpi-value">${state.vaultTotal}</div><div class="kpi-sub">${fmtKb(state.vaultKb)}</div></div>
          <div class="kpi-card"><div class="kpi-label">Pending drafts</div><div class="kpi-value">${state.drafts.length}</div><div class="kpi-sub">approval queue</div></div>
        </div>
        <div>
          <div class="section-head">Draft queue <span>live</span></div>
          ${state.drafts.length ? state.drafts.map(d => `
            <div class="draft-item" style="margin-bottom:8px;">
              <div style="font-size:12.5px;color:#e5e5e5;">#${esc(d.id)}: ${esc(d.summary || d.tool || 'draft')}</div>
              <div class="draft-actions">
                <button class="btn-save" data-dact="approve" data-did="${esc(d.id)}" type="button">Approve</button>
                <button class="btn-outline" data-dact="reject" data-did="${esc(d.id)}" type="button">Reject</button>
              </div>
            </div>
          `).join('') : `<div style="font-size:12px;color:var(--text-muted);">No pending drafts.</div>`}
        </div>
      `;
      rightBody.querySelectorAll('[data-dact]').forEach(b => b.addEventListener('click', () => actDraft(Number(b.dataset.did), b.dataset.dact)));
      return;
    }

    if (state.activeTab === 'skills') {
      rightBody.innerHTML = `<div style="font-size:12px;color:var(--text-muted);">Loading skills…</div>`;
      try {
        const r = await fetch('/skills', { headers: hdr() });
        const list = r.ok ? ((await r.json()).skills || []) : [];
        const cats = [
          ['Phone & Automation', /phone|call|sms|termux|telegram|whatsapp|voice|morning|order|automation|power/i],
          ['Inbox & Comms', /email|inbox|reply|tone|message|newsletter|spam|triage|meeting|negotiation/i],
          ['Dev & Ops', /python|sql|regex|schema|linux|security|pr_|release|prompt|refactor|self_improve/i],
          ['Content & Growth', /reel|video|youtube|viral|thread|seo|shopify|product|copy|story|pitch|landing|lead/i],
          ['Study & Life', /study|workout|travel|weekly|time_block|task|link_vault|memory|web_research|summary|translate|sop|resume|price_quote/i],
        ];
        const grouped = {};
        cats.forEach(([k]) => grouped[k] = []);
        grouped['Other'] = [];
        list.forEach(s => {
          const hit = cats.find(([, re]) => re.test(s));
          (hit ? grouped[hit[0]] : grouped['Other']).push(s);
        });
        const grpHtml = Object.entries(grouped)
          .filter(([, arr]) => arr.length)
          .map(([name, arr]) => `
            <details class="sk-cat" open style="border:1px solid rgba(255,255,255,.08);border-radius:10px;padding:8px 10px;margin-bottom:8px;background:rgba(255,255,255,.02);">
              <summary style="cursor:pointer;font-size:11.5px;font-weight:600;color:#fff;display:flex;justify-content:space-between;list-style:none;">
                <span>${esc(name)}</span><span style="color:var(--text-dim);font-family:var(--font-mono);">${arr.length}</span>
              </summary>
              <div style="display:flex;flex-wrap:wrap;gap:6px;margin-top:8px;">
                ${arr.map(s => `<button type="button" class="sk-pill" data-sk="${esc(s)}" style="background:rgba(255,255,255,.06);color:#e4e4e7;border:1px solid rgba(255,255,255,.12);border-radius:999px;padding:3px 9px;font-size:10.5px;font-family:var(--font-mono);cursor:pointer;">${esc(s)}</button>`).join('')}
              </div>
            </details>`).join('');

        rightBody.innerHTML = `
          <div>
            <div class="section-head">Loaded skills <span>${list.length}</span></div>
            ${r.ok
              ? `<input class="field-input" id="skSearch" placeholder="Search skills..." style="margin-bottom:10px;" />
                 <div id="skGroups">${grpHtml}</div>`
              : `<div style="font-size:12px;color:var(--accent);">Unauthorized — check gateway token.</div>`}
          </div>
          <details style="border:1px solid rgba(255,255,255,.1);border-radius:10px;padding:10px;margin-top:6px;">
            <summary style="cursor:pointer;font-size:12px;font-weight:600;color:#fff;">+ Add new skill</summary>
            <div style="margin-top:10px;">
              <label class="field-label">Name</label>
              <input class="field-input" id="skName" placeholder="my_skill" style="margin-bottom:8px;" />
              <label class="field-label">Markdown URL (optional)</label>
              <input class="field-input" id="skUrl" placeholder="https://..." style="margin-bottom:8px;" />
              <label class="field-label">Content</label>
              <textarea class="field-textarea" id="skContent" placeholder="# skill instructions"></textarea>
              <button class="btn-save" id="skSaveBtn" type="button" style="margin-top:8px;">Save skill</button>
            </div>
          </details>
        `;
        const skSearch = document.getElementById('skSearch');
        if (skSearch) skSearch.addEventListener('input', () => {
          const q = skSearch.value.trim().toLowerCase();
          rightBody.querySelectorAll('.sk-cat').forEach(cat => {
            let shown = 0;
            cat.querySelectorAll('.sk-pill').forEach(b => {
              const ok = !q || b.dataset.sk.toLowerCase().includes(q);
              b.style.display = ok ? '' : 'none';
              if (ok) shown++;
            });
            cat.style.display = shown ? '' : 'none';
            if (q && shown) cat.open = true;
          });
        });
        rightBody.querySelectorAll('.sk-pill').forEach(b => b.addEventListener('click', () => {
          composerInput.value = 'Use skill ' + b.dataset.sk + ' for ';
          composerInput.focus();
          composerInput.dispatchEvent(new Event('input', {bubbles:true}));
          if (typeof isMobile === 'function' && isMobile()) closeMobile();
          toast('Ready: ' + b.dataset.sk);
        }));
        document.getElementById('skSaveBtn').addEventListener('click', async () => {
          const res = await fetch('/skills', {
            method: 'POST', headers: hdr(),
            body: JSON.stringify({
              name: document.getElementById('skName').value,
              url: document.getElementById('skUrl').value,
              content: document.getElementById('skContent').value
            })
          });
          toast(res.ok ? 'Skill saved' : 'Save failed');
          if (res.ok) renderRightPane();
        });
      } catch (_) {
        rightBody.innerHTML = `<div style="font-size:12px;color:var(--accent);">Gateway offline.</div>`;
      }
      return;
    }

    rightBody.innerHTML = `
      <div class="note-box"><strong>Security &amp; Setup Warning</strong>Never share <code>~/.kerykon/.env</code>, API keys, bot tokens, or Gmail App Passwords. Review prompts carefully before approving drafts.</div>
      <div>
        <div class="section-head">Config</div>
        <div style="display:flex;justify-content:flex-end;margin-bottom:6px;"><button class="btn-outline" id="cfgToggleBtn" type="button" style="padding:3px 10px;font-size:11px;">Reveal secrets</button></div><textarea class="field-textarea" id="cfgBox" placeholder="Loading..." readonly style="filter:blur(5px);transition:filter .15s;"></textarea>
        <button class="btn-save" id="cfgSaveBtn" type="button" style="margin-top:8px;">Save config</button>
      </div>
      <div>
        <div class="section-head">Heartbeat</div>
        <textarea class="field-textarea" id="hbBox" placeholder="Loading..."></textarea>
        <button class="btn-save" id="hbSaveBtn" type="button" style="margin-top:8px;">Save heartbeat</button>
      </div>
      <button class="btn-outline" id="clearChatsBtn" type="button" style="color:var(--accent);border-color:rgba(230,34,67,0.35);">Clear local chats</button>
    `;
    try {
      const c = await fetch('/config', { headers: hdr() });
      document.getElementById('cfgBox').value = c.ok ? ((await c.json()).content || '') : 'Unauthorized';
      const hb = await fetch('/heartbeat', { headers: hdr() });
      document.getElementById('hbBox').value = hb.ok ? ((await hb.json()).content || '') : 'Unauthorized';
    } catch (_) {}
    const cfgToggle = document.getElementById('cfgToggleBtn');
    const cfgEl = document.getElementById('cfgBox');
    if (cfgToggle && cfgEl) cfgToggle.addEventListener('click', () => {
      const hidden = cfgEl.hasAttribute('readonly');
      if (hidden) {
        cfgEl.removeAttribute('readonly');
        cfgEl.style.filter = 'none';
        cfgToggle.textContent = 'Hide secrets';
      } else {
        cfgEl.setAttribute('readonly', '');
        cfgEl.style.filter = 'blur(5px)';
        cfgToggle.textContent = 'Reveal secrets';
      }
    });
    document.getElementById('cfgSaveBtn').addEventListener('click', async () => {
      const r = await fetch('/config', { method: 'POST', headers: hdr(), body: JSON.stringify({ content: document.getElementById('cfgBox').value }) });
      toast(r.ok ? 'Config saved' : 'Save failed');
    });
    document.getElementById('hbSaveBtn').addEventListener('click', async () => {
      const r = await fetch('/heartbeat', { method: 'POST', headers: hdr(), body: JSON.stringify({ content: document.getElementById('hbBox').value }) });
      toast(r.ok ? 'Heartbeat saved' : 'Save failed');
    });
    document.getElementById('clearChatsBtn').addEventListener('click', () => {
      state.threads = []; state.activeThreadId = null;
      persistThreads(); renderThreads(); renderChat(); toast('Cleared');
    });
  }

  async function sendMessage(raw) {
    const p = raw.trim();
    if (!p || state.busy) return;
    composerInput.value = '';
    composerForm.classList.remove('has-text');
    quickPopover.classList.remove('open');
    state.busy = true;

    let th = getActiveThread();
    if (!th) {
      th = { id: 't_' + Date.now(), title: p.slice(0, 34), messages: [] };
      state.threads.unshift(th);
      state.activeThreadId = th.id;
    }
    th.messages.push({ r: 'u', t: p, a: state.agent || 'default' });
    const botMsg = { r: 'b', t: '', m: '', pending: true };
    th.messages.push(botMsg);
    renderThreads(); renderChat();

    try {
      const r = await fetch('/stream', { method: 'POST', headers: hdr(), body: JSON.stringify({ prompt: p, agent: state.agent, session: sessionId }) });
      if (!r.ok) throw new Error('HTTP ' + r.status);
      const rd = r.body.getReader();
      const dec = new TextDecoder();
      let buf = '';
      while (true) {
        const { value, done } = await rd.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const lines = buf.split('\n');
        buf = lines.pop();
        for (const ln of lines) {
          if (!ln.startsWith('data: ')) continue;
          try {
            const j = JSON.parse(ln.slice(6));
            if (j.delta) { botMsg.pending = false; botMsg.t += j.delta; renderChat(); }
            if (j.meta) botMsg.m = j.meta;
          } catch (_) {}
        }
      }
      botMsg.pending = false;
      if (!botMsg.t) botMsg.t = navigator.onLine ? 'No reply received — try again.' : "You're offline. Local phone commands (battery, open yt, call, sms) still work.";
    } catch (_) {
      botMsg.pending = false;
      botMsg.t = navigator.onLine ? 'Connection error — make sure the Kerykon gateway is running.' : "You're offline. Local phone commands (battery, open yt, call, sms) still work.";
    }
    state.busy = false;
    persistThreads(); renderChat(); refreshHealth();
    if (window.__kAutoSpeak && botMsg.t && !botMsg.t.startsWith('Connection error') && !botMsg.t.startsWith("You're offline")) {
      window.__kSpeak(botMsg.t);
    }
  }

  composerInput.addEventListener('input', () => composerForm.classList.toggle('has-text', composerInput.value.trim().length > 0));
  composerForm.addEventListener('submit', e => { e.preventDefault(); sendMessage(composerInput.value); });

  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  function stopMic() {
    state.listening = false;
    micBtn.classList.remove('mic-active');
    if (state.recognition) { try { state.recognition.stop(); } catch (_) {} state.recognition = null; }
  }
  micBtn.addEventListener('click', () => {
    if (state.listening) return stopMic();
    if (!SpeechRec) return toast('Voice API unavailable');
    try {
      const rec = new SpeechRec();
      rec.lang = 'en-IN'; rec.interimResults = true;
      state.recognition = rec; state.listening = true; micBtn.classList.add('mic-active'); toast('Listening…');
      rec.onresult = ev => {
        let tr = '';
        for (let i = 0; i < ev.results.length; i++) tr += ev.results[i][0].transcript;
        composerInput.value = tr;
        composerForm.classList.toggle('has-text', tr.trim().length > 0);
      };
      rec.onerror = () => { stopMic(); toast('Mic unavailable'); };
      rec.onend = () => stopMic();
      rec.start();
    } catch (_) { stopMic(); toast('Mic unavailable'); }
  });

  document.getElementById('quickPlusBtn').addEventListener('click', e => { e.stopPropagation(); quickPopover.classList.toggle('open'); });
  document.querySelectorAll('[data-insert]').forEach(b => b.addEventListener('click', () => sendMessage(b.dataset.insert)));
  document.addEventListener('click', e => { if (!quickPopover.contains(e.target) && e.target.id !== 'quickPlusBtn') quickPopover.classList.remove('open'); });

  const newChat = () => { state.activeThreadId = null; renderThreads(); renderChat(); composerInput.focus(); if (isMobile()) closeMobile(); };
  document.getElementById('newChatBtn').addEventListener('click', newChat);
  document.getElementById('headerNewBtn').addEventListener('click', newChat);
  document.getElementById('railHome').addEventListener('click', newChat);

  document.getElementById('toggleLeftBtn').addEventListener('click', () => {
    if (isMobile()) { const open = sidebar.classList.toggle('mobile-open'); rightPane.classList.remove('mobile-open'); mobileBackdrop.classList.toggle('open', open); if (open) pushPanelState(); }
    else shell.classList.toggle('hide-left');
  });
  document.getElementById('toggleRightBtn').addEventListener('click', () => {
    if (isMobile()) { const open = rightPane.classList.toggle('mobile-open'); sidebar.classList.remove('mobile-open'); mobileBackdrop.classList.toggle('open', open); if (open) pushPanelState(); }
    else shell.classList.toggle('hide-right');
  });
  document.getElementById('closeRightBtn').addEventListener('click', () => isMobile() ? closeMobile() : shell.classList.add('hide-right'));
  mobileBackdrop.addEventListener('click', closeMobile);

  document.getElementById('toggleSearchBtn').addEventListener('click', () => {
    document.getElementById('sidebarSearchWrap').classList.toggle('show');
    document.getElementById('sidebarSearchInput').focus();
  });
  document.getElementById('sidebarSearchInput').addEventListener('input', renderThreads);
  document.getElementById('personaFilterBtn').addEventListener('click', () => toast('Showing all sessions'));

  document.querySelectorAll('.pane-tab').forEach(b => b.addEventListener('click', () => { state.activeTab = b.dataset.tab; renderRightPane(); }));
  const focusTab = t => { state.activeTab = t; if (isMobile()) { rightPane.classList.add('mobile-open'); mobileBackdrop.classList.add('open'); pushPanelState(); } else shell.classList.remove('hide-right'); renderRightPane(); };
  document.getElementById('railSkills').addEventListener('click', () => focusTab('skills'));
  document.getElementById('railDash').addEventListener('click', () => focusTab('dashboard'));
  document.getElementById('railSystem').addEventListener('click', () => focusTab('system'));
  document.getElementById('railChats').addEventListener('click', () => shell.classList.remove('hide-left'));
  document.getElementById('avatarBtn').addEventListener('click', () => focusTab('system'));

  document.getElementById('agentCycleBtn').addEventListener('click', () => {
    const i = (state.agents.indexOf(state.agent) + 1) % state.agents.length;
    state.agent = state.agents[i] || '';
    agentLabel.textContent = state.agent ? '@' + state.agent : 'default';
    composerInput.placeholder = state.agent ? `Message @${state.agent}...` : 'Message Kerykon...';
  });

  renderThreads(); renderChat(); renderRightPane(); refreshHealth();
})();
</script>
</body>

<script id="kerykonJarvisUI">
(function(){
  window.__kAutoSpeak = false;
  const getInput = () => document.getElementById('composerInput');
  const getVBtn  = () => document.getElementById('liveVoiceBtn');
  const getSBtn  = () => document.getElementById('autoSpeakBtn');
  const getHdr   = () => {
    const tok = localStorage.getItem('k_tok') || '';
    const h = {'Content-Type': 'application/json'};
    if (tok) h['Authorization'] = 'Bearer ' + tok;
    return h;
  };
  const showToast = (m) => {
    const t = document.getElementById('toast');
    if (!t) return;
    t.textContent = m; t.classList.add('show');
    setTimeout(() => t.classList.remove('show'), 2000);
  };
  const setPill = (el, txt, on) => {
    if (!el) return;
    el.textContent = txt;
    el.style.borderColor = on ? '#e62243' : 'rgba(255,255,255,.18)';
    el.style.color = on ? '#fff' : '#d4d4d8';
  };

  window.__kSpeak = async function(text){
    const clean = (text || '').replace(/\s+/g, ' ').trim();
    if (!clean) return;
    setPill(getSBtn(), 'Speaking', true);
    try {
      const r = await fetch('/speak', {method: 'POST', headers: getHdr(), body: JSON.stringify({text: clean.slice(0, 500)})});
      if (!r.ok) showToast('Speak HTTP ' + r.status);
    } catch (_) { showToast('Speak failed'); }
    setPill(getSBtn(), window.__kAutoSpeak ? 'Speak ON' : 'Speak', window.__kAutoSpeak);
  };

  async function nativeListen(){
    setPill(getVBtn(), 'Listening', true);
    try {
      const r = await fetch('/listen', {method: 'POST', headers: getHdr(), body: '{}'});
      const j = await r.json();
      const txt = (j.text || '').trim();
      if (!txt) showToast(j.err ? ('Mic err: ' + j.err) : 'Nothing heard');
      else {
        const inp = getInput();
        if (inp) { inp.value = txt; inp.focus(); inp.dispatchEvent(new Event('input', {bubbles:true})); }
      }
    } catch (_) { showToast('Mic failed'); }
    setPill(getVBtn(), 'Voice', false);
  }

  function mount(){
    const mic = document.getElementById('micBtn');
    if (!mic || !mic.parentElement) return;

    if (!getVBtn()) {
      const v = document.createElement('button');
      v.id = 'liveVoiceBtn'; v.type = 'button'; v.textContent = 'Voice';
      v.style.cssText = 'background:transparent;color:#d4d4d8;border:1px solid rgba(255,255,255,.18);border-radius:999px;padding:3px 9px;font-size:11px;cursor:pointer;margin-right:4px;white-space:nowrap;flex-shrink:0;';
      v.onclick = nativeListen;
      mic.parentElement.insertBefore(v, mic);
      mic.addEventListener('click', (e) => { e.preventDefault(); e.stopImmediatePropagation(); nativeListen(); }, true);
    }
  }

  function hookFootSpeak(){
    document.querySelectorAll('[data-speak]').forEach(b => {
      if (b.dataset.nSpeak) return;
      b.dataset.nSpeak = '1';
      b.addEventListener('click', (e) => {
        e.preventDefault(); e.stopImmediatePropagation();
        const body = b.closest('.bot-body');
        if (!body) return;
        const c = body.cloneNode(true);
        c.querySelectorAll('.bot-foot, button').forEach(n => n.remove());
        window.__kSpeak(c.textContent);
      }, true);
    });
  }

  setTimeout(() => { mount(); document.querySelectorAll('#composerForm span, #composerForm div').forEach(el => { if (el.children.length === 0 && el.textContent.trim() === 'live') el.classList.add('live-label'); }); }, 300);
  // speakText() handles all Speak buttons directly
})();
</script>
</html>"""


def _seed_openclaw_files() -> None:
    hb = HOME / "HEARTBEAT.md"
    if not hb.exists():
        hb.write_text(DEFAULT_HEARTBEAT, encoding="utf-8")
    ag_dir = HOME / "agents"
    ag_dir.mkdir(parents=True, exist_ok=True)
    for name, body in DEFAULT_AGENTS.items():
        p = ag_dir / name
        if not p.exists():
            p.write_text(body + "\n", encoding="utf-8")


def _list_agents() -> list[str]:
    ag_dir = HOME / "agents"
    if not ag_dir.exists():
        return []
    return sorted(p.stem for p in ag_dir.glob("*.md"))


def _get_drafts() -> list[dict]:
    try:
        rows = DB.execute("SELECT * FROM drafts WHERE status='pending' ORDER BY id DESC LIMIT 20").fetchall()
        cols = [d[0] for d in DB.execute("SELECT * FROM drafts LIMIT 0").description]
        return [dict(zip(cols, r)) for r in rows]
    except Exception:
        return []


def _update_draft(draft_id: int, action: str) -> dict:
    status = "approved" if action == "approve" else "rejected"
    cur = DB.execute("UPDATE drafts SET status=? WHERE id=?", (status, draft_id))
    DB.commit()
    return {"ok": cur.rowcount > 0, "id": draft_id, "status": status}


async def _broadcast(text: str, client: httpx.AsyncClient) -> list[str]:
    sent = []
    tg_tok = (os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip()
    tg_chat = (os.getenv("ADMIN_CHAT_ID") or os.getenv("TELEGRAM_CHAT_ID") or "").strip()
    if tg_tok and tg_chat:
        try:
            await client.post(
                f"https://api.telegram.org/bot{tg_tok}/sendMessage",
                json={"chat_id": tg_chat, "text": text[:4000]},
                timeout=15,
            )
            sent.append("telegram")
        except Exception:
            pass

    dc_url = os.getenv("DISCORD_WEBHOOK_URL", "").strip()
    if dc_url:
        try:
            await client.post(dc_url, json={"content": text[:1900]}, timeout=15)
            sent.append("discord")
        except Exception:
            pass

    sl_url = os.getenv("SLACK_WEBHOOK_URL", "").strip()
    if sl_url:
        try:
            await client.post(sl_url, json={"text": text[:3500]}, timeout=15)
            sent.append("slack")
        except Exception:
            pass

    ntfy = os.getenv("NTFY_TOPIC", "").strip()
    if ntfy:
        url = ntfy if ntfy.startswith("http") else f"https://ntfy.sh/{ntfy}"
        try:
            await client.post(url, content=text[:2000].encode("utf-8"), headers={"Title": "Kerykon Alert"}, timeout=15)
            sent.append("ntfy")
        except Exception:
            pass

    return sent


async def _heartbeat_loop(client: httpx.AsyncClient) -> None:
    mins = max(1, int(os.getenv("KERYKON_HEARTBEAT_MIN", "15")))
    while True:
        await asyncio.sleep(mins * 60)
        try:
            from .jarvis import run_proactive_check
            run_proactive_check()
        except Exception:
            pass
        hb_file = HOME / "HEARTBEAT.md"
        if not hb_file.exists():
            continue
        checklist = hb_file.read_text(encoding="utf-8").strip()
        if not checklist:
            continue
        key = ((os.getenv("CLOUD_API_KEY") or os.getenv("GROQ_API_KEY")) or os.getenv("LLM_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
        if not key:
            continue
        try:
            drafts = len(_get_drafts())
            prompt = f"Heartbeat check ({time.strftime('%Y-%m-%d %H:%M')}). Pending drafts: {drafts}.\nChecklist:\n{checklist}"
            r = await client.post(
                CLOUD_URL,
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": FALLBACK_MODEL,
                    "messages": [
                        {"role": "system", "content": "Run the heartbeat checklist. If nothing needs attention, output ONLY: HEARTBEAT_OK"},
                        {"role": "user", "content": prompt},
                    ],
                    "temperature": 0.1,
                    "max_tokens": 250,
                },
                timeout=30,
            )
            r.raise_for_status()
            out = (r.json()["choices"][0]["message"].get("content") or "").strip()
            if out and "HEARTBEAT_OK" not in out:
                await _broadcast(f"[Kerykon Heartbeat]\n{out}", client)
        except Exception:
            pass


async def _run_prompt(prompt: str, agent: str, session: str, client: httpx.AsyncClient) -> dict:
    if not agent and prompt.startswith("@"):
        head, _, rest = prompt[1:].partition(" ")
        avail = set(_list_agents())
        if head == "all" and rest.strip():
            reply = await run_agents_parallel(sorted(avail), rest.strip(), client, DB, HOME)
            return {"reply": reply, "agent": "all", "session": session}
        if "+" in head and rest.strip():
            picks = [x.lstrip("@") for x in head.split("+") if x.lstrip("@") in avail]
            if picks:
                reply = await run_agents_parallel(picks, rest.strip(), client, DB, HOME)
                return {"reply": reply, "agent": "+".join(picks), "session": session}
        if head in avail and rest.strip():
            agent, prompt = head, rest.strip()

    lock = _LOCKS.setdefault(session, asyncio.Lock())
    async with lock:
        if agent:
            reply = await run_subagent(prompt, client, DB, HOME, agent=agent)
            return {"reply": reply, "agent": agent, "session": session}
        res = await ask(prompt, client=client)
        if isinstance(res, tuple) and len(res) >= 4:
            return {"reply": res[0], "tokens_in": res[1], "tokens_out": res[2], "sec": round(res[3], 2), "session": session}
        if isinstance(res, dict):
            return {**res, "session": session}
        return {"reply": str(res), "session": session}


def _http_reply(writer: asyncio.StreamWriter, code: int, body: str | bytes, ctype: str = "application/json") -> None:
    raw = body.encode("utf-8") if isinstance(body, str) else body
    status = {200: "OK", 400: "Bad Request", 401: "Unauthorized", 404: "Not Found"}.get(code, "OK")
    head = f"HTTP/1.1 {code} {status}\r\nContent-Type: {ctype}; charset=utf-8\r\nContent-Length: {len(raw)}\r\nConnection: close\r\n\r\n"
    writer.write(head.encode("utf-8") + raw)


async def _handle_http(reader: asyncio.StreamReader, writer: asyncio.StreamWriter, client: httpx.AsyncClient) -> None:
    try:
        req_line = await asyncio.wait_for(reader.readline(), timeout=10)
        if not req_line:
            return
        parts = req_line.decode("utf-8", "ignore").strip().split()
        if len(parts) < 2:
            return
        method, raw_path = parts[0].upper(), parts[1]
        path = raw_path.split("?")[0]

        headers: dict[str, str] = {}
        while True:
            line = await reader.readline()
            if not line or line in (b"\r\n", b"\n"):
                break
            k, _, v = line.decode("utf-8", "ignore").partition(":")
            headers[k.strip().lower()] = v.strip()

        clen = int(headers.get("content-length", "0") or 0)
        body = (await reader.readexactly(clen)).decode("utf-8", "ignore") if clen > 0 else ""

        if method == "GET" and path == "/webhook/whatsapp":
            ch = parse_qs(urlparse(raw_path).query).get("hub.challenge", ["ok"])[0]
            _http_reply(writer, 200, ch, "text/plain")
            return
        if method == "GET" and path == "/icon.svg":
            _http_reply(writer, 200, '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 12 12"><rect width="12" height="12" fill="#141416"/><path transform="translate(2.5,3)" fill="#fff" fill-rule="evenodd" d="M1 0h1v1h3V0h1v3h1v1H6v2H5V5H2v1H1V4H0V3h1V0ZM2 2v1h1V2H2Zm2 0v1h1V2H4Z"/></svg>', "image/svg+xml")
            return
        if method == "GET" and path == "/manifest.json":
            _http_reply(writer, 200, json.dumps({"name":"Kerykon","short_name":"Kerykon","start_url":"/ui","display":"standalone","background_color":"#f8f8f9","theme_color":"#0a0a0a","icons":[{"src":"/icon.svg","sizes":"any","type":"image/svg+xml"}]}))
            return
        if method == "GET" and path == "/sw.js":
            _http_reply(writer, 200, "self.addEventListener('fetch',e=>{});", "application/javascript")
            return
        if method == "GET" and path == "/health":
            _v = vault_stats(DB, HOME)
            try:
                _vp = Path(_v.get("path", ""))
                _v["kb"] = round(_vp.stat().st_size / 1024, 1) if _vp.exists() else 0.0
            except Exception:
                _v["kb"] = 0.0
            _http_reply(writer, 200, json.dumps({"status": "ok", "agent": "kerykon", "vault": _v, "agents": _list_agents(), "auth": bool(os.getenv("KERYKON_GATEWAY_TOKEN", "").strip())}))
            return
        if method == "GET" and path in ("/", "/ui"):
            _http_reply(writer, 200, CONTROL_UI_HTML, "text/html")
            return

        tok = os.getenv("KERYKON_GATEWAY_TOKEN", "").strip()
        if tok:
            auth = headers.get("authorization", "")
            supplied = auth[7:].strip() if auth.lower().startswith("bearer ") else ""
            if not hmac.compare_digest(supplied, tok):
                _http_reply(writer, 401, json.dumps({"error": "Unauthorized: invalid or missing Bearer token"}))
                return

        if method == "GET" and path == "/drafts":
            _http_reply(writer, 200, json.dumps({"drafts": _get_drafts()}))
        elif method == "GET" and path == "/history":
            try:
                rows = DB.execute("SELECT role, content FROM history ORDER BY id DESC LIMIT 30").fetchall()
                _http_reply(writer, 200, json.dumps({"messages": [{"r": "u" if r == "user" else "b", "t": c} for r, c in reversed(rows) if c]}))
            except Exception:
                _http_reply(writer, 200, json.dumps({"messages": []}))
        elif method == "GET" and path == "/skills":
            SKILLS.mkdir(parents=True, exist_ok=True)
            _http_reply(writer, 200, json.dumps({"skills": sorted(p.stem for p in SKILLS.glob("*.md"))}))
        elif method == "POST" and path == "/skills":
            d = json.loads(body or "{}")
            nm = "".join(c for c in str(d.get("name", "")) if c.isalnum() or c in "-_").strip()
            if not nm: _http_reply(writer, 400, json.dumps({"error": "Invalid skill name"}))
            elif d.get("action") == "delete":
                (SKILLS / f"{nm}.md").unlink(missing_ok=True); _http_reply(writer, 200, json.dumps({"ok": True}))
            else:
                txt = str(d.get("content", ""))
                if d.get("url"):
                    r = await client.get(str(d["url"]), follow_redirects=True, timeout=20); r.raise_for_status(); txt = r.text
                (SKILLS / f"{nm}.md").write_text(txt, encoding="utf-8")
                _http_reply(writer, 200, json.dumps({"ok": True, "name": nm}))
        elif method == "GET" and path == "/config":
            ef = HOME / ".env"
            _http_reply(writer, 200, json.dumps({"content": ef.read_text(encoding="utf-8") if ef.exists() else ""}))
        elif method == "POST" and path == "/config":
            txt = str(json.loads(body or "{}").get("content", ""))
            (HOME / ".env").write_text(txt, encoding="utf-8")
            for ln in txt.splitlines():
                if "=" in ln and not ln.strip().startswith("#"):
                    k, _, v = ln.partition("=")
                    os.environ[k.strip()] = v.strip().strip('"').strip("'")
            _http_reply(writer, 200, json.dumps({"ok": True}))
        elif method == "GET" and path == "/heartbeat":
            hb = HOME / "HEARTBEAT.md"
            _http_reply(writer, 200, json.dumps({"content": hb.read_text(encoding="utf-8") if hb.exists() else ""}))
        elif method == "POST" and path == "/heartbeat":
            (HOME / "HEARTBEAT.md").write_text(str(json.loads(body or "{}").get("content", "")), encoding="utf-8")
            _http_reply(writer, 200, json.dumps({"ok": True}))
        elif method == "POST" and path == "/approve":
            data = json.loads(body or "{}")
            did = int(data.get("id", 0))
            action = str(data.get("action", "approve")).lower()
            if not did or action not in ("approve", "reject"):
                _http_reply(writer, 400, json.dumps({"error": "Provide id and action (approve|reject)"}))
            else:
                _http_reply(writer, 200, json.dumps(_update_draft(did, action)))
        elif method == "POST" and path == "/listen":
            try:
                import subprocess, shutil
                _bin = shutil.which("termux-speech-to-text") or "/data/data/com.termux/files/usr/bin/termux-speech-to-text"
                _r = subprocess.run([_bin], capture_output=True, text=True, timeout=25)
                _txt = (_r.stdout or "").strip()
                _http_reply(writer, 200, json.dumps({"text": _txt, "rc": _r.returncode, "err": (_r.stderr or "").strip()[:200]}))
            except Exception as _e:
                _http_reply(writer, 200, json.dumps({"text": "", "rc": -1, "err": str(_e)}))
        elif method == "POST" and path == "/speak":
            try:
                from .termux_tools import android_speak
                _d = json.loads(body or "{}")
                _t = str(_d.get("text", "")).strip()[:600]
                _res = android_speak(_t) if _t else ""
                _http_reply(writer, 200, json.dumps({"ok": True, "result": _res}))
            except Exception as _e:
                _http_reply(writer, 200, json.dumps({"ok": False, "error": str(_e)}))
        elif method == "POST" and path == "/stream":
            data = json.loads(body or "{}")
            prompt = (data.get("prompt") or "").strip()
            try:
                from .jarvis import jarvis_route
                _jres = jarvis_route(prompt)
                if _jres is not None:
                    _sse = f"data: {json.dumps({'delta': _jres, 'meta': 'local'})}\n\n"
                    _http_reply(writer, 200, _sse, "text/event-stream")
                    return
            except Exception:
                pass
            _phone_reply = None
            try:
                from .termux_tools import handle_phone_cmd
                _phone_reply = handle_phone_cmd(prompt)
            except Exception:
                _phone_reply = None
            if _phone_reply is not None:
                sse = (
                    f"data: {json.dumps({'delta': _phone_reply, 'meta': '0 tok · Termux:API'})}\n\n"
                ).encode("utf-8")
                hdr_bytes = (
                    "HTTP/1.1 200 OK\r\n"
                    "Content-Type: text/event-stream\r\n"
                    "Cache-Control: no-cache\r\n"
                    "Connection: close\r\n\r\n"
                ).encode("utf-8")
                writer.write(hdr_bytes + sse)
                await writer.drain()
                return
            ag = str(data.get("agent", "")).strip()
            if not prompt:
                _http_reply(writer, 400, json.dumps({"error": "Missing prompt"}))
                return
            writer.write(b"HTTP/1.1 200 OK\r\nContent-Type: text/event-stream; charset=utf-8\r\nCache-Control: no-cache\r\nConnection: close\r\n\r\n")
            await writer.drain()
            hints = ("file", "shell", "run ", "vault", "remember", "recall", "http", "browse", "skill", "rollback", "draft", "disk", "git ")
            if ag or prompt.startswith("@") or any(k in prompt.lower() for k in hints):
                res = await _run_prompt(prompt, ag, str(data.get("session", "web-ui")), client)
                meta = "@" + res["agent"] if res.get("agent") else f"{res.get('sec', '?')}s · {res.get('tokens_in', 0)}→{res.get('tokens_out', 0)}"
                writer.write(f"data: {json.dumps({'delta': res.get('reply', ''), 'meta': meta})}\n\n".encode())
            else:
                key = (os.getenv("CLOUD_API_KEY") or os.getenv("GROQ_API_KEY") or os.getenv("LLM_API_KEY") or "").strip()
                t0 = time.time()
                ctx = recall(DB, prompt, limit=6)
                hrows = list(reversed(DB.execute("SELECT role, content FROM history ORDER BY id DESC LIMIT 6").fetchall()))
                msgs = [{"role": "system", "content": f"You are Kerykon, a helpful personal AI agent. Use these remembered vault facts if relevant:\n{ctx}"}]
                msgs += [{"role": ("assistant" if r == "assistant" else "user"), "content": c} for r, c in hrows if c]
                msgs.append({"role": "user", "content": prompt})
                full_out = []
                async with client.stream("POST", CLOUD_URL, headers={"Authorization": f"Bearer {key}"}, json={"model": CLOUD_MODEL, "messages": msgs, "stream": True}, timeout=45) as resp:
                    async for ln in resp.aiter_lines():
                        if ln.startswith("data: ") and ln[6:] != "[DONE]":
                            try:
                                d = json.loads(ln[6:])["choices"][0]["delta"].get("content", "")
                                if d:
                                    full_out.append(d)
                                    writer.write(f"data: {json.dumps({'delta': d})}\n\n".encode())
                                    await writer.drain()
                            except Exception: pass
                DB.execute("INSERT INTO history (role, content) VALUES (?, ?)", ("user", prompt)); DB.execute("INSERT INTO history (role, content) VALUES (?, ?)", ("assistant", "".join(full_out))); DB.commit()
                writer.write(f"data: {json.dumps({'done': True, 'meta': f'{time.time()-t0:.2f}s · stream'})}\n\n".encode())
            await writer.drain()
            return
        elif method == "POST" and (path == "/ask" or path.startswith("/webhook/")):
            data = json.loads(body or "{}")
            wa_from = ""
            if path == "/webhook/whatsapp" and "entry" in data:
                try:
                    m0 = data["entry"][0]["changes"][0]["value"]["messages"][0]
                    prompt, wa_from = m0["text"]["body"].strip(), m0["from"]
                except Exception: prompt = ""
            else:
                prompt = (data.get("prompt") or data.get("text") or data.get("message") or "").strip()
            if not prompt:
                _http_reply(writer, 400, json.dumps({"error": "Missing prompt"}))
            else:
                res = await _run_prompt(prompt, str(data.get("agent", "")).strip(), str(data.get("session", "gateway")), client)
                if wa_from and os.getenv("WHATSAPP_TOKEN") and os.getenv("WHATSAPP_PHONE_ID"):
                    await client.post(f"https://graph.facebook.com/v20.0/{os.getenv('WHATSAPP_PHONE_ID')}/messages", headers={"Authorization": f"Bearer {os.getenv('WHATSAPP_TOKEN')}"}, json={"messaging_product": "whatsapp", "to": wa_from, "text": {"body": res.get("reply", "")[:4000]}}, timeout=15)
                if path.startswith("/webhook/") and data.get("broadcast"):
                    res["broadcast"] = await _broadcast(res.get("reply", ""), client)
                _http_reply(writer, 200, json.dumps(res))
        else:
            _http_reply(writer, 404, json.dumps({"error": "Not found"}))
    except Exception as e:
        _http_reply(writer, 400, json.dumps({"error": str(e)}))
    finally:
        await writer.drain()
        writer.close()


async def run_gateway() -> None:
    _seed_openclaw_files()
    host = os.getenv("KERYKON_GATEWAY_HOST", "127.0.0.1")
    port = int(os.getenv("KERYKON_GATEWAY_PORT", "18789"))

    async with httpx.AsyncClient() as client:
        srv = await asyncio.start_server(lambda r, w: _handle_http(r, w, client), host, port)
        print(f"Kerykon Gateway listening on http://{host}:{port} (UI: http://{host}:{port}/ui)", flush=True)
        print(f"Agents: {', '.join(_list_agents())} | Heartbeat: {HOME / 'HEARTBEAT.md'}", flush=True)

        tasks = [
            asyncio.create_task(_scheduler(client)),
            asyncio.create_task(_heartbeat_loop(client)),
        ]
        if os.getenv("SLACK_APP_TOKEN", "").strip() and os.getenv("SLACK_BOT_TOKEN", "").strip():
            from kerykon.slack_bot import run_slack_bot
            tasks.append(asyncio.create_task(run_slack_bot()))
        if os.getenv("DISCORD_BOT_TOKEN", "").strip():
            from kerykon.discord_bot import run_discord_bot
            tasks.append(asyncio.create_task(run_discord_bot()))
        if (os.getenv("BOT_TOKEN") or os.getenv("TELEGRAM_BOT_TOKEN") or "").strip():
            try:
                from kerykon.bot import run_bot
                tasks.append(asyncio.create_task(run_bot()))
            except Exception:
                pass

        try:
            async with srv:
                await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            for t in tasks:
                t.cancel()
