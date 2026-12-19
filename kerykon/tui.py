import asyncio, re, shutil, sys, time
from pathlib import Path

R = "\033[0m"; B = "\033[1m"; D = "\033[2m"
GRAD = [(46, 36, 255), (130, 66, 245), (224, 120, 255)]
ANSI_RE = re.compile(r"\033\[[0-9;]*m")
_SKILL_CACHE = {"count": -1, "items": []}

def rgb(r, g, b): return f"\033[38;2;{r};{g};{b}m"

def _mix(t, stops=GRAD):
    t = max(0.0, min(1.0, t))
    if t <= 0.5: u = t * 2; c1, c2 = stops[0], stops[1]
    else: u = (t - 0.5) * 2; c1, c2 = stops[1], stops[2]
    return tuple(int(c1[k] + (c2[k] - c1[k]) * u) for k in range(3))

def grad_text(text, stops=GRAD):
    n = max(len(text) - 1, 1)
    return "".join(f"{rgb(*_mix(i / n, stops))}{ch}" for i, ch in enumerate(text)) + R

def grad_2d(rows, stops=GRAD):
    h, out = max(len(rows) - 1, 1), []
    for y, row in enumerate(rows):
        w = max(len(row) - 1, 1)
        line = "".join(" " if ch == " " else f"{rgb(*_mix((y / h) * 0.72 + (x / w) * 0.28, stops))}{ch}" for x, ch in enumerate(row))
        out.append(line + R)
    return out

def grad_3d_title(rows, stops=GRAD):
    h0, w0 = len(rows), len(rows[0])
    g = [r + " " for r in rows] + [" " * (w0 + 1)]
    out = []
    for y in range(h0 + 1):
        line = []
        for x in range(w0 + 1):
            ch = g[y][x]
            t = (y / max(h0, 1)) * 0.72 + (x / max(w0, 1)) * 0.28
            c = _mix(t, stops)
            if ch == "█":
                line.append(f"{rgb(*c)}█")
            else:
                L = x > 0 and g[y][x - 1] == "█"
                U = y > 0 and g[y - 1][x] == "█"
                UL = x > 0 and y > 0 and g[y - 1][x - 1] == "█"
                sh = ""
                if L and U: sh = "╔"
                elif L: sh = "║" if UL else "╗"
                elif U: sh = "═" if UL else "╚"
                elif UL: sh = "╝"
                if False:
                    sc = tuple(int(v * 0.32) for v in c)
                    line.append(f"{rgb(*sc)}{sh}")
                else:
                    line.append(" ")
        out.append("".join(line) + R)
    return out

def _vis(s): return len(ANSI_RE.sub("", s))
def _pad(s, w): return s + " " * max(0, w - _vis(s))

TITLE = [
    "██  ██ ██████ █████  ██  ██ ██  ██  ████  ██  ██",
    "██ ██  ██     ██  ██ ██  ██ ██ ██  ██  ██ ███ ██",
    "████   █████  █████   ████  ████   ██  ██ ██████",
    "██ ██  ██     ██ ██    ██   ██ ██  ██  ██ ██ ███",
    "██  ██ ██████ ██  ██   ██   ██  ██  ████  ██  ██",
]

LOGO = [
    "   ███         ███   ",
    "   ███▄▄▄▄▄▄▄▄▄███   ",
    "   ███████████████   ",
    "   ███   ███   ███   ",
    "▄▄▄███▄▄▄███▄▄▄███▄▄▄",
    "█████████████████████",
    "   ███████████████   ",
    "   ███▀▀▀▀▀▀▀▀▀███   ",
    "   ███         ███   ",
]

class Spinner:
    FRAMES = "⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"
    def __init__(self, label="thinking"):
        self.label = label; self._task = None; self._stop = False
    async def _run(self):
        i, t0 = 0, time.time()
        while not self._stop:
            f = grad_text(self.FRAMES[i % len(self.FRAMES)])
            sys.stdout.write(f"\r{f} {D}{self.label} ({time.time()-t0:.1f}s){R}   ")
            sys.stdout.flush(); i += 1
            await asyncio.sleep(0.08)
    async def __aenter__(self):
        self._task = asyncio.create_task(self._run()); return self
    async def __aexit__(self, *_):
        self._stop = True
        if self._task: await self._task
        sys.stdout.write("\r" + " " * 46 + "\r"); sys.stdout.flush()

def pick_skills(skills_dir: Path, prompt: str, top: int = 8):
    files = sorted(skills_dir.glob("*.md"))
    if len(files) != _SKILL_CACHE["count"]:
        items = [(f.stem, " ".join(f.read_text(encoding="utf-8", errors="ignore").splitlines()[:2]).lower()) for f in files]
        _SKILL_CACHE["count"] = len(files); _SKILL_CACHE["items"] = items
    words = set(re.findall(r"[a-z0-9_]+", prompt.lower()))
    scored = sorted(((sum(3 if w in n else 1 for w in words if w in n or w in m), n) for n, m in _SKILL_CACHE["items"]), reverse=True)
    picked = [n for s, n in scored[:top] if s > 0]
    for n, _ in _SKILL_CACHE["items"]:
        if len(picked) >= top: break
        if n not in picked: picked.append(n)
    return picked

