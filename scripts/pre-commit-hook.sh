#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT=""

for candidate in "$SCRIPT_DIR/.." "$SCRIPT_DIR/../.."; do
  [[ -d "$candidate" ]] || continue
  candidate="$(cd "$candidate" && pwd)"
  discovered="$(git -C "$candidate" rev-parse --show-toplevel 2>/dev/null)" ||
    continue
  if [[ "$discovered" == "$candidate" &&
    -f "$discovered/scripts/validate-staged-tree.sh" ]]; then
    ROOT="$discovered"
    break
  fi
done

if [[ -z "$ROOT" ]]; then
  echo "FAIL: repository root was not found." >&2
  exit 1
fi

echo "Running non-mutating staged-tree validation gates..."
exec bash "$ROOT/scripts/validate-staged-tree.sh"
