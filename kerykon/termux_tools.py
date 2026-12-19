"""Native Android tools via termux-api (graceful fallback on non-Termux)."""
from __future__ import annotations
import json, re, shutil, subprocess


def _run(cmd: list[str], inp: str | None = None, timeout: int = 12) -> str:
    if not shutil.which(cmd[0]):
        return f"{cmd[0]} not installed (run: pkg install termux-api + install Termux:API app from F-Droid)"
    try:
        r = subprocess.run(cmd, input=inp, text=True, capture_output=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return f"{cmd[0]} timed out (check Termux:API app permissions & disable battery restriction)"
    return (r.stdout or r.stderr or "ok").strip()


def android_battery() -> str:
    raw = _run(["termux-battery-status"])
    try:
        b = json.loads(raw)
        return f"Battery: {b.get('percentage')}% · {b.get('status', '?').lower()} · {b.get('temperature', '?')}°C"
    except Exception:
        return raw


def android_clipboard(text: str = "") -> str:
    return _run(["termux-clipboard-set"], inp=text) if text else _run(["termux-clipboard-get"])


def android_notify(title: str, content: str) -> str:
    return _run(["termux-notification", "--title", title, "--content", content])


def android_speak(text: str, lang: str | None = None) -> str:
    cmd = ["termux-tts-speak"]
    if lang:
        cmd += ["-l", LANG_MAP.get(lang.lower(), lang)]
    cmd.append(text)
    if not shutil.which(cmd[0]):
        return "termux-tts-speak not installed"
    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    return f"Speaking ({lang or 'default'})..."

LANG_MAP = {
    "hi": "hi-IN", "hindi": "hi-IN",
    "bn": "bn-IN", "bengali": "bn-IN", "bangla": "bn-IN",
    "en": "en-IN", "english": "en-IN",
    "ur": "ur-PK", "urdu": "ur-PK",
    "ta": "ta-IN", "tamil": "ta-IN",
    "te": "te-IN", "telugu": "te-IN",
    "es": "es-ES", "spanish": "es-ES",
    "fr": "fr-FR", "french": "fr-FR",
    "ar": "ar-SA", "arabic": "ar-SA",
    "ja": "ja-JP", "japanese": "ja-JP",
}


def android_listen() -> str:
    return _run(["termux-speech-to-text"], timeout=25)



def _resolve_number(target: str) -> tuple[str | None, str | None, str | None]:
    """Return (name, number, error)."""
    t = target.strip()
    if not t:
        return None, None, "Give a contact name or phone number."
    if re.fullmatch(r"[\d\s+\-()]+", t) and sum(c.isdigit() for c in t) >= 3:
        num = re.sub(r"[\s\-()]", "", t)
        return num, num, None
    raw = _run(["termux-contact-list"])
    try:
        contacts = json.loads(raw)
    except Exception:
        return None, None, f"Could not read contacts (grant Contacts permission to Termux:API): {raw[:100]}"
    tl = t.lower()
    exact = [c for c in contacts if c.get("name", "").strip().lower() == tl]
    matches = exact or [c for c in contacts if tl in c.get("name", "").lower()]
    if not matches:
        return None, None, f"No contact found for '{t}'"
    if len(matches) > 1:
        opts = ", ".join(f"{c.get('name')} ({c.get('number')})" for c in matches[:5])
        return None, None, f"Multiple matches: {opts}"
    c = matches[0]
    num = re.sub(r"[\s\-()]", "", str(c.get("number", "")))
    if not num:
        return None, None, f"No phone number saved for {c.get('name')}"
    return c.get("name", num), num, None


def android_call(target: str) -> str:
    name, num, err = _resolve_number(target)
    if err:
        return err
    res = _run(["termux-telephony-call", num])
    return f"Calling {name} ({num})..." if res in ("ok", "") else res


def android_call_log(limit: int = 8) -> str:
    raw = _run(["termux-call-log", "-l", str(limit)])
    try:
        rows = json.loads(raw)
    except Exception:
        return raw[:200]
    if not rows:
        return "No recent calls."
    out = ["Recent calls:"]
    for r in rows[:limit]:
        who = r.get("name") or r.get("phone_number") or "Unknown"
        kind = (r.get("type") or "?").lower()
        dur = r.get("duration") or "0s"
        when = r.get("date", "")
        out.append(f"- {who} · {kind} · {dur} · {when}")
    return "\n".join(out)


def android_sms_read(limit: int = 6) -> str:
    raw = _run(["termux-sms-list", "-l", str(limit)])
    try:
        msgs = json.loads(raw)
    except Exception:
        return raw[:200]
    if not msgs:
        return "No SMS messages found."
    out = ["Recent SMS:"]
    for m in msgs[:limit]:
        who = m.get("address") or "Unknown"
        body = (m.get("body") or "").replace("\n", " ").strip()
        if len(body) > 90:
            body = body[:87] + "..."
        when = m.get("received", "")
        out.append(f"- {who} ({when}): {body}")
    return "\n".join(out)


def android_sms_send(target: str, message: str) -> str:
    msg = message.strip()
    if not msg:
        return "Usage: sms <name or number> <message>"
    name, num, err = _resolve_number(target)
    if err:
        return err
    res = _run(["termux-sms-send", "-n", num, msg])
    return f"SMS sent to {name} ({num})" if res in ("ok", "") else res




def android_buzz(title: str, content: str) -> str:
    n = android_notify(title, content)
    if shutil.which("termux-vibrate"):
        subprocess.Popen(["termux-vibrate", "-d", "250"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return n if n else f"Pinged: {title}"


def android_morning() -> str:
    parts = ["Morning Brief (v1.1.1):"]
    parts.append(android_battery())
    parts.append(android_call_log(3))
    parts.append(android_sms_read(4))
    try:
        from kerykon.social import SocialHub
        hub = SocialHub()
        if hasattr(hub, "_fetch_gmail_unread_sync"):
            emails = hub._fetch_gmail_unread_sync(limit=4)
            if emails:
                parts.append(f"Unread Gmail ({len(emails)}):")
                for e in emails[:4]:
                    if isinstance(e, dict):
                        parts.append(f"- {e.get('from', '?')}: {e.get('subject', '?')}")
                    else:
                        parts.append(f"- {str(e)[:80]}")
    except Exception:
        pass
    return "\n".join(parts)


PHONE_HELP = (
    "Phone shortcuts (0 tokens):\n"
    "- call <name|num>        dial a contact or number\n"
    "- calls                  recent call log\n"
    "- sms                    read latest SMS inbox\n"
    "- sms <name|num> <msg>   send an SMS\n"
    "- battery                battery % & temp\n"
    "- torch on | off         flashlight\n"
    "- vol <0-15>             media volume\n"
    "- say <lang> <text>      speak in any language (hi/bn/en/es/ar...)\n- listen                 voice-to-text via mic\n- sms tr <lang>          translate latest SMS\n- callscript <lang> <x>  natural phone script in <lang>\n- langs                  supported languages\n- morning                battery + calls + SMS + Gmail brief\n- voice                  hands-free mic loop (say stop)\n- buzz <title> | <msg>   notification + vibrate\n"
    "- notify <title> | <msg> send notification\n"
    "- clip [text]            read or copy clipboard"
)


def handle_phone_cmd(q: str) -> str | None:
    """Zero-token router for simple Android commands. Returns None if not a phone cmd."""
    s = q.strip()
    low = s.lower()
    if low in ("/phone", "phone"):
        return PHONE_HELP
    if low in ("/morning", "morning", "brief", "morning brief"):
        return android_morning()
    if low.startswith(("/buzz ", "buzz ")):
        rest = s.split(None, 1)[1]
        t, m = (rest.split("|", 1) + [""])[:2]
        return android_buzz(t.strip(), (m.strip() or t.strip()))
    if any(k in low for k in ("what's my battery", "whats my battery", "battery level", "how much battery", "charge level")):
        return android_battery()
    if any(k in low for k in ("who called", "missed call", "recent call", "last call")):
        return android_call_log()
    if any(k in low for k in ("read my text", "read my sms", "check message", "any sms", "latest sms")):
        return android_sms_read()
    if "turn on flashlight" in low or "turn on torch" in low:
        return _run(["termux-torch", "on"])
    if "turn off flashlight" in low or "turn off torch" in low:
        return _run(["termux-torch", "off"])
    if any(k in low for k in ("what did i copy", "show clipboard", "read clipboard")):
        return android_clipboard()

        return PHONE_HELP
    if low.startswith(("/call ", "call ")):
        return android_call(s.split(None, 1)[1])
    if low in ("/calls", "calls", "/calllog", "calllog", "call log", "recent calls"):
        return android_call_log()
    if low in ("/sms", "sms", "texts", "read sms", "check sms"):
        return android_sms_read()
    if low.startswith(("/sms ", "sms ", "/text ", "text ")):
        rest = s.split(None, 1)[1].strip()
        parts = rest.split(None, 1)
        if len(parts) < 2:
            return "Usage: sms <name or number> <message>"
        return android_sms_send(parts[0], parts[1])
    if low in ("/battery", "battery"):
        return android_battery()
    if low in ("/torch on", "torch on", "flashlight on"):
        return _run(["termux-torch", "on"])
    if low in ("/torch off", "torch off", "flashlight off"):
        return _run(["termux-torch", "off"])
    if low.startswith(("/vol ", "vol ")):
        lvl = s.split(None, 1)[1].strip()
        return _run(["termux-volume", "music", lvl])
    if low in ("/langs", "langs"):
        return "Languages: " + ", ".join(sorted({k for k in LANG_MAP if len(k) == 2})) + " (or full names like hindi, bengali, arabic)"
    if low in ("/listen", "listen", "/mic", "mic"):
        return android_listen()
    if low.startswith(("/say ", "say ")):
        rest = s.split(None, 1)[1].strip()
        parts = rest.split(None, 1)
        if len(parts) == 2 and parts[0].lower() in LANG_MAP:
            return android_speak(parts[1], parts[0])
        return android_speak(rest)
    if low.startswith(("/notify ", "notify ")):
        rest = s.split(None, 1)[1]
        t, m = (rest.split("|", 1) + [""])[:2]
        return android_notify(t.strip(), (m.strip() or t.strip()))
    if low == "/clip" or low == "clip":
        return android_clipboard()
    if low.startswith(("/clip ", "clip ")):
        return android_clipboard(s.split(None, 1)[1])
    return None
