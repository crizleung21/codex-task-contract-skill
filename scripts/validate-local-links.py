#!/usr/bin/env python3
"""Validate repository-local Markdown links and reject machine-specific targets."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_PARTS = {".git", "node_modules"}
FORBIDDEN_DESTINATIONS = (
    "file://",
    "sandbox:",
    "/Users/",
    "/home/",
    "/root/",
    "/workspace/",
)
WINDOWS_PROFILE = re.compile(r"(?i)(?:[a-z]:[\\/])Users[\\/]")
INLINE_LINK = re.compile(r"!?\[[^\]]*]\(([^)\n]+)\)")
REFERENCE_LINK = re.compile(r"(?m)^[ \t]{0,3}\[[^\]]+]:[ \t]*(\S+)")
FENCE = re.compile(r"(?ms)^ {0,3}(```|~~~).*?^ {0,3}\1[ \t]*$")


def markdown_files(root: Path) -> list[Path]:
    return sorted(
        path
        for path in root.rglob("*.md")
        if path.is_file() and not EXCLUDED_PARTS.intersection(path.relative_to(root).parts)
    )


def normalize_destination(raw: str) -> str:
    destination = raw.strip()
    if destination.startswith("<"):
        closing = destination.find(">")
        if closing != -1:
            return destination[1:closing]
    if " " in destination:
        destination = destination.split(" ", 1)[0]
    return destination.strip()


def iter_destinations(text: str):
    without_fences = FENCE.sub("", text)
    for match in INLINE_LINK.finditer(without_fences):
        yield normalize_destination(match.group(1))
    for match in REFERENCE_LINK.finditer(without_fences):
        yield normalize_destination(match.group(1))


def validate(root: Path = ROOT) -> list[str]:
    failures: list[str] = []
    resolved_root = root.resolve()
    for path in markdown_files(root):
        rel = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8")
        for destination in iter_destinations(text):
            decoded = unquote(destination)
            if any(token in decoded for token in FORBIDDEN_DESTINATIONS) or WINDOWS_PROFILE.search(decoded):
                failures.append(f"LOCAL_LINK_MACHINE_SPECIFIC:{rel}:{destination}")
                continue
            split = urlsplit(destination)
            if split.scheme or destination.startswith("#"):
                continue
            local_path = unquote(split.path)
            if not local_path:
                continue
            if local_path.startswith("/"):
                failures.append(f"ABSOLUTE_LOCAL_LINK:{rel}:{destination}")
                continue
            candidate = (path.parent / local_path).resolve()
            try:
                candidate.relative_to(resolved_root)
            except ValueError:
                failures.append(f"LOCAL_LINK_ESCAPE:{rel}:{destination}")
                continue
            if not candidate.exists():
                failures.append(f"BROKEN_LOCAL_LINK:{rel}:{destination}")
    return failures


def main() -> int:
    failures = validate()
    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"Local-link validation failed: {len(failures)} issue(s).")
        return 1
    print("Local-link validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
