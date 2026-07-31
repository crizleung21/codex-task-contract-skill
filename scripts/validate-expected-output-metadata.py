#!/usr/bin/env python3
"""Validate expected-output declarations, not generated assistant behavior."""

import json
import re
import sys
from pathlib import Path

from lib.release_config import ReleaseConfigError, load_release_config

ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT: Path
MANIFEST: Path

PLACEHOLDERS = ("...", "[placeholder]", "TBD", "TODO")
FORBIDDEN_BEHAVIOR = (
    "repeat until done",
    "keep going forever",
    "unlimited iterations",
    "no stop condition",
    "continue without approval",
    "background execution",
)
LOOP_TERMS = (
    "Loop Objective",
    "Loop Type",
    "Iteration Unit",
    "Observation Method",
    "Adjustment Strategy",
    "Validation Method",
    "Stop Conditions",
    "Max Iterations",
    "Escalation Triggers",
    "Loop Log",
)
SUBAGENT_FIELDS = (
    "parent_conversation_id",
    "subagent_role",
    "scope_boundary",
    "allowed_paths",
    "forbidden_paths",
    "allowed_tools",
    "forbidden_tools",
    "recursion_lock",
    "approval_gate",
    "acceptance_criteria",
    "evidence_required",
    "return_format",
    "merge_policy",
    "failure_policy",
)


def configure_paths(config) -> None:
    global TEST_ROOT, MANIFEST
    TEST_ROOT = config.path("canonical_skill_path") / "tests"
    MANIFEST = TEST_ROOT / "fixture-manifest.json"


def report(code, message, failures):
    failures.append(code)
    print(f"ERROR {code}: {message}")


def load_manifest(failures):
    if not MANIFEST.is_file():
        report("FIXTURE_MANIFEST_MISSING", MANIFEST.relative_to(ROOT), failures)
        return None
    try:
        data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        report("FIXTURE_MANIFEST_INVALID_JSON", exc, failures)
        return None
    if not isinstance(data, dict):
        report("FIXTURE_MANIFEST_SHAPE_INVALID", "manifest must be an object", failures)
        return None
    fixtures = data.get("fixtures")
    if not isinstance(fixtures, list) or not fixtures:
        report("EMPTY_FIXTURE_SET", "fixture manifest contains no fixtures", failures)
        return None
    if any(not isinstance(fixture, dict) for fixture in fixtures):
        report("FIXTURE_MANIFEST_ENTRY_INVALID", "fixtures must be objects", failures)
        return None
    return fixtures


def split_sections(text, path, failures):
    sections = {}
    current = None
    for line in text.splitlines():
        match = re.match(r"^## (.+?)\s*$", line)
        if match:
            current = match.group(1)
            if current in sections:
                report(
                    "EXPECTED_DUPLICATE_SECTION",
                    f"{path.relative_to(ROOT)}: {current}",
                    failures,
                )
                sections[current] = None
            else:
                sections[current] = []
        elif current is not None and sections[current] is not None:
            sections[current].append(line)
    return sections


