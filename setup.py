#!/usr/bin/env python3
"""
claude-linear-sync setup wizard.

Interactive installer that:
1. Prompts for Linear workspace details (or reads from existing config)
2. Copies hooks to .claude/hooks/
3. Merges hook config into .claude/settings.json
4. Outputs CLAUDE.md snippet to paste
5. Optionally copies GitHub Action
"""
import json
import os
import shutil
import sys
from pathlib import Path


def print_header():
    print()
    print("=" * 60)
    print("  claude-linear-sync setup")
    print("  Automated Linear ticket tracking for Claude Code")
    print("=" * 60)
    print()


def prompt_input(label: str, default: str = "") -> str:
    """Prompt user for input with optional default."""
    if default:
        raw = input(f"  {label} [{default}]: ").strip()
        return raw if raw else default
    while True:
        raw = input(f"  {label}: ").strip()
        if raw:
            return raw
        print("    (required)")


def prompt_yes_no(label: str, default: bool = True) -> bool:
    """Prompt user for yes/no."""
    suffix = "[Y/n]" if default else "[y/N]"
    raw = input(f"  {label} {suffix}: ").strip().lower()
    if not raw:
        return default
    return raw in ("y", "yes")


def collect_config() -> dict:
    """Interactively collect Linear configuration."""
    print("Step 1: Linear workspace configuration")
    print("  (Find these in Linear Settings > API or via the Linear MCP server)")
    print()

    config = {
        "workspace_slug": prompt_input("Workspace slug (e.g., 'my-startup')"),
        "team_id": prompt_input("Team ID (UUID)"),
        "project_id": prompt_input("Project ID (UUID, or 'none' to skip)", "none"),
        "assignee_id": prompt_input("Default assignee ID (UUID, or 'none' to skip)", "none"),
        "issue_prefix": prompt_input("Issue prefix (e.g., 'ENG')", "ENG"),
        "states": {},
        "labels": {},
    }

    # Clean up 'none' values
    if config["project_id"] == "none":
        config["project_id"] = ""
    if config["assignee_id"] == "none":
        config["assignee_id"] = ""

    print()
    print("Step 2: Workflow states")
    print("  (Find state IDs in Linear Settings > Teams > Workflow)")
    print()

    config["states"]["in_progress"] = prompt_input("'In Progress' state ID (UUID)")
    config["states"]["done"] = prompt_input("'Done' state ID (UUID)")

    print()
    print("Step 3: Labels (optional)")
    print("  Enter label name and ID pairs. Type 'done' when finished.")
    print()

    while True:
        name = input("  Label name (or 'done'): ").strip()
        if name.lower() == "done" or not name:
            break
        label_id = prompt_input(f"  Label ID for '{name}'")
        config["labels"][name] = label_id

    return config


def get_project_dir() -> Path:
    """Determine the target project directory."""
    print()
    print("Step 4: Target project")
    print()

    default_dir = os.getcwd()
    raw = input(f"  Project directory [{default_dir}]: ").strip()
    project_dir = Path(raw) if raw else Path(default_dir)

    if not project_dir.is_dir():
        print(f"  Error: {project_dir} is not a directory")
        sys.exit(1)

    return project_dir


def install_hooks(project_dir: Path, config: dict):
    """Copy hooks and config to the target project."""
    script_dir = Path(__file__).parent
    hooks_dir = project_dir / ".claude" / "hooks"
    hooks_dir.mkdir(parents=True, exist_ok=True)

    # Copy hook scripts
    for hook_file in ["classify_prompt.py", "detect_commit.sh"]:
        src = script_dir / "hooks" / hook_file
        dst = hooks_dir / hook_file
        shutil.copy2(src, dst)
        if hook_file.endswith(".sh"):
            dst.chmod(0o755)
        print(f"  Copied {hook_file} -> {dst}")

    # Write config
    config_path = hooks_dir / "linear_config.json"
    with open(config_path, "w") as f:
        json.dump(config, f, indent=2)
    print(f"  Created {config_path}")

    # Add linear_state.json to .gitignore if not already there
    gitignore = project_dir / ".gitignore"
    state_pattern = ".claude/hooks/linear_state.json"
    if gitignore.exists():
        content = gitignore.read_text()
        if state_pattern not in content:
            with open(gitignore, "a") as f:
                f.write(f"\n# Claude-Linear sync runtime state\n{state_pattern}\n")
            print(f"  Added {state_pattern} to .gitignore")
    else:
        with open(gitignore, "w") as f:
            f.write(f"# Claude-Linear sync runtime state\n{state_pattern}\n")
        print(f"  Created .gitignore with {state_pattern}")


