#!/usr/bin/env python3
"""md2html: turn a markdown file into ONE self-contained HTML page.

A wall of markdown in a terminal is the wrong surface for a reader; a rendered
page with real headings, tables, and code blocks is the right one. This script
is the mechanism, so the choice is not left to remembering.

Usage:
    md2html.py INPUT.md [-o OUTPUT.html] [--title "..."] [--light]
    cat notes.md | md2html.py - -o out.html

- Output defaults to INPUT with the extension swapped to .html.
- Theme tokens are inlined from the sibling skill brand-design/colors_and_type.css
  when present, so the page renders in that theme without a network.
- Tables, fenced code, footnotes, and a table of contents anchor set
  are enabled. No external assets; the page is viewable offline in any browser.
- Exit 0 on success; exit 2 if the input is empty (an empty page is a claim
  that there was nothing to show, and that should be stated, never rendered).
"""
from __future__ import annotations

import argparse
import html
import os
import sys
from datetime import datetime
from pathlib import Path

try:
    import markdown  # python-markdown
except ImportError:  # pragma: no cover
    sys.stderr.write("md2html: the 'markdown' package is missing: pip install markdown\n")
    sys.exit(3)

HERE = Path(__file__).resolve().parent
TOKENS = HERE.parent / "brand-design" / "colors_and_type.css"

BASE_CSS = """
body { margin: 0; background: var(--bg, #ffffff); color: var(--fg, #1a1d23);
  font: 16px/1.6 var(--font-body, -apple-system, BlinkMacSystemFont, "Segoe UI", system-ui, sans-serif); }
main { max-width: 900px; margin: 0 auto; padding: 40px 28px 80px; }
h1, h2, h3, h4 { line-height: 1.25; margin: 1.6em 0 0.6em; color: var(--fg, #1a1d23); }
h1 { font-size: 1.9rem; margin-top: 0.2em; }
h2 { font-size: 1.4rem; border-bottom: 1px solid var(--border, #d8dce3); padding-bottom: 0.3em; }
h3 { font-size: 1.15rem; color: var(--accent-primary, #1d4ed8); }
p { margin: 0.8em 0; }
a { color: var(--accent-primary, #1d4ed8); }
strong { color: var(--fg, #1a1d23); }
code { font: 0.9em/1.5 var(--font-mono, ui-monospace, SFMono-Regular, Menlo, Consolas, monospace);
  background: var(--bg-elev, #f6f7f9); padding: 0.1em 0.35em; border-radius: 4px; }
pre { background: var(--bg-elev, #f6f7f9); border: 1px solid var(--border, #d8dce3);
  border-radius: 8px; padding: 14px 16px; overflow-x: auto; }
pre code { background: none; padding: 0; }
blockquote { margin: 1em 0; padding: 0.4em 1em; border-left: 3px solid var(--accent-secondary, #6d28d9);
  color: var(--fg-muted, #4b5260); background: var(--accent-secondary-tint, rgba(109,40,217,.08)); }
table { border-collapse: collapse; width: 100%; margin: 1em 0; display: block; overflow-x: auto; }
th, td { border: 1px solid var(--border, #d8dce3); padding: 8px 10px; text-align: left; vertical-align: top; }
th { background: var(--bg-elev, #f6f7f9); color: var(--fg, #1a1d23); }
tr:nth-child(even) td { background: var(--surface-subtle, #f6f7f9); }
hr { border: 0; border-top: 1px solid var(--border, #d8dce3); margin: 2em 0; }
ul, ol { padding-left: 1.4em; }
li { margin: 0.25em 0; }
.meta { color: var(--fg-subtle, #6b7280); font-size: 0.85rem; margin-bottom: 1.5em; }
img { max-width: 100%; }
@media (prefers-color-scheme: light) { html.light-ok { color-scheme: light; } }
"""

LIGHT_CSS = """
html { color-scheme: light; }
body { background: #ffffff; color: #1f2937; }
h1, h2, h3, h4, strong { color: #111827; }
h3 { color: #0f766e; }
code, pre { background: #f3f4f6; }
pre, th, td { border-color: #e5e7eb; }
th { background: #f9fafb; }
tr:nth-child(even) td { background: #fafafa; }
blockquote { background: #f5f3ff; border-left-color: #7c3aed; color: #4b5563; }
a { color: #0f766e; }
.meta { color: #6b7280; }
"""


def convert(text: str, title: str | None, light: bool) -> str:
    tokens = TOKENS.read_text(encoding="utf-8") if TOKENS.exists() else ""
    dark_theme = "color-scheme: dark" in tokens and not light
    md = markdown.Markdown(
        extensions=["extra", "toc", "sane_lists", "smarty", "codehilite"],
        extension_configs={"codehilite": {"guess_lang": False, "noclasses": True, "pygments_style": "monokai" if dark_theme else "default"}},
        output_format="html5",
    )
    body = md.convert(text)
    if not title:
        # first H1, else first line of text
        for line in text.splitlines():
            s = line.strip()
            if s.startswith("# "):
                title = s[2:].strip()
                break
        title = title or (text.strip().splitlines()[0][:80] if text.strip() else "untitled")
    css = (tokens if not light else "") + BASE_CSS + (LIGHT_CSS if light else "")
    stamp = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    return (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{html.escape(title)}</title>\n<style>{css}</style>\n</head>\n<body>\n<main>\n"
        f"<div class=\"meta\">rendered {stamp} by md2html</div>\n{body}\n</main>\n</body>\n</html>\n"
    )


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("input", help="markdown file, or - for stdin")
    ap.add_argument("-o", "--output", help="output .html path (default: input with .html)")
    ap.add_argument("--title", help="page title (default: first H1)")
    ap.add_argument("--light", action="store_true", help="plain white page without the theme, for print or email")
    a = ap.parse_args()

    if a.input == "-":
        text = sys.stdin.read()
        out = Path(a.output) if a.output else None
        if out is None:
            sys.stderr.write("md2html: -o is required when reading stdin\n")
            return 2
    else:
        src = Path(a.input)
        text = src.read_text(encoding="utf-8")
        out = Path(a.output) if a.output else src.with_suffix(".html")
    if not text.strip():
        sys.stderr.write("md2html: input is empty; nothing rendered\n")
        return 2
    page = convert(text, a.title, a.light)
    out.parent.mkdir(parents=True, exist_ok=True)
    # Atomic: render beside the output, then replace. An in-place write can be read half
    # finished by a viewer that auto-reloads the file; os.replace is one rename.
    tmp = out.with_name(out.name + ".tmp-md2html")
    try:
        tmp.write_text(page, encoding="utf-8")
        os.replace(tmp, out)
    finally:
        if tmp.exists():
            tmp.unlink()
    print(f"{out} ({len(page)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
