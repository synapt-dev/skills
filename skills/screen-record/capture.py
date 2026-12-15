#!/usr/bin/env python3
"""screen-record: capture WINDOWS (never the whole screen) as stills or video, for demos.

macOS only. It needs Screen Recording permission, which macOS grants to the app that
launches this script (your terminal), not to a user or a folder; a tmux server started
from that terminal inherits it.

Privacy is structural, not a reminder: full-screen capture is not offered, and a
window is captured only if its owner is on the ALLOWLIST below. A window list on a
normal desktop shows mail and chat apps beside the terminal; a demo clip must never
be able to include them by accident.

Usage:
    capture.py list                                   # on-screen windows: id, owner, title, size
    capture.py still  --owner Terminal --title synapt -o out.png
    capture.py video  --owner Terminal --title synapt -o out.mov --seconds 20
    capture.py still  --id 1169 -o out.png            # by id from `list`
Exit 0 on success; 2 if no window matches or the owner is not allowed; 3 if the
capture tool failed (permission, or the window vanished).
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ALLOWLIST = {"Terminal", "iTerm2", "Ghostty", "Alacritty", "kitty", "WezTerm",
             "Brave Browser", "Google Chrome", "Safari", "Firefox", "Arc",
             "Code", "Cursor", "Finder"}


def windows() -> list[dict]:
    try:
        import Quartz  # pyobjc-framework-Quartz
    except ImportError:
        sys.stderr.write("capture: pip install pyobjc-framework-Quartz (needed to enumerate windows)\n")
        sys.exit(3)
    opts = Quartz.kCGWindowListOptionOnScreenOnly | Quartz.kCGWindowListExcludeDesktopElements
    out = []
    for w in Quartz.CGWindowListCopyWindowInfo(opts, Quartz.kCGNullWindowID):
        if w.get("kCGWindowLayer") != 0:
            continue
        b = w.get("kCGWindowBounds", {})
        out.append({"id": int(w.get("kCGWindowNumber")), "owner": w.get("kCGWindowOwnerName") or "",
                    "title": w.get("kCGWindowName") or "", "w": int(b.get("Width", 0)), "h": int(b.get("Height", 0))})
    return out


def pick(a) -> dict:
    ws = windows()
    if a.id:
        m = [w for w in ws if w["id"] == a.id]
    else:
        m = [w for w in ws if (not a.owner or a.owner.lower() in w["owner"].lower())
             and (not a.title or re.search(a.title, w["title"], re.I))]
    if not m:
        sys.stderr.write("capture: no on-screen window matches; run `capture.py list`\n")
        sys.exit(2)
    w = m[0]
    if w["owner"] not in ALLOWLIST:
        sys.stderr.write(f"capture: owner {w['owner']!r} is not on the allowlist; refusing (privacy rule)\n")
        sys.exit(2)
    if len(m) > 1:
        sys.stderr.write(f"capture: {len(m)} windows match; using id {w['id']} ({w['owner']}: {w['title'][:50]})\n")
    return w


def run(cmd: list[str]) -> None:
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or "could not" in (r.stderr + r.stdout):
        sys.stderr.write(f"capture: {' '.join(cmd)} failed: {r.stderr.strip() or r.stdout.strip()}\n")
        sys.exit(3)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    for name in ("still", "video"):
        p = sub.add_parser(name)
        p.add_argument("--id", type=int)
        p.add_argument("--owner")
        p.add_argument("--title", help="regex on the window title")
        p.add_argument("-o", "--output", required=True)
        if name == "video":
            p.add_argument("--seconds", type=int, default=10)
    a = ap.parse_args()

    if a.cmd == "list":
        for w in windows():
            flag = "" if w["owner"] in ALLOWLIST else "   (not capturable: owner not on allowlist)"
            print(f"{w['id']:>6}  {w['owner']:<16} {w['w']}x{w['h']:<5} {w['title'][:60]}{flag}")
        return 0

    w = pick(a)
    out = Path(a.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.cmd == "still":
        run(["screencapture", "-x", "-o", "-l", str(w["id"]), str(out)])
    else:
        run(["screencapture", "-x", "-v", "-V", str(a.seconds), "-l", str(w["id"]), str(out)])
    if not out.exists() or out.stat().st_size == 0:
        sys.stderr.write("capture: command exited 0 but produced no file; treating as failure\n")
        return 3
    print(f"{out} ({out.stat().st_size} bytes) window {w['id']} {w['owner']}: {w['title'][:60]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
