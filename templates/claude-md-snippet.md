## Linear Ticket Tracking (Automated)

This project has automated Linear integration via Claude Code hooks. Tickets are created and updated automatically as you work.

### How It Works

1. **Task Detection**: When you receive a coding task (fix, implement, add, etc.), the `UserPromptSubmit` hook fires and injects `[LINEAR-TASK-DETECTED]` context
2. **Ticket Creation**: You create a Linear ticket via MCP before starting work
3. **Commit Detection**: When you run `git commit`, the `PostToolUse` hook fires and injects `[LINEAR-COMMIT-DETECTED]` context with the active ticket
4. **Ticket Update**: You update the Linear ticket with commit details and close it when done

### Configuration

All Linear IDs are in `.claude/hooks/linear_config.json`:
- `team_id`, `project_id`, `assignee_id` — for ticket creation
- `states.in_progress`, `states.done` — workflow state IDs
- `labels` — label name to ID mapping

### When You See [LINEAR-TASK-DETECTED]

1. Check `.claude/hooks/linear_state.json` — if an active ticket exists for related work, reuse it
2. If no active ticket, create one:
   ```
   mcp__linear-server__create_issue with:
   - team_id: from config
   - title: concise task description
   - project_id: from config
   - assignee_id: from config
   - state_id: config.states.in_progress
   - label_ids: pick appropriate labels from config
   - priority: 1=Urgent, 2=High, 3=Medium, 4=Low
   ```
3. Write state file `.claude/hooks/linear_state.json`:
   ```json
   {"ticket_id": "<issue-id>", "ticket_key": "PREFIX-XXX", "created_at": "<iso-timestamp>"}
   ```
4. Use commit message format: `PREFIX-XXX: type(scope): description`

### When You See [LINEAR-COMMIT-DETECTED]

1. Add a comment to the ticket via `mcp__linear-server__create_comment` with commit hash, message, and files changed
2. If the task is complete:
   - Update ticket state to Done via `mcp__linear-server__update_issue` with `state_id: config.states.done`
   - Delete `.claude/hooks/linear_state.json`
3. If more work remains, keep the ticket open

### Smart Ticket Grouping

- If the current prompt is closely related to the active ticket's work, reuse the ticket
- If the prompt is about a distinctly different task, close the old ticket and create a new one
- For multi-commit tasks, keep the ticket open and append commit info as comments

### Stale Ticket Handling

If `.claude/hooks/linear_state.json` exists from a prior session, check the ticket status in Linear. If the work was completed or abandoned, close it with a note. Then clear the state file before creating a new ticket.
