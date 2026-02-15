#!/usr/bin/env python3
"""Unit tests for the classify_prompt hook."""
import json
import os
import subprocess
import sys

# Also test the classify function directly
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "hooks"))
from classify_prompt import classify


def run_hook(prompt: str) -> str:
    """Run the classify_prompt.py hook with a given prompt and return stdout."""
    hook_path = os.path.join(os.path.dirname(__file__), "..", "hooks", "classify_prompt.py")
    input_json = json.dumps({"prompt": prompt, "session_id": "test-session"})
    result = subprocess.run(
        [sys.executable, hook_path],
        input=input_json,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, f"Hook exited with {result.returncode}: {result.stderr}"
    return result.stdout


def test_task_detection():
    """Task verbs should trigger LINEAR-TASK-DETECTED."""
    task_prompts = [
        "Fix the scoring bug in enhanced_rs1_scorer.py",
        "Add a new validator for UK profiles",
        "Implement the education scoring fix from the roadmap",
        "Refactor the multiplier system to use a single path",
        "Build a new API endpoint for batch scoring",
        "Update the company pedigree calculation",
        "Remove the dead recency_weight code",
        "Optimize the LLM extraction pipeline",
        "Debug why US scores are inflated",
        "Deploy the new scoring weights to production",
    ]
    for prompt in task_prompts:
        output = run_hook(prompt)
        assert "LINEAR-TASK-DETECTED" in output, f"Expected TASK-DETECTED for: {prompt!r}, got: {output!r}"
        # Verify it's valid JSON
        data = json.loads(output)
        assert "hookSpecificOutput" in data
        assert "additionalContext" in data["hookSpecificOutput"]


def test_non_task_filtering():
    """Questions and read-only prompts should produce no output."""
    non_task_prompts = [
        "How does the scoring formula work?",
        "What files handle university tier detection?",
        "Explain the education scoring logic",
        "Show me the config for US profiles",
        "Can you review this approach?",
        "Is the multiplier system correct?",
        "yes",
        "ok",
        "/commit",
        "/help",
        "thanks!",
    ]
    for prompt in non_task_prompts:
        output = run_hook(prompt)
        assert output.strip() == "", f"Expected no output for: {prompt!r}, got: {output!r}"


def test_ambiguous_detection():
    """Ambiguous verbs should trigger LINEAR-TASK-AMBIGUOUS."""
    ambiguous_prompts = [
        "Test the new scoring logic with US profiles",
        "Run the evaluation suite on the UK cohort",
        "Investigate why this profile scores 0.95",
    ]
    for prompt in ambiguous_prompts:
        output = run_hook(prompt)
        assert "LINEAR-TASK-AMBIGUOUS" in output, f"Expected TASK-AMBIGUOUS for: {prompt!r}, got: {output!r}"


def test_plan_execution():
    """Plan execution phrases should always be detected as tasks."""
    plan_prompts = [
        "Implement the following plan for education scoring",
        "Follow the plan in docs/IMPLEMENTATION_ROADMAP.md",
        "Execute the plan we discussed",
        "Work on the Phase 1 critical fixes",
    ]
    for prompt in plan_prompts:
        output = run_hook(prompt)
        assert "LINEAR-TASK-DETECTED" in output, f"Expected TASK-DETECTED for: {prompt!r}, got: {output!r}"


def test_short_prompts_ignored():
    """Very short prompts should be ignored."""
    assert classify("hi") is None
    assert classify("ok fix") is None
    assert classify("y") is None


def test_classify_function_directly():
    """Test the classify function returns correct categories."""
    assert classify("Fix the bug") == "task"
    assert classify("How does it work?") is None
    assert classify("Test the scoring") == "ambiguous"
    assert classify("Implement the new feature for user auth") == "task"
    assert classify("yes") is None


def test_always_exits_zero():
    """Hook should always exit 0, even with bad input."""
    hook_path = os.path.join(os.path.dirname(__file__), "..", "hooks", "classify_prompt.py")

    # Empty input
    result = subprocess.run(
        [sys.executable, hook_path],
        input="",
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0

    # Invalid JSON
    result = subprocess.run(
        [sys.executable, hook_path],
        input="not json at all",
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0

    # Missing prompt field
    result = subprocess.run(
        [sys.executable, hook_path],
        input=json.dumps({"session_id": "test"}),
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0


if __name__ == "__main__":
    print("Running classify_prompt tests...\n")
    tests = [
        test_task_detection,
        test_non_task_filtering,
        test_ambiguous_detection,
        test_plan_execution,
        test_short_prompts_ignored,
        test_classify_function_directly,
        test_always_exits_zero,
    ]
    passed = 0
    failed = 0
    for test in tests:
        try:
            test()
            print(f"  PASS: {test.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"  FAIL: {test.__name__}: {e}")
            failed += 1
        except Exception as e:
            print(f"  ERROR: {test.__name__}: {e}")
            failed += 1

    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)
