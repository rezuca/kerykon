"""Native Android tools via termux-api (graceful fallback on non-Termux)."""
from __future__ import annotations
import shutil, subprocess

def _run(cmd: list[str], inp: str | None = None) -> str:
    if not shutil.which(cmd[0]):
        return f"{cmd[0]} not installed (run: pkg install termux-api)"
    r = subprocess.run(cmd, input=inp, text=True, capture_output=True, timeout=10)
    return (r.stdout or r.stderr or "ok").strip()

def android_battery() -> str:
    return _run(["termux-battery-status"])

def android_clipboard(text: str = "") -> str:
    return _run(["termux-clipboard-set"], inp=text) if text else _run(["termux-clipboard-get"])

def android_notify(title: str, content: str) -> str:
    return _run(["termux-notification", "--title", title, "--content", content])

def android_speak(text: str) -> str:
    return _run(["termux-tts-speak", text])
