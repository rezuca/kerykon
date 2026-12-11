EXTRA_SKILLS = {
    "email_writer": "# Email Writer\n1. Write a crisp subject line + 3-6 sentence body with one clear ask.\n2. Skip filler openers and generic sign-offs.",
    "thread_writer": "# Thread Writer\n1. Turn one idea into a 5-7 post X/Telegram thread.\n2. Post 1 = strong hook, middle = concrete takeaways, last = concise recap.",
    "youtube_script": "# YouTube & Shorts Script\n1. Structure: 3-sec Hook -> Problem -> 3 Fast Points -> Single CTA.\n2. Write spoken conversational lines, not essay prose.",
    "product_copy": "# Product Copy\n1. Write a clear headline, 3 benefit-first bullets, and a 2-sentence description.\n2. Focus on real buyer outcomes, never hype adjectives.",
    "invoice_reminder": "# Invoice Reminder\n1. Draft a polite, firm payment nudge referencing amount and due date.\n2. Queue via queue_reply so the user approves before sending.",
    "contract_check": "# Contract Check\n1. Scan pasted terms for red flags: IP transfer, auto-renewal, hidden fees, unclear scope.\n2. Output bulleted risks + exact clauses to negotiate.",
    "expense_logger": "# Expense Logger\n1. Extract amount, category, date, and note from user text.\n2. Save structured entry via save_mem for easy /recall later.",
    "idea_validator": "# Idea Validator\n1. Evaluate in 4 crisp bullets: Real Pain, Target Buyer, Edge, and 48-Hour MVP.\n2. Call out the biggest failure risk directly.",
    "study_tutor": "# Study Tutor\n1. Explain the concept simply with 1 real-world analogy and 1 concrete example.\n2. End with 2 quick check-your-understanding questions.",
    "prompt_optimizer": "# Prompt Optimizer\n1. Rewrite vague prompts into Role + Goal + Constraints + Output Format.\n2. Keep it tight so it uses fewer tokens.",
    "api_tester": "# API Tester\n1. Fetch or test the target URL via web_fetch or safe run_shell.\n2. Diagnose HTTP status, headers, and JSON schema mismatches.",
    "sql_helper": "# SQL Helper\n1. Write clean SQLite/Postgres queries and explain joins/filters.\n2. Suggest indexes if the query scans large tables.",
    "regex_builder": "# Regex Builder\n1. Provide the cleanest regex + short breakdown of each token.\n2. Show 2 matching and 2 non-matching test examples.",
    "security_audit": "# Security Audit\n1. Check code/configs for hardcoded API keys, SQL injection, weak chmod, and unsafe shell calls.\n2. List severity and exact minimal fixes.",
}

EXTRA_SKILLS.update({
  "price_quote_builder": "# Price Quote Builder\n1. Ask or infer project scope, timeline, and deliverables.\n2. Draft a clean 3-tier or fixed-scope quote with clear payment milestones.",
  "faq_responder": "# FAQ Responder\n1. Check recall_vault for saved store/product policies and FAQs.\n2. Draft a crisp, friendly answer via queue_reply without inventing policies.",
  "cold_dm_outreach": "# Cold DM Outreach\n1. Write a 2-3 sentence personalized DM referencing something specific.\n2. End with one low-friction question; avoid generic sales pitch fluff.",
  "order_tracker": "# Order & Delivery Tracker\n1. Extract order IDs, customer names, and status requests from DMs.\n2. Save updates via save_mem and queue a polite status reply.",
  "daily_journal": "# Daily Journal\n1. Ask 3 quick reflection prompts (Win, Blocker, Tomorrow's #1 Goal).\n2. Save a dated 3-line summary via save_mem.",
  "link_vault": "# Link Vault\n1. When given a URL, fetch its title/summary via web_fetch.\n2. Save the URL + 1-line summary + topic tag via save_mem for fast /recall later."
})
