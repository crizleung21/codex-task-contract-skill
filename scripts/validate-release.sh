#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

python3 "$ROOT/scripts/validate-release-config.py"
python3 "$ROOT/scripts/validate-plugin-sync.py" --source worktree
python3 "$ROOT/scripts/validate-repo.py"
python3 "$ROOT/scripts/validate-fixture-inventory.py"
python3 "$ROOT/scripts/render-fixture-matrix.py" --check
python3 "$ROOT/scripts/validate-loop-contract-fixtures.py"
python3 "$ROOT/scripts/validate-release-consistency.py"
python3 "$ROOT/scripts/validate-schemas.py"
python3 "$ROOT/scripts/validate-docs.py"
python3 "$ROOT/scripts/validate-local-links.py"
python3 "$ROOT/scripts/validate-snapshot-metadata.py"
python3 "$ROOT/scripts/test-loop-runner.py"
python3 "$ROOT/scripts/validate-expected-output-metadata.py"
python3 "$ROOT/scripts/validate-installation-metadata.py"
bash "$ROOT/scripts/smoke-test-package-layout.sh"
bash "$ROOT/scripts/lint-markdown.sh"

echo "Canonical v0.5.1 release validation passed."
