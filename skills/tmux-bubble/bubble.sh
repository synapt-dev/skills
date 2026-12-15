#!/bin/bash
# tmux-bubble: agent-to-agent direct messaging via tmux with proper Enter pattern
# + stacked-paste flush. See SKILL.md for context.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AGENTS_TOML="${SCRIPT_DIR}/agents.toml"

usage() {
  cat <<EOF
tmux-bubble: agent-to-agent direct messaging via tmux

Usage:
  bubble.sh send <agent> <message-file>     Send message file to agent's pane
  bubble.sh send-inline <agent> <message>   Send inline message string
  bubble.sh verify <agent>                  Capture pane tail for verification
  bubble.sh list                            List known agents + targets
  bubble.sh help                            Show this help

Examples:
  bubble.sh send worker /tmp/task.txt
  bubble.sh send reviewer /tmp/handoff.txt
  bubble.sh send-inline worker "quick status check please"
  bubble.sh verify worker

Agent registry: ${AGENTS_TOML}
EOF
}

# Read agent config from agents.toml (simple grep-based; minimal TOML parsing)
agent_target() {
  local name="$1"
  grep -A 3 "^\[agents\.${name}\]" "$AGENTS_TOML" \
    | grep "^target" \
    | sed -E 's/.*"(.*)".*/\1/' \
    | head -1
}

agent_runtime() {
  local name="$1"
  grep -A 3 "^\[agents\.${name}\]" "$AGENTS_TOML" \
    | grep "^runtime" \
    | sed -E 's/.*"(.*)".*/\1/' \
    | head -1
}

agent_role() {
  local name="$1"
  grep -A 4 "^\[agents\.${name}\]" "$AGENTS_TOML" \
    | grep "^role" \
    | sed -E 's/.*"(.*)".*/\1/' \
    | head -1
}

# Returns 0 (true) if the just-sent message still appears UNSUBMITTED in the
# target's composer, else 1. Two complementary detectors — a submit failure
# trips either one:
#   (1) folded-paste marker delta: long pastes fold into "[Pasted ...]"; a NEW
#       marker (vs the pre-paste count) means it is sitting in the composer unsent.
#   (2) inline signature in composer: SHORT pastes render literally with NO
#       "[Pasted ...]" marker, so a marker-only check reports "clean" for a message
#       that never submitted.
#       If a head-fragment of the message sits in the composer region (from the
#       last prompt marker to the bottom of the pane), the Enter never took.
#       Submitted messages scroll ABOVE the prompt marker, so they are excluded.
_check_unsubmitted() {
  local target="$1" pre="$2" sig="$3"
  local pane post marker_line composer
  pane=$(tmux capture-pane -t "$target" -p)
  post=$(printf '%s\n' "$pane" | tail -10 | grep -cE "\[Pasted [^]]+\]" || true)
  if [[ "$post" -gt "$pre" ]]; then return 0; fi
  if [[ -n "$sig" ]]; then
    marker_line=$(printf '%s\n' "$pane" | grep -nE '(›|❯|^> )' | tail -1 | cut -d: -f1 || true)
    if [[ -n "$marker_line" ]]; then
      composer=$(printf '%s\n' "$pane" | tail -n +"$marker_line" || true)
      if printf '%s\n' "$composer" | grep -qF "$sig"; then return 0; fi
    fi
  fi
  return 1
}

