#!/usr/bin/env python3
"""Validate the authoritative release configuration."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))

from scripts.lib.release_config import (  # noqa: E402
    ReleaseConfigError,
    load_release_config,
)


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate config/release.json and all configured targets.",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=REPOSITORY_ROOT,
        help="repository root (defaults to the checkout containing this script)",
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    try:
        config = load_release_config(args.root)
    except ReleaseConfigError as exc:
        print(f"FAIL {exc}", file=sys.stderr)
        return 1

    print(
        "Release configuration valid: "
        f"{config['release_tag']} ({config['release_status']}), "
        f"schema {config['schema_version']}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
