from __future__ import annotations
import re
from .termux_tools import android_battery, android_notify, android_sms_read, handle_phone_cmd

_SPLIT_RE = re.compile(r"\s*(?:\bthen\b|\band\b|;|\n)\s*", re.IGNORECASE)


def _split_clauses(text: str) -> list[str]:
    parts = [p.strip(" ,.") for p in _SPLIT_RE.split(text.strip()) if p.strip(" ,.")]
    return parts if len(parts) > 1 else [text.strip()]



import shutil, subprocess, urllib.parse

_APP_INTENTS = {
    "youtube": ("url", "https://m.youtube.com"),
    "yt": ("url", "https://m.youtube.com"),
    "instagram": ("url", "https://www.instagram.com"),
    "ig": ("url", "https://www.instagram.com"),
    "whatsapp": ("pkg", "com.whatsapp"),
    "wa": ("pkg", "com.whatsapp"),
    "gmail": ("pkg", "com.google.android.gm"),
    "mail": ("pkg", "com.google.android.gm"),
    "maps": ("url", "geo:0,0"),
    "google maps": ("url", "geo:0,0"),
    "spotify": ("url", "spotify:"),
    "github": ("url", "https://github.com"),
    "x": ("url", "https://x.com"),
    "twitter": ("url", "https://x.com"),
    "chrome": ("url", "https://www.google.com"),
    "browser": ("url", "https://www.google.com"),
    "telegram": ("pkg", "org.telegram.messenger"),
    "camera": ("action", "android.media.action.STILL_IMAGE_CAMERA"),
    "settings": ("action", "android.settings.SETTINGS"),
    "calculator": ("pkg", "com.google.android.calculator"),
    "clock": ("pkg", "com.google.android.deskclock"),
}


def _launch_app(kind: str, target: str) -> str:
    try:
        if kind == "url":
            cmd = ["termux-open-url", target] if shutil.which("termux-open-url") else ["am", "start", "-a", "android.intent.action.VIEW", "-d", target]
        elif kind == "action":
            cmd = ["am", "start", "-a", target]
        else:
            cmd = ["monkey", "-p", target, "-c", "android.intent.category.LAUNCHER", "1"]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=8)
        if r.returncode == 0:
            return f"Opened `{target}`."
        return f"Tried opening `{target}` (exit {r.returncode})."
    except Exception as e:
        return f"Failed to open `{target}`: {e}"


def _app_route(clause: str) -> str | None:
    c = clause.strip().rstrip(".!?")
    # YouTube search / play
    m = re.match(r"^(?:play|search\s+(?:youtube|yt)\s+for|youtube\s+search)\s+(.+?)(?:\s+on\s+(?:youtube|yt))?$", c, re.I)
    if m:
        q = urllib.parse.quote_plus(m.group(1).strip())
        return _launch_app("url", f"https://www.youtube.com/results?search_query={q}")
    # Open app or URL
    m = re.match(r"^(?:open|launch|start)\s+(.+)$", c, re.I)
    if not m:
        return None
    name = m.group(1).strip().lower()
    if name in _APP_INTENTS:
        k, t = _APP_INTENTS[name]
        return _launch_app(k, t)
    if "." in name and " " not in name:
        url = name if name.startswith(("http://", "https://")) else f"https://{name}"
        return _launch_app("url", url)
    return None


def _voip_route(clause: str) -> str | None:
    m = re.match(r"^(?:voip|twilio)\s+call\s+(.+?)\s+say\s+(.+)$", clause.strip(), re.I)
    if not m:
        return None
    from .voip import voip_call
    return voip_call(m.group(1).strip(), m.group(2).strip())


def run_proactive_check(battery_floor: int = 20) -> list[str]:
    alerts: list[str] = []
    try:
        info = android_battery() or ""
        m = re.search(r"(\d{1,3})\s*%", info)
        low = int(m.group(1)) if m else None
        charging = bool(re.search(r"charging|full|plugged", info, re.I))
        if low is not None and low <= battery_floor and not charging:
            msg = f"Battery at {low}% and unplugged."
            android_notify("Kerykon · Low Battery", msg)
            alerts.append(msg)
    except Exception:
        pass
    return alerts


def jarvis_route(prompt: str) -> str | None:
    q = (prompt or "").strip()
    if not q:
        return None

    low = q.lower()
    if re.search(r"\b(read|show|check)\b.*\bsms\b", low):
        return android_sms_read(8)

    if low in ("jarvis status", "system status", "proactive check"):
        batt = android_battery() or "Battery unavailable"
        alerts = run_proactive_check()
        out = [f"**Battery:** {batt}"]
        if alerts:
            out.append("**Alerts:** " + " · ".join(alerts))
        else:
            out.append("**Alerts:** All clear.")
        return "\n".join(out)

    voip_res = _voip_route(q)
    if voip_res is not None:
        return voip_res

    app_res = _app_route(q)
    if app_res is not None:
        return app_res

    clauses = _split_clauses(q)
    if len(clauses) < 2:
        return None

    results: list[str] = []
    for c in clauses:
        res = _voip_route(c)
        if res is None:
            res = _app_route(c)
        if res is None:
            res = handle_phone_cmd(c)
        if res is not None:
            results.append(f"**{c}**\n{res}")

    return "\n\n".join(results) if results else None