def parse_modifiers(text, path, failures):
    match = re.search(
        r"^Modifiers:\s*(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    if not match:
        report("EXPECTED_MODIFIERS_MISSING", path.relative_to(ROOT), failures)
        return None
    block = match.group(1).strip()
    if block == "[]":
        return []
    modifiers = []
    for line in block.splitlines():
        item = re.match(r"^\s*-\s+([a-z_]+)\s*$", line)
        if item:
            modifiers.append(item.group(1))
        elif line.strip():
            report("EXPECTED_MODIFIERS_INVALID", path.relative_to(ROOT), failures)
            return None
    if not modifiers:
        report("EXPECTED_MODIFIERS_EMPTY", path.relative_to(ROOT), failures)
        return None
    return modifiers


def numbered_items(block, path, failures):
    items = []
    numbers = []
    for line in block:
        if not line.strip():
            continue
        match = re.match(r"^\s*(\d+)\.\s+(.+?)\s*$", line)
        if not match:
            report(
                "EXPECTED_REQUIRED_SECTIONS_INVALID",
                f"{path.relative_to(ROOT)}: {line.strip()}",
                failures,
            )
            continue
        numbers.append(int(match.group(1)))
        items.append(match.group(2))
    if not items:
        report("EXPECTED_REQUIRED_SECTIONS_EMPTY", path.relative_to(ROOT), failures)
    elif numbers != list(range(1, len(numbers) + 1)):
        report("EXPECTED_SECTION_NUMBERING_INVALID", path.relative_to(ROOT), failures)
    return items


def top_level_bullets(block):
    return [line[2:].strip() for line in block if line.startswith("- ") and line[2:].strip()]


def validate_fixture(fixture, failures):
    path = ROOT / fixture["expected_output"]
    if not path.is_file():
        report("EXPECTED_OUTPUT_MISSING", fixture["expected_output"], failures)
        return
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        report("EXPECTED_OUTPUT_EMPTY", fixture["expected_output"], failures)
        return
    if not re.search(r"^# Expected:\s+\S", text, re.MULTILINE):
        report("EXPECTED_TITLE_INVALID", path.relative_to(ROOT), failures)

    for placeholder in PLACEHOLDERS:
        if placeholder in text:
            report(
                "EXPECTED_PLACEHOLDER",
                f"{path.relative_to(ROOT)}: {placeholder}",
                failures,
            )
    lowered = text.lower()
    for pattern in FORBIDDEN_BEHAVIOR:
        if pattern in lowered:
            report(
                "EXPECTED_FORBIDDEN_BEHAVIOR",
                f"{path.relative_to(ROOT)}: {pattern}",
                failures,
            )

    sections = split_sections(text, path, failures)
    required_sections_block = sections.get("Required Sections")
    required_checks_block = sections.get("Required Checks")
    if required_sections_block is None:
        report("EXPECTED_REQUIRED_SECTIONS_MISSING", path.relative_to(ROOT), failures)
        return
    if required_checks_block is None:
        report("EXPECTED_REQUIRED_CHECKS_MISSING", path.relative_to(ROOT), failures)
        return
    required_sections = numbered_items(required_sections_block, path, failures)
    required_checks = top_level_bullets(required_checks_block)
    if not required_checks:
        report("EXPECTED_REQUIRED_CHECKS_EMPTY", path.relative_to(ROOT), failures)

    mode_match = re.search(r"^Base Mode:\s*(.+?)\s*$", text, re.MULTILINE)
    if not mode_match:
        report("EXPECTED_BASE_MODE_MISSING", path.relative_to(ROOT), failures)
    elif mode_match.group(1).strip() != fixture["base_mode"]:
        report(
            "EXPECTED_MODE_MISMATCH",
            f"{fixture['id']}: {mode_match.group(1).strip()} != {fixture['base_mode']}",
            failures,
        )

    modifiers = parse_modifiers(text, path, failures)
    if modifiers is not None and modifiers != fixture["modifiers"]:
        report(
            "EXPECTED_MODIFIERS_MISMATCH",
            f"{fixture['id']}: {modifiers} != {fixture['modifiers']}",
            failures,
        )

    if required_sections:
        if required_sections[0] != "Auto-Skeleton":
            report("EXPECTED_AUTO_SKELETON_NOT_FIRST", fixture["id"], failures)
        if required_sections[-1] != "Next Step":
            report("EXPECTED_NEXT_STEP_NOT_LAST", fixture["id"], failures)
        if required_sections != fixture["required_sections"]:
            report(
                "EXPECTED_SECTION_AUTHORITY_MISMATCH",
                (
                    f"{fixture['id']}: expected={required_sections}, "
                    f"manifest={fixture['required_sections']}"
                ),
                failures,
            )

    if fixture["approval_required"] and "Approval Gate" not in required_sections:
        report("EXPECTED_APPROVAL_GATE_MISSING", fixture["id"], failures)
    if fixture["loop_required"]:
        joined = "\n".join(required_sections + required_checks)
        for term in LOOP_TERMS:
            if term not in joined:
                report(
                    "EXPECTED_LOOP_DECLARATION_MISSING",
                    f"{fixture['id']}: {term}",
                    failures,
                )
    if fixture["subagent_required"]:
        joined = "\n".join(required_checks_block)
        for field in SUBAGENT_FIELDS:
            if field not in joined:
                report(
                    "EXPECTED_SUBAGENT_FIELD_MISSING",
                    f"{fixture['id']}: {field}",
                    failures,
                )
        if "recursion_lock" in joined and "true" not in joined:
            report("EXPECTED_RECURSION_LOCK_NOT_TRUE", fixture["id"], failures)


def main():
    failures = []
    try:
        config = load_release_config(ROOT)
    except ReleaseConfigError as exc:
        report(exc.code, str(exc), failures)
        return 1
    configure_paths(config)
    fixtures = load_manifest(failures)
    if fixtures is None:
        return 1
    for fixture in fixtures:
        validate_fixture(fixture, failures)
    if failures:
        print(f"Expected-output metadata validation failed: {len(failures)} issue(s).")
        return 1
    print(f"Expected-output metadata validation passed: {len(fixtures)} declarations.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
