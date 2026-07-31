#!/usr/bin/env python3
"""Compare the complete canonical and packaged Skill trees without mutation."""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from pathlib import PurePosixPath, PureWindowsPath

from lib.release_config import ReleaseConfigError, load_release_config

ROOT = Path(__file__).resolve().parents[1]
IGNORED_NAMES = {".DS_Store"}


def fail(message: str, failures: list[str]) -> None:
    failures.append(message)
    print(f"FAIL: {message}")


def validate_index_path(value: object, field: str) -> str:
    if not isinstance(value, str) or not value:
        raise ValueError(f"INDEX_CONFIG_INVALID:{field}")
    posix = PurePosixPath(value)
    windows = PureWindowsPath(value)
    if posix.is_absolute() or windows.is_absolute() or windows.drive or ".." in posix.parts or "\\" in value:
        raise ValueError(f"INDEX_CONFIG_PATH_INVALID:{field}")
    return posix.as_posix().rstrip("/")


def load_index_paths() -> tuple[str, str]:
    try:
        raw = git("show", ":config/release.json").stdout.decode("utf-8")
        config = json.loads(raw)
    except (UnicodeError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        raise ValueError(f"INDEX_CONFIG_INVALID:{exc}") from exc
    if not isinstance(config, dict):
        raise ValueError("INDEX_CONFIG_INVALID:not-an-object")
    return (
        validate_index_path(config.get("canonical_skill_path"), "canonical_skill_path"),
        validate_index_path(config.get("packaged_skill_path"), "packaged_skill_path"),
    )


def digest_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def worktree_files(base: Path) -> dict[str, str]:
    result: dict[str, str] = {}
    for path in base.rglob("*"):
        if not path.is_file() or path.name in IGNORED_NAMES:
            continue
        result[path.relative_to(base).as_posix()] = digest_bytes(path.read_bytes())
    return result


def git(*args: str, check: bool = True) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args],
        check=check,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def index_files(prefix: str) -> dict[str, str]:
    process = git("ls-files", "-s", "-z", "--", prefix)
    result: dict[str, str] = {}
    for raw_entry in process.stdout.split(b"\0"):
        if not raw_entry:
            continue
        metadata, raw_path = raw_entry.split(b"\t", 1)
        mode, object_id, stage = metadata.decode("ascii").split()
        if stage != "0":
            raise ValueError(f"INDEX_UNMERGED:{raw_path.decode('utf-8', errors='replace')}")
        repository_path = raw_path.decode("utf-8")
        if Path(repository_path).name in IGNORED_NAMES:
            continue
        relative = Path(repository_path).relative_to(prefix).as_posix()
        blob = git("cat-file", "blob", object_id).stdout
        result[relative] = f"{mode}:{digest_bytes(blob)}"
    return result


def compare(
    canonical: dict[str, str],
    packaged: dict[str, str],
    *,
    source: str,
) -> list[str]:
    failures: list[str] = []
    drift_code = "PLUGIN_SYNC_DRIFT" if source == "worktree" else "STAGED_PLUGIN_SYNC_DRIFT"
    canonical_set = set(canonical)
    packaged_set = set(packaged)
    for missing in sorted(canonical_set - packaged_set):
        fail(f"{drift_code}:PACKAGE_MISSING:{missing}", failures)
    for extra in sorted(packaged_set - canonical_set):
        fail(f"{drift_code}:PACKAGE_EXTRA:{extra}", failures)
    for relative in sorted(canonical_set & packaged_set):
        if canonical[relative] != packaged[relative]:
            fail(f"{drift_code}:PACKAGE_DRIFT:{relative}", failures)
    if not canonical:
        fail("CANONICAL_EMPTY", failures)
    return failures


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", choices=("worktree", "index"), default="worktree")
    args = parser.parse_args()
    try:
        if args.source == "worktree":
            config = load_release_config(ROOT)
            canonical_rel = config["canonical_skill_path"].rstrip("/")
            packaged_rel = config["packaged_skill_path"].rstrip("/")
            canonical_dir = config.path("canonical_skill_path")
            packaged_dir = config.path("packaged_skill_path")
            if not canonical_dir.is_dir():
                raise ValueError(f"CANONICAL_MISSING:{canonical_rel}")
            if not packaged_dir.is_dir():
                raise ValueError(f"PACKAGE_MISSING:{packaged_rel}")
            canonical = worktree_files(canonical_dir)
            packaged = worktree_files(packaged_dir)
        else:
            canonical_rel, packaged_rel = load_index_paths()
            canonical = index_files(canonical_rel)
            packaged = index_files(packaged_rel)
        failures = compare(canonical, packaged, source=args.source)
    except (OSError, ReleaseConfigError, subprocess.CalledProcessError, ValueError) as exc:
        print(f"FAIL: {exc}")
        return 1
    if failures:
        print(f"Plugin sync validation failed: {len(failures)} issue(s).")
        return 1
    print(f"Plugin sync validation passed for {args.source}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
