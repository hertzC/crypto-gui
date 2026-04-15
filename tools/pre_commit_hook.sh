#!/usr/bin/env bash
# Called by the Claude Code PreToolUse hook before any Bash tool use.
# Reads the hook JSON from stdin, checks if the command is `git commit`,
# and runs the test suite if so.
#
# Outputs blocking JSON ({"continue":false,...}) to stdout if tests fail;
# outputs nothing if tests pass or if the command is not a commit.
# Always exits 0 — the blocking decision is in the JSON, not the exit code.

input=$(cat)
cmd=$(echo "$input" | jq -r '.tool_input.command // ""' 2>/dev/null)

# Only intercept git commit invocations (not git commit --help, etc.)
if ! echo "$cmd" | grep -qE '\bgit commit\b'; then
    exit 0
fi

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

output=$(bash "$REPO/tools/run_tests.sh" 2>&1)
rc=$?

if [[ $rc -ne 0 ]]; then
    # Show the failure detail in Claude's context via additionalContext,
    # and block the commit via continue:false.
    jq -n \
        --arg reason "Pre-commit tests failed — commit blocked." \
        --arg ctx "$output" \
        '{
            "continue": false,
            "stopReason": $reason,
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "additionalContext": $ctx
            }
        }'
fi

exit 0
