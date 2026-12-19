from __future__ import annotations
import re
from .termux_tools import android_battery, android_notify, handle_phone_cmd

_SPLIT_RE = re.compile(r"\s*(?:\bthen\b|\band\b|;|\n)\s*", re.IGNORECASE)


def _split_clauses(text: str) -> list[str]:
    parts = [p.strip(" ,.") for p in _SPLIT_RE.split(text.strip()) if p.strip(" ,.")]
    return parts if len(parts) > 1 else [text.strip()]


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

    clauses = _split_clauses(q)
    if len(clauses) < 2:
        return None

    results: list[str] = []
    for c in clauses:
        res = _voip_route(c)
        if res is None:
            res = handle_phone_cmd(c)
        if res is not None:
            results.append(f"**{c}**\n{res}")

    return "\n\n".join(results) if results else None
