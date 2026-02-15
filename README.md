# claude-linear-sync

Automated Linear ticket tracking for Claude Code. Tickets get created when you start tasks and closed with changelogs when you commit — no manual updating required.

## Before & After

**Before**: Work happens in Claude Code, Linear gets updated retroactively in bulk.

**After**: Claude creates tickets when tasks start, updates them with commit details, and closes them when done. PR bodies automatically get Linear links.

## How It Works

```
User prompt  →  [classify_prompt.py]  →  detects task  →  injects context
                                                               ↓
                                         Claude creates Linear ticket via MCP
                                         Claude writes state file
                                                               ↓
                                         Work happens (edits, tests, etc.)
                                                               ↓
git commit   →  [detect_commit.sh]    →  reads state   →  injects context
                                                               ↓
                                         Claude updates ticket + marks Done via MCP
                                                               ↓
PR created   →  [GitHub Action]       →  scans commits  →  adds Linear links to PR body
```

**Two Claude Code hooks** + **behavioral instructions in CLAUDE.md** + an optional **GitHub Action**.

## Prerequisites

- [Claude Code](https://docs.anthropic.com/en/docs/claude-code) (CLI)
- [Linear MCP server](https://github.com/ibraheem4/linear-mcp) connected to Claude Code
- A Linear workspace with a team and project

### Connecting the Linear MCP Server

```bash
claude mcp add linear-server npx @ibraheem4/linear-mcp
# Then set LINER_API_KEY in your environment
```

## Quick Start

```bash
git clone https://github.com/YOUR_ORG/claude-linear-sync.git
cd claude-linear-sync
python3 setup.py
```

The setup wizard will:
1. Ask for your Linear workspace slug, team ID, project ID, and state IDs
2. Copy hooks to your project's `.claude/hooks/`
3. Create or merge `.claude/settings.json` with hook configuration
4. Output a CLAUDE.md snippet to paste into your project
5. Optionally install the GitHub Action for PR body enrichment

### Finding Linear IDs

You can find these IDs through the Linear MCP server:

```
# In Claude Code, after connecting the MCP server:
mcp__linear-server__list_teams          → get team_id
mcp__linear-server__list_projects       → get project_id
mcp__linear-server__list_issue_statuses → get state IDs
mcp__linear-server__list_issue_labels   → get label IDs
mcp__linear-server__list_users          → get assignee_id
```

Or from Linear's UI: Settings > API > Team/Project details.

## Configuration

All project-specific IDs live in `.claude/hooks/linear_config.json`:

```json
{
  "workspace_slug": "my-startup",
  "team_id": "uuid-of-your-team",
  "project_id": "uuid-of-your-project",
  "assignee_id": "uuid-of-default-assignee",
  "issue_prefix": "ENG",
  "states": {
    "in_progress": "uuid-of-in-progress-state",
    "done": "uuid-of-done-state"
  },
  "labels": {
    "Bug": "uuid-of-bug-label",
    "Feature": "uuid-of-feature-label"
  }
}
```

This is the **only file with project-specific IDs** — everything else is generic.

## Customization

### Adding Custom Task Verbs

Edit `hooks/classify_prompt.py` and add verbs to `TASK_VERBS`:

```python
TASK_VERBS = {
    "fix", "add", "implement", ...
    "your_custom_verb",  # add here
}
```

### Adjusting Non-Task Patterns

Add regex patterns to `NON_TASK_PATTERNS` to filter out prompts that shouldn't create tickets:

```python
NON_TASK_PATTERNS = [
    r"^(how|what|why|where)\\b",
    r"^your_pattern",  # add here
]
```

### Disabling Hooks Temporarily

Remove or comment out the hook entries in `.claude/settings.json`. The hooks are safe to disable — they never block Claude Code.

## Files

```
claude-linear-sync/
├── README.md                     # This file
├── LICENSE                       # MIT
├── setup.py                      # Interactive setup wizard
├── hooks/
│   ├── classify_prompt.py        # Task classifier (UserPromptSubmit hook)
│   └── detect_commit.sh          # Commit detector (PostToolUse hook)
├── templates/
│   ├── linear_config.json        # Config template (placeholder IDs)
│   ├── settings.json             # Claude Code settings template
│   ├── claude-md-snippet.md      # CLAUDE.md section to paste
│   └── linear-pr-links.yml       # GitHub Action template
├── tests/
│   ├── test_classify_prompt.py   # Classifier unit tests
│   └── test_detect_commit.sh     # Commit detector unit tests
└── examples/
    └── linear_config.json        # Example config (fictional IDs)
```

## Runtime State

The hooks use `.claude/hooks/linear_state.json` to track the active ticket:

```json
{
  "ticket_id": "uuid-of-current-issue",
  "ticket_key": "ENG-42",
  "created_at": "2026-02-15T10:30:00Z"
}
```

This file is created by Claude (per CLAUDE.md instructions) and read by the commit hook. Add it to `.gitignore` — the setup wizard does this automatically.

## Troubleshooting

### Hooks not firing
- Verify `.claude/settings.json` exists and has the hook config
- Check `claude mcp list` to ensure the Linear MCP server is connected
- Start a new Claude Code session (hooks are loaded at session start)

### "MCP server not found" errors
- Install the Linear MCP server: `claude mcp add linear-server npx @ibraheem4/linear-mcp`
- Set `LINEAR_API_KEY` environment variable

### Tickets not being created
- Check that CLAUDE.md has the Linear Ticket Tracking section
- Verify `.claude/hooks/linear_config.json` has valid IDs
- Try a clear task prompt: "Fix the login bug in auth.py"

### Commit hook not detecting commits
- Ensure `.claude/hooks/linear_state.json` exists (created when a ticket is opened)
- The hook only fires for `git commit` commands via the Bash tool

### GitHub Action not adding links
- Commits must contain the issue prefix pattern (e.g., `ENG-42`)
- Check the workflow file has the correct `WORKSPACE_SLUG` and `ISSUE_PREFIX`

## How the Classifier Works

The `classify_prompt.py` hook uses fast heuristics (no LLM, <50ms):

1. **Task verbs** (fix, add, implement, etc.) → `[LINEAR-TASK-DETECTED]`
2. **Non-task patterns** (questions, slash commands, etc.) → no output
3. **Ambiguous verbs** (test, run, investigate) → `[LINEAR-TASK-AMBIGUOUS]`
4. **Plan execution phrases** (implement the, follow the plan) → `[LINEAR-TASK-DETECTED]`

Claude Code sees the injected context and follows the CLAUDE.md instructions to create/update tickets.

## License

MIT
