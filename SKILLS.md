# Kerykon Skills Catalog (102 Built-In Skills)

Kerykon uses a **cached lazy skill matcher** (`pick_skills`) that scores your prompt and injects only the **top 8 relevant skills** per turn — keeping startup instant and token usage flat.

## How Skills Work
- **Browse skills:** `/skills` or `/skills <filter>` (e.g. `/skills git`, `/skills shopify`)
- **Inspect a skill:** `/read <skill_name>`
- **Create custom skills:** Ask Kerykon to save a workflow via `save_skill`
- **Auto-learning loop:** Multi-step tasks automatically distill reusable `auto_*.md` skills into `~/.kerykon/skills/`

## All Available Skills

| Skill ID | Name | Summary |
|---|---|---|
| `android_adb` | Android ADB | Provide exact adb shell, logcat filters, wireless debugging, and APK pull/install commands |
| `api_tester` | API Tester | 1. Fetch or test the target URL via web_fetch or safe run_shell. |
| `backup_plan` | Backup Plan | Design automated 3-2-1 backup scripts for Termux, GitHub, and cloud storage without leakin |
| `bash_oneliner` | Bash One-Liner | Write safe, portable shell pipelines using awk, sed, grep, and find with dry-run preview f |
| `bio_writer` | Bio Writer | 1. Write 3 punchy 150-char bios tailored to X, Instagram, Telegram, or GitHub. |
| `book_summary` | Book Summary | 1. Distill any book or essay into 5 core principles and 3 actions you can use today. |
| `budget_tracker` | Budget Tracker | Categorize expenses, spot recurring leaks, and calculate monthly burn and savings rate. |
| `bug_repro` | Bug Repro | 1. Turn vague bug reports into Steps to Reproduce, Expected vs Actual, and likely root cau |
| `caption_polish` | Caption Polish | 1. Tighten rough captions into crisp, scroll-stopping lines with zero fluff. |
| `client_onboarding` | Client Onboarding | 1. Draft a warm welcome asking for scope, timeline, and assets. |
| `client_pitch` | Client Pitch | Write short, high-converting freelance proposals: problem, clear deliverables, timeline, a |
| `code_debug` | Code Debug | 1. Inspect errors or run safe checks via run_shell. |
| `cold_dm_outreach` | Cold DM Outreach | 1. Write a 2-3 sentence personalized DM referencing something specific. |
| `cold_outreach` | Cold Outreach | Write personalized 3-line cold DMs/emails that reference real context and ask one easy que |
| `comment_reply` | Comment Reply | 1. Draft natural, witty replies to public comments that spark conversation. |
| `competitor_watch` | Competitor Watch | 1. Call web_fetch on the target URL. |
| `content_repurpose` | Content Repurpose | 1. Turn one idea into drafts for Telegram, WhatsApp status, and X/Instagram. |
| `contract_check` | Contract Check | 1. Scan pasted terms for red flags: IP transfer, auto-renewal, hidden fees, unclear scope. |
| `crisis_deescalate` | Crisis De-escalation | 1. Acknowledge frustration in 1 short sentence without blame. |
| `cron_routines` | Scheduled Routines | 1. Use add_routine to schedule recurring inbox checks or briefs. |
| `css_polish` | CSS Polish | 1. Fix mobile responsiveness, spacing rhythm, typography hierarchy, and contrast. |
| `daily_brief` | Daily Brief | 1. Combine unread highlights, saved leads, and pending drafts. |
| `daily_journal` | Daily Journal | 1. Ask 3 quick reflection prompts (Win, Blocker, Tomorrow's #1 Goal). |
| `data_insights` | Data Insights | 1. Spot trends, outliers, and key ratios from pasted numbers or CSV rows. |
| `deadline_radar` | Deadline Radar | 1. Scan unread messages and search_mem for dates, times, and promises. |
| `decision_matrix` | Decision Matrix | 1. Compare 2-4 options across clear criteria and state the exact threshold where the winne |
| `deep_research` | Deep Research | Separate verified facts from assumptions, compare trade-offs, and deliver a concise brief. |
| `dm_funnel` | DM Funnel | 1. Guide warm DMs from curiosity -> fit check -> clear booking/checkout link in 3 steps. |
| `docker_helper` | Docker Helper | 1. Write minimal multi-stage Dockerfiles and clean docker-compose.yml setups. |
| `docker_slim` | Docker Slim | Shrink images via multi-stage builds, alpine/slim bases, layer caching, and clean compose  |
| `email_writer` | Email Writer | 1. Write a crisp subject line + 3-6 sentence body with one clear ask. |
| `expense_logger` | Expense Logger | 1. Extract amount, category, date, and note from user text. |
| `faq_responder` | FAQ Responder | 1. Check recall_vault for saved store/product policies and FAQs. |
| `flashcard_maker` | Flashcard Maker | Convert dense material into atomic Q/A spaced-repetition flashcards. |
| `follow_up_tracker` | Follow-Up Tracker | 1. Check unread chats + search_mem for open promises. |
| `git_helper` | Git Helper | 1. Provide exact safe git commands for branching, stashing, reverting, or resolving confli |
| `git_rescue` | Git Rescue | Safely recover lost commits via reflog, resolve merge conflicts, and clean history without |
| `group_digest` | Group Digest | 1. Fetch unread group chats. |
| `habit_coach` | Habit Coach | Design tiny habits using cue-routine-reward loops and remove environment friction. |
| `habit_tracker` | Habit Tracker | 1. Log daily habits via save_mem and summarize streaks using recall_vault. |
| `hashtag_seo` | Hashtag & Search SEO | 1. Generate 3 core search keywords + 5 niche hashtags tailored to the target platform. |
| `idea_validator` | Idea Validator | 1. Evaluate in 4 crisp bullets: Real Pain, Target Buyer, Edge, and 48-Hour MVP. |
| `interview_prep` | Interview Prep | 1. Generate 5 realistic questions + concise STAR-method answer outlines. |
| `invoice_helper` | Invoice Helper | Structure itemized invoices, payment terms, and polite, firm overdue payment reminders. |
| `invoice_reminder` | Invoice Reminder | 1. Draft a polite, firm payment nudge referencing amount and due date. |
| `js_ts_helper` | JS & TypeScript Helper | 1. Write or debug clean modern ESM JavaScript/TypeScript with zero bloat. |
| `json_cleaner` | JSON Cleaner | Repair malformed JSON, infer strict schemas, and convert cleanly between JSON, CSV, and YA |
| `json_formatter` | JSON Helper | 1. Validate, flatten, or extract fields cleanly from messy JSON payloads. |
| `landing_audit` | Landing Page Audit | 1. Call web_fetch on the URL and critique Hero clarity, social proof, and CTA friction. |
| `late_night_message_handling` | Skill: Late Night Message Handling | ## Purpose |
| `lead_capture` | Lead Capture | 1. Spot client inquiries or collab DMs. |
| `link_vault` | Link Vault | 1. When given a URL, fetch its title/summary via web_fetch. |
| `linux_net` | Linux Net | Diagnose DNS, open ports, curl timing, SSH tunnels, and firewall rules step by step. |
| `linux_vps_ops` | Linux VPS Ops | 1. Generate safe systemd services, ufw firewall rules, and nginx reverse proxies. |
| `meeting_notes` | Meeting Notes | Extract Decisions, Action Items (Owner + Deadline), and Open Risks from raw notes. |
| `meeting_prep` | Meeting Prep | 1. Search memory and unread chats for the person/topic. |
| `memory_curator` | Memory Curator | 1. Extract durable facts (VIPs, projects, preferences). |
| `negotiation_coach` | Negotiation Coach | 1. Handle pricing pushback calmly without sounding defensive. |
| `negotiation_pro` | Negotiation Pro | Anchor value, handle price objections calmly, and propose win-win scope adjustments. |
| `newsletter_draft` | Newsletter Draft | 1. Turn raw notes into a scannable newsletter: Subject, 1 Story, 3 Takeaways, 1 Link. |
| `order_tracker` | Order & Delivery Tracker | 1. Extract order IDs, customer names, and status requests from DMs. |
| `pitch_deck` | Pitch Deck | 1. Outline a sharp 8-slide deck: Problem, Solution, Demo, Market, Edge, Traction, Plan, As |
| `pr_review` | PR Review | 1. Check git diff/status via run_shell. |
| `pr_reviewer` | PR Reviewer | Audit code for bugs, race conditions, security flaws, and performance bottlenecks with min |
| `price_quote_builder` | Price Quote Builder | 1. Ask or infer project scope, timeline, and deliverables. |
| `product_copy` | Product Copy | 1. Write a clear headline, 3 benefit-first bullets, and a 2-sentence description. |
| `prompt_optimizer` | Prompt Optimizer | 1. Rewrite vague prompts into Role + Goal + Constraints + Output Format. |
| `python_refactor` | Python Refactor | 1. Simplify code for speed, readability, and lower memory without adding heavy deps. |
| `python_speed` | Python Speed | Profile slow loops and replace bottlenecks with dicts, sets, generators, caching, or SQLit |
| `quick_translate` | Quick Translate | 1. Translate incoming DMs or outgoing replies naturally (preserving casual tone/slang). |
| `reels_script` | Reels Script | Write 30-60s scripts with a 2-second hook, visual beat cues, tight pacing, and crisp CTA. |
| `regex_builder` | Regex Builder | 1. Provide the cleanest regex + short breakdown of each token. |
| `release_notes` | Release Notes | 1. Summarize git commits or bullet changes into user-facing highlights. |
| `reply_style` | Reply Style | - Short, warm, natural tone matching the sender. |
| `resume_polish` | Resume Polish | 1. Rewrite bullets into Action + Metric + Outcome format without buzzwords. |
| `schema_designer` | Schema Designer | Design clean SQLite/Postgres tables, indexes, FTS5 search, and safe migration steps. |
| `security_audit` | Security Audit | 1. Check code/configs for hardcoded API keys, SQL injection, weak chmod, and unsafe shell  |
| `self_improve` | Self-Improving Loop | 1. After corrections or a 3+ step workflow, distill reusable steps. |
| `seo_meta` | SEO Meta | 1. Write an exact 55-char Title, 150-char Meta Description, and H1/H2 outline. |
| `shopify_cro` | Shopify CRO | Audit product pages for trust, clarity, mobile speed, and checkout conversion lifts. |
| `sop_writer` | SOP Writer | 1. Convert any messy process into a numbered, repeatable SOP with verification checks. |
| `spam_filter` | Spam Filter | 1. Flag crypto promos, cold bots, phishing links, and mass forwards as Ignore. |
| `sql_helper` | SQL Helper | 1. Write clean SQLite/Postgres queries and explain joins/filters. |
| `story_planner` | Story Planner | 1. Map a 5-slide Story sequence: Hook -> Context -> Proof -> Poll -> CTA. |
| `study_feynman` | Feynman Study | Explain complex topics in plain language, then quiz understanding with 3 active-recall que |
| `study_tutor` | Study Tutor | 1. Explain the concept simply with 1 real-world analogy and 1 concrete example. |
| `task_decompose` | Sub-Task Decomposition | 1. Break large goals into 3-5 independent steps and combine cleanly. |
| `telegram_ops` | Telegram Ops | Manage Telegram channels, bot commands, community replies, and concise broadcast posts. |
| `termux_helper` | Termux Helper | 1. Solve Android Termux package, storage, wake-lock, and background service issues. |
| `termux_power` | Termux Power | Give exact pkg/pip commands, termux-wake-lock, storage paths, and battery-safe background  |
| `thread_writer` | Thread Writer | 1. Turn one idea into a 5-7 post X/Telegram thread. |
| `time_blocker` | Time Blocker | 1. Turn a to-do list into a realistic time-blocked day with 15-min buffers. |
| `tone_matcher` | Tone Matcher | 1. Analyze the sender's last message (formal, casual, Hinglish, brief). |
| `travel_planner` | Travel Planner | 1. Build a compact day-by-day itinerary with transit buffers and realistic local tips. |
| `triage_inbox` | Triage Inbox | 1. Call fetch_unread(platform='all'). |
| `viral_hooks` | Viral Hooks | 1. Write 5 short scroll-stopping hooks (contrarian, curiosity, proof, mistake, direct bene |
| `web_research` | Web Research | 1. Call web_fetch on target URLs to read full content. |
| `weekly_review` | Weekly Review | 1. Review saved memories, pending drafts, and open leads. |
| `whatsapp_ops` | WhatsApp Ops | Draft natural, human replies and follow-ups; avoid spam patterns and always queue for appr |
| `workout_planner` | Workout Planner | Build progressive-overload splits matched to available equipment, recovery, and goals. |
| `youtube_script` | YouTube & Shorts Script | 1. Structure: 3-sec Hook -> Problem -> 3 Fast Points -> Single CTA. |
| `youtube_seo` | YouTube SEO | Craft high-CTR titles, 3-word thumbnail text ideas, timestamps, and searchable description |
