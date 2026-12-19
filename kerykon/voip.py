from __future__ import annotations
import base64, os, urllib.parse, urllib.request
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape
from .termux_tools import _resolve_number


def _env(key: str) -> str:
    val = os.environ.get(key, "").strip()
    if val:
        return val
    env_file = Path.home() / ".kerykon" / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith(f"{key}="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def voip_call(target: str, message: str) -> str:
    sid = _env("TWILIO_SID")
    tok = _env("TWILIO_AUTH_TOKEN")
    src = _env("TWILIO_FROM")
    if not (sid and tok and src):
        return "VoIP not configured. Add TWILIO_SID, TWILIO_AUTH_TOKEN, and TWILIO_FROM to ~/.kerykon/.env."

    to_num = target.strip()
    if not to_num.replace("+", "").replace("-", "").replace(" ", "").isdigit():
        num, _name, _err = _resolve_number(target)
        if not num:
            return f"Could not resolve a phone number for {target}."
        to_num = num

    twiml = f"<Response><Say>{xml_escape(message)}</Say></Response>"
    data = urllib.parse.urlencode({"To": to_num, "From": src, "Twiml": twiml}).encode("utf-8")
    url = f"https://api.twilio.com/2010-04-01/Accounts/{sid}/Calls.json"
    auth = base64.b64encode(f"{sid}:{tok}".encode("utf-8")).decode("ascii")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Authorization": f"Basic {auth}", "Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return f"VoIP call queued (HTTP {resp.status}) to {to_num}."
    except Exception as e:
        return f"VoIP call failed: {e}"
