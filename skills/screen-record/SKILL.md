---
name: screen-record
description: Capture individual windows on macOS (a terminal, a browser) as stills or video for demos, never the whole screen; plus routes that need no permission (tmux pane capture, vhs, asciinema, a browser recorder) and a script that paces output to reading speed
---

# screen-record

Demos work better as pictures than as pasted text. This skill captures a single window as a still or a short video, and lists the routes that need no screen permission at all.

## The privacy rule, built in

`capture.py` never captures the whole screen. It refuses any window whose owner is not on its allowlist (terminals, browsers, editors, Finder). A window list on an ordinary desktop shows mail and chat apps next to the terminal, and a demo clip must not be able to include them by accident. If a demo needs another app, add its name to `ALLOWLIST` in `capture.py` on purpose, in a commit you can read back later.

## Requirements

- macOS (it uses the built-in `screencapture`).
- Python 3 with `pyobjc-framework-Quartz`, which lists the windows: `python3 -m pip install pyobjc-framework-Quartz`.
- Screen Recording permission. macOS grants it to the app that launches the script, usually your terminal, not to a user or a folder. A tmux server started from that terminal inherits it. The first capture may prompt you; if capture fails with a permission error, that is the cause.

## Invocation

```bash
python3 <skill-dir>/capture.py list                                    # on-screen windows: id, owner, title, size
python3 <skill-dir>/capture.py still --owner Terminal --title demo -o shot.png
python3 <skill-dir>/capture.py video --owner "Google Chrome" --title "demo" -o clip.mov --seconds 20
```

Exit codes: 0 on success; 2 if no window matches or the owner is not allowed; 3 if the capture tool failed (permission, or the window closed). Open the result with `open <file>`.

## Routes that need no permission

| route | tool | use it for |
|---|---|---|
| a scripted terminal clip, identical every take | `vhs` (a `.tape` file) | CLI demos as GIF, MP4 or WebM |
| a live terminal session | `asciinema rec`, then `agg` to make a GIF | a real session, replayable |
| any tmux pane at any moment | `tmux capture-pane -e -p -t <session>:<window>` | a frame of what an agent or process shows now; render it to HTML or stitch frames with ffmpeg |
| a browser page | a browser automation tool's screenshots or video (for example Playwright) | dashboards and rendered pages |
| a script that dumps its output at once | pipe it through `pace.py` (below) | a viewer can read the demo as it runs |
| assembly | `ffmpeg` | side-by-side, titles, cuts, GIF from frames; strip audio |

## pace.py

`pace.py` re-emits its input at reading speed: a short pause per line, longer after a heading (an ALL CAPS line, or one ending in `:`), none for carriage-return tickers so a live counter still ticks.

```bash
python3 demo.py | python3 <skill-dir>/pace.py               # default speed
python3 demo.py | python3 <skill-dir>/pace.py --speed 1.5   # 1.5x faster
```

## Rules of thumb

- A recording is a claim. Name the source window and the time in the caption, and say on screen if anything was sped up or staged.
- Delete full-resolution test captures when you are done; keep only the clip the demo uses.
- Window ids change when a window is recreated. In scripts select by `--owner` and `--title`; use `--id` only by hand.
- Do not resize a window while recording. In our use `screencapture -v -l` fixed the capture rectangle when it started, and a window resized afterwards recorded at its original size and cut off the rest. Size first, record second.
- A 24-row terminal cannot show a 100-line demo. Read one frame before trusting a clip: `ffmpeg -ss 40 -i clip.mp4 -frames:v 1 frame.png`, then look at it.
