from pathlib import Path

DEFAULT_SKILLS = {
    "memory_curator": "# Memory Curator\n1. Extract durable facts (VIPs, projects, preferences).\n2. Call search_mem first to avoid duplicates.\n3. Save concise lasting facts with save_mem.",
    "self_improve": "# Self-Improving Loop\n1. After corrections or a 3+ step workflow, distill reusable steps.\n2. Call save_skill with a snake_case name and numbered steps.",
    "web_research": "# Web Research\n1. Call web_fetch on target URLs to read full content.\n2. Cross-check with search_mem and synthesize findings.",
    "code_debug": "# Code Debug\n1. Inspect errors or run safe checks via run_shell.\n2. Isolate root cause before proposing a minimal fix.",
    "pr_review": "# PR Review\n1. Check git diff/status via run_shell.\n2. Flag bugs, security risks, and missing error handling.",
    "cron_routines": "# Scheduled Routines\n1. Use add_routine to schedule recurring inbox checks or briefs.\n2. Use list_routines to inspect active routines.",
    "task_decompose": "# Sub-Task Decomposition\n1. Break large goals into 3-5 independent steps and combine cleanly.",
    "triage_inbox": "# Triage Inbox\n1. Call fetch_unread(platform='all').\n2. Group into Urgent, FYI, and Noise.\n3. Queue draft replies with queue_reply for Urgent items.",
    "group_digest": "# Group Digest\n1. Fetch unread group chats.\n2. Extract decisions, deadlines, and links in 3-5 bullets.",
    "reply_style": "# Reply Style\n- Short, warm, natural tone matching the sender.\n- Never commit to times or payments without user approval.",
    "lead_capture": "# Lead Capture\n1. Spot client inquiries or collab DMs.\n2. Save contact + need via save_mem and queue a polite follow-up.",
    "daily_brief": "# Daily Brief\n1. Combine unread highlights, saved leads, and pending drafts.\n2. Output: Urgent Replies, Leads, and Top 3 Actions.",
    "follow_up_tracker": "# Follow-Up Tracker\n1. Check unread chats + search_mem for open promises.\n2. Queue short polite nudges via queue_reply.",
    "content_repurpose": "# Content Repurpose\n1. Turn one idea into drafts for Telegram, WhatsApp status, and X/Instagram.",
    "meeting_prep": "# Meeting Prep\n1. Search memory and unread chats for the person/topic.\n2. Produce a 3-bullet brief: Context, Open Questions, Desired Outcome.",
    "tone_matcher": "# Tone Matcher\n1. Analyze the sender's last message (formal, casual, Hinglish, brief).\n2. Draft a reply mirroring their energy while staying clear.",
    "spam_filter": "# Spam Filter\n1. Flag crypto promos, cold bots, phishing links, and mass forwards as Ignore.\n2. Never queue replies for spam; list only genuine human messages.",
    "client_onboarding": "# Client Onboarding\n1. Draft a warm welcome asking for scope, timeline, and assets.\n2. Save the client's name, project, and budget in save_mem.",
    "negotiation_coach": "# Negotiation Coach\n1. Handle pricing pushback calmly without sounding defensive.\n2. Offer scope trade-offs (fewer features or phased delivery) instead of instant discounts.",
    "crisis_deescalate": "# Crisis De-escalation\n1. Acknowledge frustration in 1 short sentence without blame.\n2. State one concrete fix + timeline and queue via queue_reply.",
    "viral_hooks": "# Viral Hooks\n1. Write 5 short scroll-stopping hooks (contrarian, curiosity, proof, mistake, direct benefit).\n2. Keep each under 12 words with zero clickbait fluff.",
    "hashtag_seo": "# Hashtag & Search SEO\n1. Generate 3 core search keywords + 5 niche hashtags tailored to the target platform.\n2. Avoid generic spam tags.",
    "weekly_review": "# Weekly Review\n1. Review saved memories, pending drafts, and open leads.\n2. Output: Wins, Stuck Items, and Top 3 Priorities for next week.",
    "deadline_radar": "# Deadline Radar\n1. Scan unread messages and search_mem for dates, times, and promises.\n2. Sort chronologically and flag anything due within 48 hours.",
    "competitor_watch": "# Competitor Watch\n1. Call web_fetch on the target URL.\n2. Summarize positioning, pricing, and standout features, then save key notes via save_mem.",
    "bug_repro": "# Bug Repro\n1. Turn vague bug reports into Steps to Reproduce, Expected vs Actual, and likely root cause.\n2. Suggest one fast diagnostic check.",
    "release_notes": "# Release Notes\n1. Summarize git commits or bullet changes into user-facing highlights.\n2. Output a clean GitHub release note + a 2-line Telegram/X announcement.",
    "quick_translate": "# Quick Translate\n1. Translate incoming DMs or outgoing replies naturally (preserving casual tone/slang).\n2. Show both the translation and the original meaning before queueing.",
}

def seed_workspace(home: Path) -> None:
    skills_dir = home / "skills"
    skills_dir.mkdir(parents=True, exist_ok=True)
    for name, body in DEFAULT_SKILLS.items():
        p = skills_dir / f"{name}.md"
        if not p.exists():
            p.write_text(body + "\n", encoding="utf-8")
    for fname, default in [
        ("USER.md", "# User Profile\n- Prefer concise, natural replies.\n- Always queue external replies for approval.\n"),
        ("MEMORY.md", "# Durable Memory\n"),
    ]:
        f = home / fname
        if not f.exists():
            f.write_text(default, encoding="utf-8")

from kerykon.skills_extra import EXTRA_SKILLS
DEFAULT_SKILLS.update(EXTRA_SKILLS)

from kerykon.skills_pack import PACK_SKILLS
DEFAULT_SKILLS.update(PACK_SKILLS)

from kerykon.skills_pro import PRO_SKILLS
DEFAULT_SKILLS.update(PRO_SKILLS)
