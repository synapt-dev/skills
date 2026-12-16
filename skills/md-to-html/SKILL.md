---
name: md-to-html
description: Render substantive text as a self-contained HTML page (markdown in, one HTML file out) and open it in the browser, instead of pasting a wall of markdown into the terminal
---

# md-to-html

The terminal is the wrong surface for a reader. Headings, tables, and code blocks only carry their meaning when rendered. This skill makes rendering the default, not an afterthought: write the markdown, run the script, show the page.

## When to use

Any time the thing you are showing the person you work with is more than a few sentences: a status report, a demo walk-through, a design summary, a table of results, a decision with its evidence. If it has a heading or a table in it, it renders.

Do not use for: one-line answers, a question that needs a one-word reply, or messages to another agent (those stay terse text).

## Install

The script needs two Python packages:

```bash
python3 -m pip install markdown pygments
```

## Invocation

```bash
python3 <skill-dir>/md2html.py notes.md                       # -> notes.html beside it
python3 <skill-dir>/md2html.py notes.md -o out.html --title "Morning report"
python3 <skill-dir>/md2html.py notes.md --allow-html          # only for markdown you wrote or trust
cat notes.md | python3 <skill-dir>/md2html.py - -o out.html
```

Then open the page for the person: `open out.html` on macOS, `xdg-open out.html` on Linux. Write the markdown somewhere scratch, not into a repository, unless the document belongs there.

## What the script guarantees

- One self-contained file: no CDN, no external font or script; it opens offline in any browser.
- The theme is inlined from the sibling `brand-design/colors_and_type.css` at render time (a neutral light theme by default; swap that file to change the look). With no `brand-design` beside it, the same neutral values are built in. `--light` gives a plain white page without the theme, for print or email.
- Raw HTML in the markdown is shown as text, not run, unless you pass `--allow-html`. Markdown links and images with a `javascript:`, `vbscript:` or `data:` target become `#` in both modes (`data:image/` stays on images). With `--allow-html`, raw HTML, its links included, is passed as written. Attribute lists such as `{: onclick=...}` are off unless `--allow-html`.
- Tables, fenced code with highlighting, footnotes, smart punctuation, heading anchors. (Task-list items such as `- [x]` print as plain text; they do not become checkboxes.)
- Exit 0 on success. Exit 2 on empty input, on purpose: an empty page reads as "nothing to report", which is a claim, and a claim gets stated in words rather than rendered as a blank. Exit 3 if the `markdown` package is missing.
- Prints the output path and byte count, so the caller can assert the file exists before showing it.

## The rule this encodes

Write once in markdown, render, show. Never paste the markdown into the terminal and offer to render "after"; the render is the deliverable. The same markdown can go into a journal, a chat post, or a design doc afterward, because the source of truth stays the `.md`.

## Composes with

`brand-design` (the theme) and `qa-form` (the sibling that renders decision forms).
