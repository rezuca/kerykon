# Kerykon Built-In Tools (44 Tools)

Kerykon uses **dynamic tool pruning** (`pick_tools`) to inject only the 3–12 relevant tools needed for your current prompt, keeping token usage and latency minimal.

| Tool | Description | Parameters |
|---|---|---|
| `remember_fact` | Save a durable user/project fact to long-term memory | `key, value, tag, importance` |
| `save_entity` | Store a person, client, or project profile in the vault | `name, kind, details` |
| `recall_vault` | Search all saved facts, entities, and past history via FTS5 | `query` |
| `delegate_task` | Delegate a research, summary, or draft subtask to a fast worker subagent | `task` |
| `read_skill` | Load full instructions for a skill by name | `name` |
| `save_skill` | Create or update a reusable markdown skill | `name, content` |
| `fetch_unread` | Fetch unread social/messaging inbox items | `platform` |
| `queue_reply` | Queue an outgoing reply draft for user approval | `platform, recipient, body` |
| `read_file` | Read a local file (first 4000 chars) | `path` |
| `write_file` | Write text to a local file | `path, content` |
| `web_fetch` | Fetch text from an HTTP/HTTPS URL | `url` |
| `run_shell` | Run a safe local shell command | `cmd` |
| `add_routine` | Schedule a recurring background prompt | `name, every_min, prompt` |
| `list_routines` | List active scheduled routines | `filter` |
| `forget_fact` | Delete saved facts matching a query | `query` |
| `list_facts` | List top saved facts from Vault | `limit` |
| `export_vault` | Export facts and entities to a markdown file | `path` |
| `list_skills` | List available skills matching filter | `filter` |
| `list_drafts` | List pending outgoing message drafts | `status` |
| `append_file` | Append text to an existing file | `path, content` |
| `patch_file` | Replace exact text once inside a file | `path, old, new` |
| `list_dir` | List files and folders in a directory | `path` |
| `search_files` | Search for text across files in a folder | `path, pattern` |
| `file_info` | Get file size and modified time | `path` |
| `delete_file` | Delete a single file safely (never dirs) | `path` |
| `http_json` | Send GET or POST JSON request to an API | `method, url, body` |
| `check_url` | Check HTTP status code and latency of a URL | `url` |
| `dns_lookup` | Resolve IP address for a domain name | `host` |
| `extract_links` | Extract all HTTP links from a webpage | `url` |
| `sys_info` | Get OS, Python version, CPU count, and cwd | `detail` |
| `env_get` | Read a safe non-secret environment variable | `name` |
| `git_status` | Show git status and branch for a repo | `repo` |
| `git_diff` | Show recent git diff or last 5 commits | `repo` |
| `git_commit` | Stage all changes and commit in a repo | `repo, message` |
| `calc` | Evaluate a safe math expression | `expr` |
| `json_parse` | Pretty-print or validate a JSON string | `raw` |
| `csv_summary` | Inspect headers and row count of a CSV file | `path` |
| `hash_text` | Compute sha256 or md5 hash of text | `algo, text` |
| `base64_conv` | Encode or decode base64 text | `mode, text` |
| `gen_password` | Generate a secure random password | `length` |
| `now_time` | Get current local date, time, and weekday | `tz` |
| `remove_routine` | Delete a scheduled routine by ID | `id` |
| `count_lines` | Count lines, words, and chars in a file | `path` |
| `ping_host` | Test TCP reachability to host:port | `host, port` |
