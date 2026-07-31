#!/usr/bin/env python3
"""Safely rebuild the packaged Skill from the canonical Skill tree."""

from __future__ import annotations

import os
import shutil
import sys
import tempfile
from pathlib import Path

from lib.release_config import load_release_config

ROOT = Path(__file__).resolve().parents[1]


def inventory(base: Path) -> dict[str, bytes]:
    return {
        path.relative_to(base).as_posix(): path.read_bytes()
        for path in base.rglob("*")
        if path.is_file() and path.name != ".DS_Store"
    }


def main() -> int:
    try:
        config = load_release_config(ROOT)
        source = config.path("canonical_skill_path")
        destination = config.path("packaged_skill_path")
        if not source.is_dir() or not (source / "SKILL.md").is_file():
            raise ValueError("canonical Skill is incomplete")
        source_inventory = inventory(source)
        if not source_inventory:
            raise ValueError("canonical Skill contains no files")

        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary_parent = Path(tempfile.mkdtemp(prefix=f".{destination.name}.build-", dir=destination.parent))
        candidate = temporary_parent / destination.name
        shutil.copytree(source, candidate, symlinks=False)
        if inventory(candidate) != source_inventory:
            raise ValueError("temporary package does not match canonical Skill")

        backup = destination.with_name(f".{destination.name}.backup-{os.getpid()}")
        if backup.exists():
            raise ValueError(f"stale package backup exists: {backup}")
        moved_old = False
        try:
            if destination.exists():
                destination.rename(backup)
                moved_old = True
            candidate.rename(destination)
        except Exception:
            if moved_old and not destination.exists():
                backup.rename(destination)
            raise
        finally:
            shutil.rmtree(temporary_parent, ignore_errors=True)
        if backup.exists():
            shutil.rmtree(backup)
        if inventory(destination) != source_inventory:
            raise ValueError("installed package does not match canonical Skill")
    except Exception as exc:
        print(f"FAIL: package sync aborted without accepting an unverified package: {exc}", file=sys.stderr)
        return 1
    print("Synced canonical task-contract Skill into the plugin package.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
