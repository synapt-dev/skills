---
name: brand-design
description: A neutral default theme (colors, type, spacing, radius, motion) as CSS custom properties, read by the sibling skills qa-form and md-to-html so the pages they generate share one look. Swap the file to change the look.
---

# brand-design

Provides one theme as CSS custom properties in `colors_and_type.css`. Sibling skills such as `qa-form` and `md-to-html` read this file when they generate a page and inline it, so every generated page is a single self-contained file that looks the same.

## What is in `colors_and_type.css`

- **Surfaces and text**: white page, light elevated surface, three text strengths, two border strengths. Every text pair has at least 4.5:1 contrast.
- **Accents**: blue as the primary accent, plus violet, amber and rose, each with a soft tint, under semantic names (`--accent-primary`, `--accent-secondary`, ...). Templates reference the semantic names, never the colour names.
- **Buttons**: `--button-bg`, `--button-fg` and their hover pair.
- **Typography**: the system font stack, so nothing needs installing; a type scale from caption to h2; weights, line-heights, tracking.
- **Space, radius, shadow, motion**: a 4px space scale, five radii, three shadows, three durations and one easing curve.

## The variable names are the contract

A sibling skill asks for `--accent-primary`, not for "blue". Any file that defines the same names is a valid theme, so changing the look means replacing `colors_and_type.css`, and nothing in the siblings changes.

`presets/synapt.css` is one such replacement (a dark palette with IBM Plex type). To use it:

```bash
cp presets/synapt.css colors_and_type.css
```

`qa-form` keeps its own copy of the theme in `qa-form/fallback.css`, which it uses when this skill is not installed beside it. Copy your theme there too if you want the form to look the same either way.

## Writing your own theme

Start from `colors_and_type.css`, keep every variable name, change the values. Check two things before you rely on it:

- every `var(--name)` the sibling templates use is defined (a missing one renders as an unstyled default, silently);
- text on its background meets 4.5:1 contrast (WCAG AA for body text).

## Composes with

`qa-form` (decision forms) and `md-to-html` (markdown to a page).
