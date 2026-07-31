#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

python3 "$ROOT/scripts/sync-plugin-package.py"
python3 "$ROOT/scripts/validate-plugin-sync.py" --source worktree
