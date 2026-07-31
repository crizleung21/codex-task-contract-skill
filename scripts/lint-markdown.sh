#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LINTER="$ROOT/node_modules/.bin/markdownlint-cli2"

if [[ ! -x "$LINTER" ]]; then
  echo "FAIL: LINTER_UNAVAILABLE: run 'npm ci --ignore-scripts' in $ROOT." >&2
  exit 1
fi

cd "$ROOT"
if ! "$LINTER"; then
  echo "FAIL: MARKDOWN_LINT_FAILED" >&2
  exit 1
fi
