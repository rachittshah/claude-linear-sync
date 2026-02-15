#!/usr/bin/env bash
# Unit tests for detect_commit.sh hook.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
HOOK="$SCRIPT_DIR/../hooks/detect_commit.sh"
PASSED=0
FAILED=0

pass() { echo "  PASS: $1"; ((PASSED++)); }
fail() { echo "  FAIL: $1: $2"; ((FAILED++)); }

echo "Running detect_commit tests..."
echo

# Test 1: Non-commit commands produce no output
test_non_commit() {
    local INPUT='{"tool_input":{"command":"git status"},"tool_response":{"stdout":"on branch main"}}'
    local OUTPUT
    OUTPUT=$(echo "$INPUT" | bash "$HOOK" 2>/dev/null)
    if [[ -z "$OUTPUT" ]]; then
        pass "non-commit command produces no output"
    else
        fail "non-commit command produces no output" "got: $OUTPUT"
    fi
}

# Test 2: Commit without state file produces no output
test_no_state_file() {
    local INPUT='{"tool_input":{"command":"git commit -m \"test\""},"tool_response":{"stdout":"1 file changed"}}'
    # Ensure no state file exists in the hook's directory
    local HOOK_DIR
    HOOK_DIR="$(dirname "$HOOK")"
    rm -f "$HOOK_DIR/linear_state.json"

    local OUTPUT
    OUTPUT=$(echo "$INPUT" | bash "$HOOK" 2>/dev/null)
    if [[ -z "$OUTPUT" ]]; then
        pass "commit without state file produces no output"
    else
        fail "commit without state file produces no output" "got: $OUTPUT"
    fi
}

# Test 3: Commit with state file produces LINEAR-COMMIT-DETECTED
test_commit_with_state() {
    local HOOK_DIR
    HOOK_DIR="$(dirname "$HOOK")"

    # Create temporary state file
    echo '{"ticket_id":"abc-123","ticket_key":"ENG-42"}' > "$HOOK_DIR/linear_state.json"

    local INPUT='{"tool_input":{"command":"git commit -m \"fix: thing\""},"tool_response":{"stdout":"1 file changed"}}'
    local OUTPUT
    OUTPUT=$(echo "$INPUT" | bash "$HOOK" 2>/dev/null)

    # Clean up
    rm -f "$HOOK_DIR/linear_state.json"

    if [[ "$OUTPUT" == *"LINEAR-COMMIT-DETECTED"* ]]; then
        pass "commit with state file produces LINEAR-COMMIT-DETECTED"
    else
        fail "commit with state file produces LINEAR-COMMIT-DETECTED" "got: $OUTPUT"
    fi
}

# Test 4: Hook always exits 0
test_always_exits_zero() {
    echo "" | bash "$HOOK" 2>/dev/null
    local EXIT_CODE=$?
    if [[ $EXIT_CODE -eq 0 ]]; then
        pass "empty input exits 0"
    else
        fail "empty input exits 0" "exit code: $EXIT_CODE"
    fi

    echo "not json" | bash "$HOOK" 2>/dev/null
    EXIT_CODE=$?
    if [[ $EXIT_CODE -eq 0 ]]; then
        pass "invalid JSON exits 0"
    else
        fail "invalid JSON exits 0" "exit code: $EXIT_CODE"
    fi
}

# Test 5: Non-git commands are ignored
test_non_git_command() {
    local INPUT='{"tool_input":{"command":"npm test"},"tool_response":{"stdout":"tests passed"}}'
    local OUTPUT
    OUTPUT=$(echo "$INPUT" | bash "$HOOK" 2>/dev/null)
    if [[ -z "$OUTPUT" ]]; then
        pass "non-git command produces no output"
    else
        fail "non-git command produces no output" "got: $OUTPUT"
    fi
}

# Run all tests
test_non_commit
test_no_state_file
test_commit_with_state
test_always_exits_zero
test_non_git_command

echo
echo "$PASSED passed, $FAILED failed"
exit $((FAILED > 0 ? 1 : 0))
