---
name: qa-form
description: Generate a copy-paste-back Q/A HTML form for batched decision-making
---

# qa-form

Generate an HTML form that asks the operator multiple structured decisions in a single round-trip, with context, recommendations, options, and notes per question. Output is copy-paste-back text.

## When to use

- Audit findings batches: triage multiple flagged items in one form
- Architecture decisions with sub-questions: capture all sub-decisions at once
- Direction-setting questions (which way to take a project) where a single answer cannot capture nuance
- Anywhere ad-hoc back-and-forth would burn more context than batched Q/A

Don't use for: single-question asks (just ask directly), sequentially dependent decisions (a form is simultaneous), anything that needs server-side persistence.

## Invocation

```bash
python3 <skill-dir>/generate.py path/to/config.json
open <output-path>        # macOS; on Linux: xdg-open <output-path>
```

The script reads the JSON config, generates HTML, writes to the path specified in `config.filename`, and prints that path. Then `open` it to view.

## Input JSON schema

```json
{
  "title": "Topic",
  "subtitle": "1-2 line intro",
  "filename": "/path/to/questions-topic-YYYY-MM-DD.html",
  "questions": [
    {
      "id": "q1",
      "title": "1. Question title",
      "short_title": "1. Short label for notes",
      "context": "<HTML> Why this matters; what is at stake </HTML>",
      "recommends": "<HTML> Recommendation with reasoning </HTML>",
      "options": [
        { "value": "opt-a", "label": "Option A", "recommended": true },
        { "value": "opt-b", "label": "Option B", "recommended": false }
      ]
    }
  ],
  "freeform": {
    "title": "Anything else",
    "context": "Other considerations."
  }
}
```

`context` and `recommends` accept HTML so you can use `<strong>`, `<code>`, `<br>` to emphasize. Every other text field (the title and subtitle, question titles, option labels and values, the recommender name) is plain text: it is escaped, so `<` and `&` show up as typed.

`short_title` is optional; if absent, `title` is used for the notes label.

`freeform` is optional; omit to skip the freeform block.

## Authoring conventions

- 3-5 questions max per form
- One recommended option per question (sometimes none if genuinely undecided)
- Context describes WHY this matters, what files / surfaces it touches
- Recommendation includes the reasoning (say why, not only what)
- Notes textareas under every question for redirection
- Keep the prose plain; avoid em dashes

## Output format

```
1. Question title: selected-value
  notes: optional notes
2. Question title: selected-value
freeform: optional freeform text
```

## Styling

The form is rendered with brand tokens inlined from the sibling `brand-design` skill. At render time, `generate.py` reads `../brand-design/colors_and_type.css` and embeds it into the generated HTML so the output is single-file portable.

If the brand-design skill is not installed beside this one, `generate.py` falls back to `fallback.css` in this folder, a copy of the same neutral theme, so the form renders the same way.

To restyle: edit `template.html`. All form-specific layout CSS sits below the `{{BRAND_CSS}}` placeholder.

## What the form does NOT do

- Does NOT submit to a server (everything in-browser)
- Does NOT persist state (refresh loses input)
- Does NOT validate completeness (operator can answer subset)
- Does NOT load web fonts into the generated file; it relies on the font stack, so install any font your theme names system-wide for full type fidelity
