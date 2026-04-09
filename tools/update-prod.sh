#!/usr/bin/env bash
#
# update-prod.sh — safely pull the latest crypto-gui master on a prod box.
#
# Usage:
#   ./tools/update-prod.sh
#
# What it does:
#   1. Refuses to run unless the working tree is clean (network_config.json
#      is skip-worktree on prod and won't appear here — if it does, stop
#      and re-mark it).
#   2. Fetches origin and fast-forwards master. No merges, no rebases.
#   3. Prints which Python files changed so you know whether to restart
#      router.py, gui.py, or both.
#
# What it does NOT do:
#   - Restart any processes. Restart manually after reviewing the diff.
#   - Touch network_config.json or any skip-worktree files.

set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

echo "=== crypto-gui prod update ==="
echo "repo: $REPO_DIR"
echo

# 1. Working tree must be clean.
if ! git diff --quiet || ! git diff --cached --quiet; then
    echo "ERROR: working tree is not clean. Aborting."
    echo
    git status --short
    echo
    echo "If network_config.json is listed above, it means skip-worktree was lost."
    echo "Re-mark it with:"
    echo "    git update-index --skip-worktree network_config.json"
    exit 1
fi

# 2. Must be on master.
current_branch="$(git rev-parse --abbrev-ref HEAD)"
if [[ "$current_branch" != "master" ]]; then
    echo "Switching from '$current_branch' to master..."
    git checkout master
fi

# 3. Fetch and fast-forward.
echo "Fetching origin..."
git fetch origin

old_sha="$(git rev-parse HEAD)"
new_sha="$(git rev-parse origin/master)"

if [[ "$old_sha" == "$new_sha" ]]; then
    echo "Already up to date at $(git log -1 --oneline)."
    exit 0
fi

echo
echo "Pulling master ($(git rev-parse --short "$old_sha") -> $(git rev-parse --short "$new_sha"))..."
git pull --ff-only origin master

# 4. Show new commits.
echo
echo "=== New commits ==="
git log --oneline "$old_sha..$new_sha"

# 5. Show which files changed and recommend restarts.
echo
echo "=== Files changed ==="
changed_files="$(git diff --name-only "$old_sha..$new_sha")"
echo "$changed_files"

echo
echo "=== Restart recommendations ==="
needs_router=0
needs_gui=0

if echo "$changed_files" | grep -qE '^(parser\.py|router\.py|network/)'; then
    needs_router=1
fi

if echo "$changed_files" | grep -qE '^(gui\.py|cpp_structs\.py|widgets/|windows/|config/|mock_data_provider\.py)'; then
    needs_gui=1
fi

if [[ "$needs_router" == 1 ]]; then
    echo "  ⚠  Restart router.py (parser/network code changed)"
fi
if [[ "$needs_gui" == 1 ]]; then
    echo "  ⚠  Restart gui.py (GUI code changed)"
fi
if [[ "$needs_router" == 0 && "$needs_gui" == 0 ]]; then
    echo "  ✓  No restart needed (only docs/tests/scripts changed)"
fi

echo
echo "Done."