send() {
  local agent="${1:-}"
  local msgfile="${2:-}"

  if [[ -z "$agent" || -z "$msgfile" ]]; then
    echo "ERROR: send requires <agent> and <message-file>" >&2
    usage
    return 1
  fi

  local target runtime
  # `|| true`: an unknown name makes grep exit 1, and under `set -e` with pipefail the
  # script would stop here silently, before the helpful error below can print.
  target=$(agent_target "$agent" || true)
  runtime=$(agent_runtime "$agent" || true)

  if [[ -z "$target" ]]; then
    echo "ERROR: unknown agent '$agent'. Run 'bubble.sh list' for options." >&2
    return 1
  fi
  if [[ ! -f "$msgfile" ]]; then
    echo "ERROR: message file '$msgfile' not found" >&2
    return 1
  fi

  # Capture pre-paste pane state for delta-based stacked-paste detection.
  # Known Claude Code paste-marker formats this detector handles:
  #   "[Pasted Content NNN chars]"        (older format)
  #   "[Pasted text #N +M lines]"          (current format, 2026-05-29)
  # Permissive anchor "\[Pasted [^]]+\]" matches both + future variants
  # without locking the regex to a specific format. The delta-count means
  # only NEW markers (post-paste minus pre-paste) trigger the nudge, so
  # message bodies containing the same substring don't false-trigger.
  local pre_paste_count
  pre_paste_count=$(tmux capture-pane -t "$target" -p | tail -10 | grep -cE "\[Pasted [^]]+\]" || true)

  # Signature for inline (non-folded) submit verification: head-fragment of the
  # message's first line. grep -F (fixed string) below, so regex-special chars
  # in the message are safe. This is what catches the Codex inline blind spot.
  local sig
  sig=$(head -1 "$msgfile" | sed -E 's/^[[:space:]]+//; s/[[:space:]]+$//' | cut -c1-48 || true)

  # Load + paste message
  # Use a NAMED tmux buffer. The anonymous default buffer is shared, so two
  # senders running at the same moment can paste each other's text into the
  # wrong pane. The name is unique per call and the buffer is deleted after the
  # paste either way.
  local buf_name="bubble-$$-$(date +%s%N 2>/dev/null || date +%s)"
  # -p (bracketed paste) matters: without it, a paste over about 2.2 KB can
  # reach Claude Code as an unmarked tail fragment of the message, with no
  # error from load-buffer.
  tmux load-buffer -b "$buf_name" "$msgfile" \
    || { echo "ERROR: tmux load-buffer failed" >&2; return 1; }
  if ! tmux paste-buffer -p -b "$buf_name" -t "$target"; then
    tmux delete-buffer -b "$buf_name" 2>/dev/null || true
    echo "ERROR: tmux paste-buffer failed for target $target" >&2
    return 1
  fi
  tmux delete-buffer -b "$buf_name" 2>/dev/null || true

  # Initial Enter pattern based on runtime
  case "$runtime" in
    claude)
      tmux send-keys -t "$target" Enter Enter
      enter_label="2-Enter (Claude Code)"
      ;;
    codex)
      tmux send-keys -t "$target" Enter Enter Enter
      enter_label="3-Enter (Codex)"
      ;;
    *)
      echo "WARN: unknown runtime '$runtime' for $agent; defaulting to 2-Enter" >&2
      tmux send-keys -t "$target" Enter Enter
      enter_label="2-Enter (default)"
      ;;
  esac

  echo "Sent to $agent ($target, $enter_label) @ $(date '+%H:%M:%S')"

  # Verify submission by fruit, nudging up to 3x. Counting only FOLDED "[Pasted ...]"
  # markers misses SHORT inline pastes on Codex: it would report "Submitted cleanly"
  # while the Enter silently failed to take. _check_unsubmitted
  # adds composer-signature detection. Extra Enters on an empty composer are
  # harmless no-ops, so we bias toward nudging when uncertain.
  local nudges=0 max_nudges=3
  sleep 0.6
  while _check_unsubmitted "$target" "$pre_paste_count" "$sig"; do
    if [[ "$nudges" -ge "$max_nudges" ]]; then
      echo "  WARN: message still unsubmitted after ${max_nudges} nudges. Manual check needed." >&2
      echo "  Run: bubble.sh verify $agent" >&2
      return 0
    fi
    nudges=$((nudges + 1))
    echo "  Unsubmitted paste detected; nudge ${nudges}/${max_nudges} (Enter)..."
    tmux send-keys -t "$target" Enter
    sleep 0.6
  done
  if [[ "$nudges" -gt 0 ]]; then
    echo "  Submitted after ${nudges} nudge(s) (verified composer clear)."
  else
    echo "  Submitted cleanly (verified composer clear)."
  fi
}

send_inline() {
  local agent="${1:-}"
  shift || true
  local msg="$*"

  if [[ -z "$agent" || -z "$msg" ]]; then
    echo "ERROR: send-inline requires <agent> and <message>" >&2
    return 1
  fi

  local tmpfile
  tmpfile=$(mktemp -t bubble-XXXXX.txt)
  printf '%s\n' "$msg" > "$tmpfile"
  send "$agent" "$tmpfile"
  rm -f "$tmpfile"
}

verify() {
  local agent="${1:-}"
  if [[ -z "$agent" ]]; then
    echo "ERROR: verify requires <agent>" >&2
    return 1
  fi
  local target
  target=$(agent_target "$agent" || true)
  if [[ -z "$target" ]]; then
    echo "ERROR: unknown agent '$agent'" >&2
    return 1
  fi
  echo "=== $agent ($target) ==="
  tmux capture-pane -t "$target" -p | tail -15
}

list() {
  echo "Known agents (from $AGENTS_TOML):"
  echo
  printf "  %-10s %-25s %-10s %s\n" "AGENT" "TARGET" "RUNTIME" "ROLE"
  printf "  %-10s %-25s %-10s %s\n" "-----" "------" "-------" "----"

  grep "^\[agents\." "$AGENTS_TOML" \
    | sed -E 's/^\[agents\.(.*)\]/\1/' \
    | while read -r name; do
        target=$(agent_target "$name")
        runtime=$(agent_runtime "$name")
        role=$(agent_role "$name")
        printf "  %-10s %-25s %-10s %s\n" "$name" "$target" "$runtime" "$role"
      done
}

cmd="${1:-help}"
case "$cmd" in
  send)         send "${2:-}" "${3:-}" ;;
  send-inline)  send_inline "${@:2}" ;;
  verify)       verify "${2:-}" ;;
  list)         list ;;
  help|--help|-h) usage ;;
  *)            usage; exit 1 ;;
esac
