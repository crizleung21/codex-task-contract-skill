#!/usr/bin/env python3
"""Validate active documentation inventory, language, and command truth."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from lib.release_config import ReleaseConfigError, load_release_config

ROOT = Path(__file__).resolve().parents[1]
CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af]")

REQUIRED_DOCS = (
    "README.md",
    "CHANGELOG.md",
    "AGENTS.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "docs/authoring-guide.md",
    "docs/behavior-contract.md",
    "docs/ci.md",
    "docs/design-principles.md",
    "docs/installation.md",
    "docs/loop-contract-mode.md",
    "docs/loop-engineering.md",
    "docs/plugin-manifest.md",
    "docs/plugin-packaging.md",
    "docs/release-process.md",
    "docs/roadmap.md",
    "docs/schema-design.md",
    "docs/snapshot-testing.md",
    "docs/testing.md",
    "docs/usage.md",
    "docs/validator-design.md",
)

ACTIVE_COMMAND_DOCS = (
    "README.md",
    "AGENTS.md",
    "CONTRIBUTING.md",
    "docs/ci.md",
    "docs/installation.md",
    "docs/plugin-packaging.md",
    "docs/release-process.md",
    "docs/testing.md",
    "docs/validator-design.md",
)

OBSOLETE_COMMANDS = (
    "scripts/run-snapshots.py",
    "scripts/validate-contract-semantics.py",
    "scripts/smoke-test-installation.sh",
)


def main() -> int:
    failures: list[str] = []
    try:
        config = load_release_config(ROOT)
    except ReleaseConfigError as exc:
        print(f"FAIL: {exc}")
        return 1

    checklist = f"docs/{config['release_tag']}-release-checklist.md"
    for relative in (*REQUIRED_DOCS, checklist):
        path = ROOT / relative
        if not path.is_file():
            failures.append(f"DOC_MISSING:{relative}")
            continue
        text = path.read_text(encoding="utf-8")
        if not text.startswith("# "):
            failures.append(f"DOC_H1_MISSING:{relative}")
        if text.count("\n# ") > 0:
            failures.append(f"DOC_MULTIPLE_H1:{relative}")

    for relative in ACTIVE_COMMAND_DOCS:
        path = ROOT / relative
        if not path.is_file():
            continue
        text = path.read_text(encoding="utf-8")
        for command in OBSOLETE_COMMANDS:
            if command in text:
                failures.append(f"DOC_OBSOLETE_COMMAND:{relative}:{command}")
        if "scripts/validate-release.sh" not in text and relative not in {
            "docs/installation.md",
            "docs/plugin-packaging.md",
        }:
            failures.append(f"DOC_CANONICAL_WRAPPER_MISSING:{relative}")

    checklist_path = ROOT / checklist
    if checklist_path.is_file():
        checklist_text = checklist_path.read_text(encoding="utf-8")
        for term in (
            config["release_tag"],
            config["baseline_tag"],
            config["schema_version"],
            "Gate",
            "Result",
            "Evidence",
            "Commit",
            "Reviewer",
            "Date",
            "Manual Host Installation Acceptance",
            "scripts/validate-release.sh",
        ):
            if term not in checklist_text:
                failures.append(f"CHECKLIST_TERM_MISSING:{term}")

    installation = ROOT / "docs" / "installation.md"
    if installation.is_file():
        content = installation.read_text(encoding="utf-8")
        for term in (
            "Repository Marketplace Development",
            "Personal or Local Skill",
            "Update",
            "Uninstall",
            "Supported Surfaces",
            "Package-Layout",
            "Manual Host",
            "$task-contract",
            "@task-contract",
            "Troubleshooting",
        ):
            if term not in content:
                failures.append(f"INSTALLATION_DOC_TERM_MISSING:{term}")

    markdown_paths = [
        path
        for path in ROOT.rglob("*.md")
        if ".git" not in path.parts and "node_modules" not in path.parts
    ]
    for path in markdown_paths:
        text = path.read_text(encoding="utf-8")
        if CJK.search(text):
            failures.append(f"DOC_LANGUAGE_NOT_ENGLISH:{path.relative_to(ROOT)}")

    skill_path = config.path("canonical_skill_path") / "SKILL.md"
    if skill_path.is_file() and len(skill_path.read_text(encoding="utf-8").splitlines()) >= 500:
        failures.append("SKILL_PROGRESSIVE_DISCLOSURE_LIMIT")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"Documentation validation failed: {len(failures)} issue(s).")
        return 1
    print("Documentation validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
