#!/usr/bin/env python3
"""
Claude Code hook: UserPromptSubmit
Classifies user prompts as task-like (likely needs a Linear ticket) or not.
Outputs structured JSON context for Claude to act on.

Part of claude-linear-sync: https://github.com/anthropics/claude-linear-sync

Always exits 0 — never blocks the user.
"""
import json
import os
import re
import sys

# Task-indicating verbs (imperative mood = code work to be done)
TASK_VERBS = {
    "fix",
    "add",
    "implement",
    "build",
    "create",
    "refactor",
    "update",
    "change",
    "modify",
    "remove",
    "delete",
    "migrate",
    "upgrade",
    "optimize",
    "improve",
    "resolve",
    "debug",
    "patch",
    "wire",
    "integrate",
    "connect",
    "extract",
    "replace",
    "rewrite",
    "deploy",
    "configure",
    "setup",
    "enable",
    "disable",
    "write",
    "redesign",
    "restructure",
    "rework",
    "consolidate",
    "unify",
    "split",
    "merge",
    "decouple",
    "introduce",
}

# Non-task patterns (questions, reading, analysis, slash commands)
NON_TASK_PATTERNS = [
    r"^(how|what|why|where|when|who|which|can|could|would|should|is|are|does|do|did)\b",
    r"^(explain|describe|show|list|tell|help me understand)\b",
    r"^(read|look|check|review|analyze|understand|explore|search|find)\b",
    r"^/",  # slash commands
    r"^(yes|no|ok|sure|thanks|thank|y|n)\b",  # conversational
    r"^(commit|push|pr|pull request)\b",  # git ops (not new tasks)
]

# Ambiguous verbs (could be task or conversation)
AMBIGUOUS_VERBS = {"test", "run", "investigate", "research", "evaluate", "assess", "try"}

# Plan execution phrases (always tasks)
PLAN_PHRASES = [
    "implement the",
    "implement this",
    "implement following",
    "follow the plan",
    "execute the plan",
    "implement plan",
    "carry out",
    "work on",
    "start on",
    "pick up",
    "tackle",
]


def load_config():
    """Load linear_config.json from the same directory as this script."""
    script_dir = os.path.dirname(os.path.abspath(__file__))
    config_path = os.path.join(script_dir, "linear_config.json")
    try:
        with open(config_path) as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def classify(prompt: str):
    """Returns 'task', 'ambiguous', or None."""
    prompt_stripped = prompt.strip()
    prompt_lower = prompt_stripped.lower()

    # Skip very short prompts
    if len(prompt_lower) < 8:
        return None

    # Skip non-task patterns
    for pattern in NON_TASK_PATTERNS:
        if re.match(pattern, prompt_lower):
            return None

    # Check plan execution phrases (always tasks)
    for phrase in PLAN_PHRASES:
        if phrase in prompt_lower:
            return "task"

    # Tokenize first few words for verb matching
    words = prompt_lower.split()
    first_word = words[0] if words else ""

    # Strong signal: prompt starts with a task verb
    if first_word in TASK_VERBS:
        return "task"

    # Weaker signal: task verb appears later in prompt
    for verb in TASK_VERBS:
        if f" {verb} " in f" {prompt_lower} ":
            return "task"

    # Ambiguous verbs
    if first_word in AMBIGUOUS_VERBS:
        return "ambiguous"
    for verb in AMBIGUOUS_VERBS:
        if f" {verb} " in f" {prompt_lower} ":
            return "ambiguous"

    return None


def main():
    try:
        input_data = json.loads(sys.stdin.read())
        prompt = input_data.get("prompt", "")

        config = load_config()
        prefix = config.get("issue_prefix", "TICKET")

        result = classify(prompt)

        if result == "task":
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": (
                        "[LINEAR-TASK-DETECTED]\n"
                        "A coding task has been detected. Before starting work:\n"
                        "1. Check .claude/hooks/linear_state.json for an active ticket\n"
                        "2. If no active ticket exists for this work, create one via mcp__linear-server__create_issue\n"
                        "3. Read .claude/hooks/linear_config.json for project IDs, labels, and state IDs\n"
                        "4. Write the ticket ID to .claude/hooks/linear_state.json\n"
                        f"5. Use commit format: {prefix}-XX: type(scope): description"
                    ),
                }
            }
            json.dump(output, sys.stdout)
        elif result == "ambiguous":
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "UserPromptSubmit",
                    "additionalContext": (
                        "[LINEAR-TASK-AMBIGUOUS]\n"
                        "This prompt might involve code changes. If you end up editing files,\n"
                        "consider creating a Linear ticket to track the work.\n"
                        "Config: .claude/hooks/linear_config.json"
                    ),
                }
            }
            json.dump(output, sys.stdout)

    except Exception:
        pass  # Never block the user

    sys.exit(0)


if __name__ == "__main__":
    main()
