#!/usr/bin/env python3
"""Generate a Q/A HTML form from a JSON config.

Usage:
    python3 generate.py <input.json>

Reads the JSON config, fills the template at template.html (with the theme
tokens inlined from the sibling brand-design skill), writes the
resulting HTML to the path specified in config.filename, prints that path.
"""

import html
import json
import os
import sys

SKILL_DIR = os.path.dirname(os.path.abspath(__file__))
BRAND_CSS_PATH = os.path.join(SKILL_DIR, '..', 'brand-design', 'colors_and_type.css')
FALLBACK_CSS_PATH = os.path.join(SKILL_DIR, 'fallback.css')


def load_brand_css():
    """Read brand design tokens from sibling skill.

    Falls back to the neutral theme bundled in this folder (fallback.css) if
    the brand-design skill isn't installed beside it.
    """
    for path in (BRAND_CSS_PATH, FALLBACK_CSS_PATH):
        try:
            with open(path) as f:
                return f.read()
        except FileNotFoundError:
            continue
    raise SystemExit('no theme found: expected brand-design/colors_and_type.css beside this skill, or fallback.css inside it')


def esc(value):
    """Escape plain-text fields (titles, labels, ids). `context` and `recommends` are documented as HTML and pass through."""
    return html.escape(str(value), quote=True)


def render_option(q_id, idx, opt):
    q_id = esc(q_id)
    letter = chr(ord('a') + idx)
    tag = '<span class="recommended-tag">recommended</span>' if opt.get('recommended') else ''
    return (f'  <div class="option"><input type="radio" name="{q_id}" '
            f'id="{q_id}{letter}" value="{esc(opt["value"])}">'
            f'<label for="{q_id}{letter}">{esc(opt["label"])}{tag}</label></div>\n')


def render_question(q, recommender=None):
    options_html = ''.join(render_option(q['id'], i, opt) for i, opt in enumerate(q['options']))
    short_title = q.get('short_title', q['title'])
    return (f'<div class="question">\n'
            f'  <h2>{esc(q["title"])}</h2>\n'
            f'  <div class="context">{q["context"]}</div>\n'
            f'  <div class="recommends">\n'
            f'    <span class="recommends-label">{esc(recommender) + " recommends" if recommender else "Recommendation"}</span>\n'
            f'    {q["recommends"]}\n'
            f'  </div>\n'
            f'{options_html}'
            f'  <div class="notes"><label>Notes for {esc(short_title)}</label>'
            f'<textarea name="{esc(q["id"])}_notes" rows="2"></textarea></div>\n'
            f'</div>\n')


def render_freeform(ff):
    return (f'<div class="question">\n'
            f'  <h2>{esc(ff.get("title", "Anything else"))}</h2>\n'
            f'  <div class="context">{ff.get("context", "")}</div>\n'
            f'  <textarea name="freeform" rows="4"></textarea>\n'
            f'</div>\n')


def main():
    if len(sys.argv) < 2:
        print("Usage: generate.py <input.json>", file=sys.stderr)
        sys.exit(1)

    with open(sys.argv[1]) as f:
        config = json.load(f)

    with open(os.path.join(SKILL_DIR, 'template.html')) as f:
        template = f.read()

    recommender = config.get('recommender')
    questions_html = ''.join(render_question(q, recommender) for q in config['questions'])
    freeform_html = render_freeform(config['freeform']) if 'freeform' in config else ''

    # Inside a <script> block, "</" could end the block early; "<\\/" is the same string in JSON.
    questions_meta = json.dumps([
        {"id": q['id'], "title": q.get('short_title', q['title'])}
        for q in config['questions']
    ]).replace('</', '<\\/')

    brand_css = load_brand_css()

    html = (template
            .replace('{{BRAND_CSS}}', brand_css)
            .replace('{{TITLE}}', esc(config['title']))
            .replace('{{SUBTITLE}}', esc(config.get('subtitle', '')))
            .replace('{{QUESTIONS}}', questions_html)
            .replace('{{FREEFORM}}', freeform_html)
            .replace('{{QUESTIONS_META}}', questions_meta))

    output_path = os.path.expanduser(config.get('filename', '~/Downloads/qa-form.html'))
    with open(output_path, 'w') as f:
        f.write(html)
    print(output_path)


if __name__ == '__main__':
    main()