def install_settings(project_dir: Path):
    """Merge hook configuration into .claude/settings.json."""
    settings_path = project_dir / ".claude" / "settings.json"
    script_dir = Path(__file__).parent
    template = json.loads((script_dir / "templates" / "settings.json").read_text())

    if settings_path.exists():
        existing = json.loads(settings_path.read_text())
        # Merge hooks into existing settings
        if "hooks" not in existing:
            existing["hooks"] = {}
        for event, rules in template.get("hooks", {}).items():
            if event not in existing["hooks"]:
                existing["hooks"][event] = rules
            else:
                # Append rules, avoiding duplicates by checking command strings
                existing_cmds = set()
                for rule in existing["hooks"][event]:
                    for hook in rule.get("hooks", []):
                        existing_cmds.add(hook.get("command", ""))
                for rule in rules:
                    new_hooks = [
                        h
                        for h in rule.get("hooks", [])
                        if h.get("command", "") not in existing_cmds
                    ]
                    if new_hooks:
                        existing["hooks"][event].append(
                            {**rule, "hooks": new_hooks}
                        )
        settings = existing
    else:
        settings = template

    with open(settings_path, "w") as f:
        json.dump(settings, f, indent=2)
    print(f"  {'Updated' if settings_path.exists() else 'Created'} {settings_path}")


def install_github_action(project_dir: Path, config: dict):
    """Copy and customize GitHub Action."""
    script_dir = Path(__file__).parent
    workflows_dir = project_dir / ".github" / "workflows"
    workflows_dir.mkdir(parents=True, exist_ok=True)

    template = (script_dir / "templates" / "linear-pr-links.yml").read_text()
    template = template.replace("YOUR_WORKSPACE_SLUG", config["workspace_slug"])
    template = template.replace("YOUR_PREFIX", config["issue_prefix"])

    dst = workflows_dir / "linear-pr-links.yml"
    dst.write_text(template)
    print(f"  Created {dst}")


def print_claude_md_snippet(config: dict):
    """Print the CLAUDE.md snippet for the user to paste."""
    script_dir = Path(__file__).parent
    snippet = (script_dir / "templates" / "claude-md-snippet.md").read_text()
    snippet = snippet.replace("PREFIX-XXX", f"{config['issue_prefix']}-XXX")
    snippet = snippet.replace("PREFIX", config["issue_prefix"])

    print()
    print("=" * 60)
    print("  CLAUDE.md snippet — paste this into your CLAUDE.md:")
    print("=" * 60)
    print()
    print(snippet)
    print("=" * 60)


def main():
    print_header()

    # Collect configuration
    config = collect_config()

    # Get target project directory
    project_dir = get_project_dir()

    print()
    print("Installing...")
    print()

    # Install hooks and config
    install_hooks(project_dir, config)

    # Install settings.json
    install_settings(project_dir)

    # Optional: GitHub Action
    print()
    if prompt_yes_no("Install GitHub Action for PR Linear links?"):
        install_github_action(project_dir, config)

    # Print CLAUDE.md snippet
    print_claude_md_snippet(config)

    print()
    print("Setup complete!")
    print()
    print("Next steps:")
    print("  1. Paste the CLAUDE.md snippet above into your project's CLAUDE.md")
    print("  2. Ensure the Linear MCP server is connected to Claude Code")
    print("     (check with: claude mcp list)")
    print("  3. Start a new Claude Code session and try a task prompt!")
    print()


if __name__ == "__main__":
    main()