def render_banner(model, home, n_skills, n_tools, vault_count=0, mode="default", sid="local"):
    cols = max(52, min(shutil.get_terminal_size((54, 24)).columns, 74))
    w = cols - 2; short_home = str(home).replace(str(Path.home()), "~")
    short_m = model.split("/")[-1]
    lc, mc, rc = rgb(*GRAD[0]), rgb(*GRAD[1]), rgb(*GRAD[2])
    print()
    pad_t = " " * max(0, (cols - 49) // 2)
    _hbg = ""
    print(f"{_hbg}{' ' * cols}{R}")
    for row in grad_3d_title(TITLE):
        _rp = max(0, cols - len(pad_t) - _vis(row))
        print(f"{_hbg}{pad_t}{B}{row.replace(R, R + _hbg)}{' ' * _rp}{R}")
    sub = "Rezuca · Personal AI Agent · v1.1.1"
    _sp = max(0, (cols - len(sub)) // 2)
    print(f"{_hbg}{' ' * _sp}{D}{sub}{R}{_hbg}{' ' * max(0, cols - _sp - len(sub))}{R}")
    print(grad_text("╭" + "─" * w + "╮"))
    info = [
        f"{B}{grad_text('Kerykon')}{R}",
        f"{D}Rezuca · Personal Agent{R}",
        f"{mc}Model:{R}  {short_m}",
        f"{mc}Tools:{R}  {n_tools} {D}(pruned){R}",
        f"{mc}Skills:{R} {n_skills} {D}(cached){R}",
        f"{mc}Vault:{R}  {vault_count} {D}(KeryDB){R}",
        f"{mc}Mode:{R}   {mode}",
        f"{mc}Home:{R}   {short_home}",
        f"{rc}● ready{R} {D}· sid:{sid}{R}",
    ]
    for lrow, irow in zip(grad_2d(LOGO), info):
        print(f"{lc}│{R}{_pad(f' {lrow}  {irow}', w)}{rc}│{R}")
    print(grad_text("├" + "─" * w + "┤"))
    body = [
        f" {B}{grad_text('• Available Tools')}{R} {D}({n_tools} active){R}",
        f"  {mc}memory:{R} remember_fact, save_entity, recall_vault",
        f"  {mc}agent:{R}  delegate_task, read_skill, save_skill",
        f"  {mc}inbox:{R}  fetch_unread, queue_reply",
        f"  {mc}system:{R} read/write_file, web_fetch, run_shell",
        f"  {mc}cron:{R}   add_routine, list_routines",
        f" {B}{grad_text('• Features & Shortcuts')}{R}",
        f"  {D}Auto-compact · 429 fallback · Loop guard · MCP{R}",
        f"  {grad_text('/brief /triage /delegate /vault /skills /help')}",
    ]
    for ln in body:
        print(f"{lc}│{R}{_pad(ln, w)}{rc}│{R}")
    print(grad_text("╰" + "─" * w + "╯") + "\n")

def render_status(tin, tout, elapsed, mode, vault_count=0):
    fill = max(1, min(10, int((tin + tout) / 500) + 1))
    fill = max(1, min(6, int((tin + tout) / 700) + 1)); bar = grad_text("█" * fill) + D + "░" * (6 - fill) + R
    import shutil as _sh
    bg = "\033[48;2;20;18;38m"
    raw = f"{D}[{bar}{D}] {tin}+{tout} · {elapsed:.1f}s · v:{vault_count}{R}"
    _w = max(20, _sh.get_terminal_size((60, 24)).columns)
    _pad = max(0, _w - _vis(raw) - 2)
    print(f"{bg} {raw.replace(R, R + bg)}{' ' * _pad} {R}\n")


def _fmt_md_inline(text: str, bg: str) -> str:
    import re as _re
    fg = "\033[38;2;245;245;247m"
    # inline `code`
    text = _re.sub(r"`([^`]+)`", lambda m: f"\033[38;2;147;197;253m{m.group(1)}\033[0m{bg}{fg}", text)
    # **bold**
    text = _re.sub(r"\*\*([^*]+)\*\*", lambda m: f"\033[1;38;2;255;255;255m{m.group(1)}\033[0m{bg}{fg}", text)
    # *italic*
    text = _re.sub(r"(?<!\*)\*([^*\n]+)\*(?!\*)", lambda m: f"\033[3m{m.group(1)}\033[0m{bg}{fg}", text)
    return text


def render_reply(text: str) -> None:
    """Render an assistant reply inside a Midnight Violet card with Markdown styling and ▌ rail."""
    import re as _re, shutil as _sh, textwrap as _tw
    bg = "\033[48;2;34;30;58m"
    fg = "\033[38;2;245;245;247m"
    rail = f"{bg}\033[38;2;167;139;250m▌{R}{bg}{fg} "
    w = max(24, _sh.get_terminal_size((60, 24)).columns)
    inner_w = max(12, w - 3)
    for raw in (text or "").strip().replace("\n\n", "\n").splitlines():
        st = raw.strip()
        if not st:
            print(f"{rail}{' ' * inner_w} {R}")
            continue
        if _re.fullmatch(r"[-*_]{3,}", st):
            bar = "─" * min(inner_w, 28)
            print(f"{bg}\033[38;2;167;139;250m▌{R}{bg}\033[38;2;92;84;130m {bar}{' ' * max(0, inner_w - len(bar))} {R}")
            continue
        hm = _re.match(r"^(#{1,3})\s+(.*)", st)
        if hm:
            htxt = hm.group(2).strip()
            for hl in (_tw.wrap(htxt, inner_w) or [htxt]):
                pad = max(0, inner_w - len(hl))
                print(f"{bg}\033[38;2;167;139;250m▌{R}{bg}\033[1;38;2;196;181;253m {hl}{' ' * pad} {R}")
            continue
        for ln in (_tw.wrap(raw, inner_w) or [""]):
            styled = _fmt_md_inline(ln, bg)
            pad = max(0, inner_w - _vis(styled))
            print(f"{rail}{styled}{' ' * pad} {R}")

