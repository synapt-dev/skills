#!/usr/bin/env python3
"""pace: re-emit stdin at human reading speed, for demo recordings.

A script dumps a hundred lines in one frame; a viewer needs them one at a time,
with a breath at each heading.

Usage:
    python3 demo.py | python3 pace.py               # default speed
    python3 demo.py | python3 pace.py --speed 1.5   # 1.5x faster
    python3 demo.py | python3 pace.py --speed 0.7   # slower

Rules (per line, divided by --speed):
    blank line                          0.15 s
    rule line (====, ----)              0.25 s
    heading (ALL CAPS, or ends ':')     1.20 s  (pause AFTER, so the eye lands on it)
    ordinary line                       0.25 s + 6 ms per character, capped at 1.0 s
Carriage-return tickers (\\r) pass through immediately and unpaced, so a live
counter still ticks; the reader is byte-wise, never line-buffered, because a
line-buffered reader sits on a "\\r" fragment until the next newline and the
ticker never shows.
"""
from __future__ import annotations

import argparse
import re
import sys
import time

RULE = re.compile(r"^\s*[=\-─]{6,}\s*$")
HEAD = re.compile(r"^([A-Z][A-Z0-9 \-/#:()]{6,})\b")


def delay_for(line: str) -> float:
    s = line.rstrip("\n")
    if not s.strip():
        return 0.15
    if RULE.match(s):
        return 0.25
    if HEAD.match(s) or s.rstrip().endswith(":"):
        return 1.2
    return min(1.0, 0.25 + 0.006 * len(s))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--speed", type=float, default=1.0, help="multiplier; 2.0 is twice as fast")
    a = ap.parse_args()
    speed = max(a.speed, 0.05)
    src = sys.stdin.buffer
    out = sys.stdout.buffer
    buf = bytearray()
    while True:
        chunk = src.read1(4096) if hasattr(src, "read1") else src.read(1)
        if not chunk:
            break
        for b in chunk:
            buf.append(b)
            if b == 0x0A:  # newline: emit, then pace
                out.write(bytes(buf))
                out.flush()
                time.sleep(delay_for(buf.decode("utf-8", "replace")) / speed)
                buf.clear()
            elif b == 0x0D:  # carriage return: ticker, emit now, no pause
                out.write(bytes(buf))
                out.flush()
                buf.clear()
    if buf:
        out.write(bytes(buf))
        out.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
