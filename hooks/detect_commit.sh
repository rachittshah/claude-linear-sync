#!/usr/bin/env bash
# Claude Code hook: PostToolUse (Bash)
# Detects successful git commits and outputs context for Linear ticket updates.
#
# Part of claude-linear-sync: https://github.com/anthropics/claude-linear-sync
#
# Always exits 0 — never blocks the user.
set -uo pipefail

# Read hook input from stdin
INPUT=$(cat)

# Extract the command that was executed
COMMAND=$(echo "$INPUT" | python3 -c "
import sys, json
d = json.loads(sys.stdin.read())
print(d.get('tool_input', {}).get('command', ''))
" 2>/dev/null) || exit 0

# Only proceed for git commit commands
if [[ ! "$COMMAND" =~ ^git\ commit ]] && [[ ! "$COMMAND" =~ git\ commit ]]; then
    exit 0
fi

# Read state file for active ticket
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STATE_FILE="$SCRIPT_DIR/linear_state.json"

if [[ ! -f "$STATE_FILE" ]]; then
    exit 0
fi

# Parse ticket info from state file
read -r TICKET_ID TICKET_KEY < <(python3 -c "
import json, sys
try:
    d = json.load(open('$STATE_FILE'))
    print(d.get('ticket_id', ''), d.get('ticket_key', ''))
except Exception:
    print(' ')
" 2>/dev/null) || exit 0

if [[ -z "$TICKET_ID" || "$TICKET_ID" == " " ]]; then
    exit 0
fi

# Get commit info
COMMIT_MSG=$(git log -1 --pretty=format:"%s" 2>/dev/null || echo "")
COMMIT_HASH=$(git log -1 --pretty=format:"%h" 2>/dev/null || echo "")
DIFF_STAT=$(git diff --stat HEAD~1..HEAD 2>/dev/null || echo "no diff available")

# Build context message
CONTEXT="[LINEAR-COMMIT-DETECTED]
A git commit was just made with an active Linear ticket.
Ticket: $TICKET_KEY (ID: $TICKET_ID)
Commit: $COMMIT_HASH - $COMMIT_MSG

Files changed:
$DIFF_STAT

Next steps:
1. Add a comment to the Linear ticket with the commit details using mcp__linear-server__create_comment
2. If this commit completes the task, update the ticket status to Done using mcp__linear-server__update_issue
3. Read .claude/hooks/linear_config.json for the 'done' state ID
4. Clear .claude/hooks/linear_state.json after closing the ticket"

# Output structured JSON (pass CONTEXT via env to avoid quote-escaping issues)
CONTEXT="$CONTEXT" python3 -c "
import json, os, sys
output = {
    'hookSpecificOutput': {
        'hookEventName': 'PostToolUse',
        'additionalContext': os.environ['CONTEXT']
    }
}
json.dump(output, sys.stdout)
" 2>/dev/null

exit 0
