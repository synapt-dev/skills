---
name: tmux-bubble
description: Deliver a message to another agent's tmux pane and check that it was actually submitted. Handles the Claude Code and Codex Enter patterns and the stacked-paste flush, so the message does not sit unsent in the other agent's input box.
---

# tmux-bubble

Direct pane-to-pane messaging for agents that run in tmux panes. You write a message to a file, `bubble.sh` pastes it into the target pane, sends the right number of Enters for that agent's tool, and checks that the input box emptied.

## Why this exists

Plain `tmux send-keys` is error-prone for this job:

- Claude Code and Codex fold a long paste into a marker (`[Pasted text #N +M lines]` in Claude Code) and need extra Enters to expand and submit it. In the versions we use, Claude Code needs two Enters and Codex needs three.
- A long paste often fails its first submit and needs one more Enter to flush.
- A short paste shows up as plain text with no marker, so a check that only looks for markers reports "sent" for a message that is still sitting in the input box.

This skill packages those details in one script so the sender does not have to remember them.

## When to use

- You need to put a substantive message in front of another agent that is idle and will not poll a shared channel.
- The message should arrive as typed input in that agent's session.

Do not use it when:

- You want a durable, shared record. Post to whatever channel or log your team keeps; a pane paste leaves no record beyond the target's scrollback.
- The recipient is yourself.
- The message is a trivial nudge that does not justify interrupting someone.

## Requirements

`bash` and `tmux`, with both agents running in panes of tmux sessions you can reach. Nothing else to install.

## Setup

Edit `agents.toml` next to `bubble.sh`. Each agent has a name, a tmux target, and a runtime:

```toml
[agents.worker]
target = "demo:worker"     # "<tmux session>:<window>", as `tmux list-windows -a` prints it
runtime = "claude"         # "claude" (2 Enters) or "codex" (3 Enters)
role = "does the task"
```

The two entries shipped there are examples; replace them with your own.

## Commands

```bash
# Send a message file to an agent
./bubble.sh send worker /tmp/task.txt

# Quick inline send (creates a temp file internally)
./bubble.sh send-inline worker "quick status check please"

# Show the last lines of an agent's pane, to check what happened
./bubble.sh verify worker

# List the agents in agents.toml and their targets
./bubble.sh list
```

## How it works

1. Loads the message file into a named tmux buffer and pastes it into the target pane with bracketed paste.
2. Sends the Enter sequence for that agent's runtime.
3. Counts `[Pasted ...]` markers in the pane before and after, and also looks for the first line of your message in the input area. A new marker, or your text still in the input area, means the message was not submitted.
4. If it was not submitted, sends a single Enter and checks again, up to three times, then says so and stops.
5. Prints what it did, so the caller can see whether the message went through.

## Gotchas

- **Stacked paste.** A long message may not submit on the first Enter sequence; the script nudges with one more Enter after a short wait.
- **Missing window.** If the target window does not exist, `bubble.sh` prints tmux's error and exits 1. If the window exists but the agent is not running in it, the text goes to whatever is running there, so run `bubble.sh verify` to look.
- **Read the output, not just the exit code.** After three failed nudges `bubble.sh` prints a warning and still exits 0.
- **Timing.** The pause after the paste is 0.6 seconds, which was enough in our use. If you see false "not submitted" results on a slow machine, raise the `sleep` in `bubble.sh`.
- **Marker formats change.** The check matches any `[Pasted ...]` marker rather than one exact wording, so a changed wording in a new release of the agent tool should still be caught.
- **Detector history.** An earlier version looked for the literal strings `paste again to expand` and `[Pasted Content`. The first matched interface chrome that stays on screen after a successful submit; the second matched messages whose own text quoted it (for example, a message about the detector). Counting new markers against a baseline taken before the paste fixed both.
