#!/bin/sh
# ensure-git-hooks.sh: switch on this repo's committed git hooks (.githooks/).
#
# .git/config is not committed, so a fresh clone or a new worktree runs no hooks
# until core.hooksPath is set. A SessionStart hook runs this every session; it is
# safe to re-run. It always prints exactly one ev= line, so "nothing printed"
# never passes for "all good".
#
# Usage: .claude/hooks/ensure-git-hooks.sh [repo-dir]

dir="${1:-${CLAUDE_PROJECT_DIR:-$PWD}}"
ts=$(date -u +%Y-%m-%dT%H:%M:%SZ)

root=$(git -C "$dir" rev-parse --show-toplevel 2>/dev/null) || {
  echo "$ts ev=git_hooks state=not_a_repo dir=$dir msg=\"git hooks not set: not a git repo\""
  exit 0
}

if [ ! -d "$root/.githooks" ]; then
  echo "$ts ev=git_hooks state=no_githooks_dir msg=\"no .githooks folder, so no hooks to switch on\""
  exit 0
fi

chmod +x "$root"/.githooks/* 2>/dev/null

current=$(git -C "$root" config core.hooksPath 2>/dev/null)
if [ "$current" = ".githooks" ]; then
  state=already_set
else
  git -C "$root" config core.hooksPath .githooks
  state=set
fi

if command -v gitleaks >/dev/null 2>&1; then
  echo "$ts ev=git_hooks state=$state hooksPath=.githooks gitleaks=ok"
else
  echo "$ts ev=git_hooks state=gitleaks_missing hooksPath=.githooks msg=\"commits are blocked until gitleaks is installed: brew install gitleaks\""
fi
exit 0
