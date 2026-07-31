#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if ! python3 -c 'import jsonschema' >/dev/null 2>&1; then
  echo "FAIL: PY_VALIDATOR_UNAVAILABLE: install requirements-validation.lock before committing." >&2
  exit 1
fi

python3 "$ROOT/scripts/validate-plugin-sync.py" --source index
git -C "$ROOT" diff --cached --check

STAGED_ROOT="$(mktemp -d "${TMPDIR:-/tmp}/task-contract-staged.XXXXXX")"
cleanup() {
  rm -rf "$STAGED_ROOT"
}
trap cleanup EXIT

git -C "$ROOT" checkout-index --all --prefix="$STAGED_ROOT/"

python3 "$STAGED_ROOT/scripts/validate-release-config.py"
python3 "$STAGED_ROOT/scripts/validate-repo.py"
python3 "$STAGED_ROOT/scripts/validate-fixture-inventory.py"
python3 "$STAGED_ROOT/scripts/render-fixture-matrix.py" --check
python3 "$STAGED_ROOT/scripts/validate-loop-contract-fixtures.py"
python3 "$STAGED_ROOT/scripts/validate-schemas.py"

echo "Staged-tree validation passed."
