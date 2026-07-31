#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

python3 "$ROOT/scripts/validate-installation-metadata.py"
python3 "$ROOT/scripts/validate-plugin-sync.py" --source worktree

echo "Package-layout smoke test passed; no host installation or activation was attempted."
