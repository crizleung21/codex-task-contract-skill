#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE="$ROOT/scripts/pre-commit-hook.sh"
GIT_DIR="$(git -C "$ROOT" rev-parse --git-dir 2>/dev/null)" || {
  echo "FAIL: repository Git directory was not found." >&2
  exit 1
}
if [[ "$GIT_DIR" != /* ]]; then
  GIT_DIR="$ROOT/$GIT_DIR"
fi
TARGET="$GIT_DIR/hooks/pre-commit"
FORCE=false

case "${1:-}" in
  "")
    ;;
  --force)
    FORCE=true
    ;;
  *)
    echo "Usage: $0 [--force]" >&2
    exit 2
    ;;
esac

mkdir -p "$(dirname "$TARGET")"

if [[ -f "$TARGET" ]]; then
  if cmp -s "$SOURCE" "$TARGET"; then
    echo "HOOK_ALREADY_INSTALLED: managed pre-commit hook is already installed."
    exit 0
  fi
  if [[ "$FORCE" != true ]]; then
    echo "FAIL: HOOK_EXISTS: existing pre-commit hook differs; rerun with --force to back it up and replace it." >&2
    exit 1
  fi
  timestamp="$(date -u +%Y%m%dT%H%M%SZ)"
  backup="$TARGET.backup-$timestamp"
  if [[ -e "$backup" ]]; then
    backup="$TARGET.backup-$timestamp-$$"
  fi
  cp -p "$TARGET" "$backup"
  echo "HOOK_BACKUP_CREATED: $backup"
fi

temporary="$(mktemp "$TARGET.tmp.XXXXXX")"
cp "$SOURCE" "$temporary"
chmod +x "$temporary"
mv "$temporary" "$TARGET"
echo "HOOK_INSTALLED: $TARGET"
