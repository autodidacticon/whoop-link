#!/bin/bash
# Link the devcontainer's "-workspace" project identity to the host's project
# directory so Claude Code shares memory and conversations across both contexts.
#
# Runs as postStartCommand (non-root). Requires ~/.claude to be bind-mounted.

set -euo pipefail

PROJECTS_DIR="$HOME/.claude/projects"
DEVCONTAINER_PROJECT="$PROJECTS_DIR/-workspace"

# Skip if symlink or directory already exists
if [ -e "$DEVCONTAINER_PROJECT" ] || [ -L "$DEVCONTAINER_PROJECT" ]; then
  exit 0
fi

# Derive repo name from git remote
PROJECT_NAME=$(basename "$(git -C /workspace remote get-url origin 2>/dev/null)" .git)
if [ -z "$PROJECT_NAME" ]; then
  echo "init-claude-project: no git remote found, skipping"
  exit 0
fi

# Find an existing project directory matching this repo name
match=$(find "$PROJECTS_DIR" -maxdepth 1 -name "*${PROJECT_NAME}" -not -name "-workspace" -type d 2>/dev/null | head -1)
if [ -z "$match" ]; then
  echo "init-claude-project: no existing project dir matching '$PROJECT_NAME', skipping"
  exit 0
fi

ln -s "$(basename "$match")" "$DEVCONTAINER_PROJECT"
echo "init-claude-project: linked -workspace -> $(basename "$match")"
