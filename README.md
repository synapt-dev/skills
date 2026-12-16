# synapt skills

Five small skills for AI coding agents, in the open [Agent Skills](https://agentskills.io/specification.md) format: a folder with a `SKILL.md` and whatever scripts it needs. MIT licensed.

They work beside your `CLAUDE.md` or `AGENTS.md`, not instead of them. Keep your rules in those files; these skills add things a rules file cannot do, such as render a form or send a message to another agent's terminal.

| skill | what it does | needs |
|---|---|---|
| [qa-form](skills/qa-form) | Turns a list of questions into one self-contained HTML form with a recommended answer for each; you click, then paste the answers back to the agent. | Python 3 |
| [md-to-html](skills/md-to-html) | Renders a Markdown file as one styled, self-contained HTML page (tables, code highlighting, footnotes). | Python 3, `pip install markdown pygments` |
| [brand-design](skills/brand-design) | A neutral theme as CSS variables that `qa-form` and `md-to-html` read, so their pages share one look. Swap the file to change the look. | nothing |
| [tmux-bubble](skills/tmux-bubble) | Sends a message to another agent running in a tmux pane, and checks that it was submitted, nudging with Enter when a long paste is left sitting in the input box. | bash, tmux |
| [screen-record](skills/screen-record) | Captures one window (never the whole screen) as a still or a video on macOS, with an allowlist of apps; plus `pace.py`, which re-emits script output at reading speed for demo recordings. | macOS, Python 3, `pip install pyobjc-framework-Quartz` |

## What they look like

`qa-form` and `md-to-html` each render a page. These are screenshots of pages the skills generated from small example files (`qa-form/demo.png`, `md-to-html/demo.png`), and `brand-design/demo.png` is a swatch page built from the theme file as shipped.

![qa-form](skills/qa-form/demo.png)
![md-to-html](skills/md-to-html/demo.png)
![brand-design](skills/brand-design/demo.png)

`tmux-bubble` and `screen-record` have no picture: one is a terminal mechanism, the other needs a window it is allowed to capture.

## Install

Each skill is a folder with a `SKILL.md`. The folder name must match the skill's `name` field.

**Claude Code, from a local copy of this repo.** We ran the `git clone` line against the public repo, and the other two lines, word for word, against a copy of this folder in a clean home directory:

```bash
git clone https://github.com/synapt-dev/skills.git
claude plugin marketplace add ./skills
claude plugin install synapt-skills@synapt-skills
```

Installing from GitHub directly, `claude plugin marketplace add synapt-dev/skills`, is the same command with a repo name instead of a folder; we ran that form too, and it installed the five skills.

**Any agent that the `skills` tool supports.** We ran `npx skills@1.11.0 add synapt-dev/skills --skill qa-form` in a clean project; it wrote the skill's five files, byte-equal to this repo, and a lock file naming the commit.

**Other tools.** We have not run these; the folders come from each tool's own documentation, and one of them (Cursor) disagrees with Codex's docs about a folder name, so check your tool's page:

- **Codex:** copy or symlink `skills/*` into `.agents/skills/` in your repo, or `~/.agents/skills/` for every repo.
- **GitHub Copilot:** copy `skills/*` into `.github/skills/` (or `.claude/skills/`, `.agents/skills/`), or `~/.copilot/skills/` for every project.
- **Cursor:** copy `skills/*` into `.cursor/skills/` (or `.claude/skills/`), or `~/.cursor/skills/` globally.

## What we ran, and what we did not

Each skill was run from a clean home directory on one Mac (macOS, Python 3.13, bash 5.3, tmux 3.7b).

- **Run:** `qa-form`, `md-to-html` and `brand-design` generate their pages with and without each other beside them; `tmux-bubble` against a private tmux server with a stand-in for an agent's input box (it nudged when it should, stayed quiet when it should, and warned after three failed nudges); `screen-record`'s window listing, its allowlist refusal and `pace.py`; the Claude Code installs above (from a local clone and from GitHub) and the `npx skills` install.
- **Not run:** a real Claude Code or Codex pane for `tmux-bubble`; any screen capture with `screen-record` (the capture path itself is untested here); Linux or Windows; the Codex, Copilot and Cursor installs.
- **Known limits:** `md-to-html` shows raw HTML in your markdown as text unless you pass `--allow-html`, and replaces `javascript:`, `vbscript:` and `data:` targets of markdown links and images with `#` either way (`data:image/` stays on images). With `--allow-html`, raw HTML and the links inside it pass as written. It does not render task lists (`- [x]` shows as plain text). After three failed nudges `tmux-bubble` prints a warning and still exits 0, so read its output, not just the exit code.

## License

MIT. See [LICENSE](LICENSE).
