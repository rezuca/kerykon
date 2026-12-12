# Kerykon Built-in Tools

Kerykon ships with **46 built-in tools** (`kerykon/tools.py` + `kerykon/tools_extra.py`).

| # | Tool | Description |
|---|---|---|
| 1 | `remember_fact` | Save a durable user/project fact to long-term memory |
| 2 | `save_entity` | Store a person, client, or project profile in the vault |
| 3 | `recall_vault` | Search all saved facts, entities, and past history via FTS5 |
| 4 | `delegate_task` | Delegate a research, summary, or draft subtask to a fast worker subagent |
| 5 | `read_skill` | Load full instructions for a skill by name |
| 6 | `save_skill` | Create or update a reusable markdown skill |
| 7 | `fetch_unread` | Fetch unread social/messaging inbox items |
| 8 | `queue_reply` | Queue an outgoing reply draft for user approval |
| 9 | `read_file` | Read a local file (first 4000 chars) |
| 10 | `write_file` | Write text to a local file |
| 11 | `web_fetch` | Fetch text from an HTTP/HTTPS URL |
| 12 | `run_shell` | Run a safe local shell command |
| 13 | `add_routine` | Schedule a recurring background prompt |
| 14 | `list_routines` | List active scheduled routines |
| 15 | `forget_fact` | Delete saved facts matching a query |
| 16 | `list_facts` | List top saved facts from Vault |
| 17 | `export_vault` | Export facts and entities to a markdown file |
| 18 | `list_skills` | List available skills matching filter |
| 19 | `list_drafts` | List pending outgoing message drafts |
| 20 | `append_file` | Append text to an existing file |
| 21 | `patch_file` | Replace exact text once inside a file |
| 22 | `list_dir` | List files and folders in a directory |
| 23 | `search_files` | Search for text across files in a folder |
| 24 | `file_info` | Get file size and modified time |
| 25 | `delete_file` | Delete a single file safely (never dirs) |
| 26 | `http_json` | Send GET or POST JSON request to an API |
| 27 | `check_url` | Check HTTP status code and latency of a URL |
| 28 | `dns_lookup` | Resolve IP address for a domain name |
| 29 | `extract_links` | Extract all HTTP links from a webpage |
| 30 | `sys_info` | Get OS, Python version, CPU count, and cwd |
| 31 | `env_get` | Read a safe non-secret environment variable |
| 32 | `git_status` | Show git status and branch for a repo |
| 33 | `git_diff` | Show recent git diff or last 5 commits |
| 34 | `git_commit` | Stage all changes and commit in a repo |
| 35 | `calc` | Evaluate a safe math expression |
| 36 | `json_parse` | Pretty-print or validate a JSON string |
| 37 | `csv_summary` | Inspect headers and row count of a CSV file |
| 38 | `hash_text` | Compute sha256 or md5 hash of text |
| 39 | `base64_conv` | Encode or decode base64 text |
| 40 | `gen_password` | Generate a secure random password |
| 41 | `now_time` | Get current local date, time, and weekday |
| 42 | `remove_routine` | Delete a scheduled routine by ID |
| 43 | `count_lines` | Count lines, words, and chars in a file |
| 44 | `ping_host` | Test TCP reachability to host:port |
| 45 | `parallel_tasks` | Run up to 5 subtasks concurrently using parallel worker subagents |
| 46 | `run_sandbox` | Execute Python or shell code in Docker (if available) or isolated temp dir |
