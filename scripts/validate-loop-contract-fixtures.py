#!/usr/bin/env python3
"""Validate structured Loop Contract expected-output declarations."""

import json
import re
import sys
from pathlib import Path

from lib.release_config import ReleaseConfigError, load_release_config

ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT: Path
MANIFEST: Path

REQUIRED_SECTIONS = (
    "Auto-Skeleton",
    "Loop Contract",
    "Loop Log",
    "Validation Method",
    "Stop Conditions",
    "Escalation Triggers",
    "Next Step",
)
REQUIRED_DECLARATIONS = (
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
REQUIRED_LOG_COLUMNS = (
    "Iteration",
    "Action",
    "Observation",
    "Adjustment",
    "Validation",
    "Status",
)
FORBIDDEN_PATTERNS = (
    "repeat until done",
    "keep going forever",
    "unlimited iterations",
    "no stop condition",
    "continue without approval",
    "background execution",
)
PLACEHOLDERS = ("...", "[placeholder]", "TBD", "TODO")


def configure_paths(config) -> None:
    global TEST_ROOT, MANIFEST
    TEST_ROOT = config.path("canonical_skill_path") / "tests"
    MANIFEST = TEST_ROOT / "fixture-manifest.json"


def report(code, message, failures):
    failures.append(code)
    print(f"ERROR {code}: {message}")


def load_loop_fixtures(failures):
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
    loops = [fixture for fixture in fixtures if fixture.get("loop_required") is True]
    if not loops:
        report("EMPTY_LOOP_FIXTURE_SET", "manifest declares no loop fixtures", failures)
        return None
    return loops


def sections(text, path, failures):
    result = {}
    current = None
    for line in text.splitlines():
        heading = re.match(r"^## (.+?)\s*$", line)
        if heading:
            current = heading.group(1)
            if current in result:
                report(
                    "LOOP_EXPECTED_DUPLICATE_SECTION",
                    f"{path.relative_to(ROOT)}: {current}",
                    failures,
                )
                result[current] = None
            else:
                result[current] = []
        elif current is not None and result[current] is not None:
            result[current].append(line)
    return result


def parse_numbered(block, path, failures):
    items = []
    numbers = []
    for line in block:
        if not line.strip():
            continue
        match = re.match(r"^\s*(\d+)\.\s+(.+?)\s*$", line)
        if not match:
            report(
                "LOOP_REQUIRED_SECTIONS_INVALID",
                f"{path.relative_to(ROOT)}: {line.strip()}",
                failures,
            )
            continue
        numbers.append(int(match.group(1)))
        items.append(match.group(2))
    if numbers != list(range(1, len(numbers) + 1)):
        report("LOOP_SECTION_NUMBERING_INVALID", path.relative_to(ROOT), failures)
    return items


def validate_fixture(fixture, failures):
    path = ROOT / fixture["expected_output"]
    if not path.is_file():
        report("LOOP_EXPECTED_OUTPUT_MISSING", fixture["expected_output"], failures)
        return
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        report("LOOP_EXPECTED_OUTPUT_EMPTY", fixture["expected_output"], failures)
        return
    for placeholder in PLACEHOLDERS:
        if placeholder in text:
            report(
                "LOOP_EXPECTED_PLACEHOLDER",
                f"{path.relative_to(ROOT)}: {placeholder}",
                failures,
            )
    lowered = text.lower()
    for pattern in FORBIDDEN_PATTERNS:
        if pattern in lowered:
            report(
                "LOOP_EXPECTED_FORBIDDEN_BEHAVIOR",
                f"{path.relative_to(ROOT)}: {pattern}",
                failures,
            )

    parsed = sections(text, path, failures)
    section_block = parsed.get("Required Sections")
    checks_block = parsed.get("Required Checks")
    if section_block is None:
        report("LOOP_REQUIRED_SECTIONS_MISSING", path.relative_to(ROOT), failures)
        return
    if checks_block is None or not any(line.strip() for line in checks_block):
        report("LOOP_REQUIRED_CHECKS_MISSING", path.relative_to(ROOT), failures)
        return
    required_sections = parse_numbered(section_block, path, failures)
    checks = "\n".join(line for line in checks_block if line.strip())
    declared = "\n".join(required_sections) + "\n" + checks

    for section in REQUIRED_SECTIONS:
        if section not in required_sections:
            report(
                "LOOP_REQUIRED_SECTION_MISSING",
                f"{fixture['id']}: {section}",
                failures,
            )
    for term in REQUIRED_DECLARATIONS:
        if term not in declared:
            report(
                "LOOP_DECLARATION_MISSING",
                f"{fixture['id']}: {term}",
                failures,
            )
    for column in REQUIRED_LOG_COLUMNS:
        if column not in checks:
            report(
                "LOOP_LOG_COLUMN_MISSING",
                f"{fixture['id']}: {column}",
                failures,
            )

    if fixture["approval_required"]:
        if "Approval Gate" not in required_sections:
            report("LOOP_APPROVAL_SECTION_MISSING", fixture["id"], failures)
        if not re.search(r"Max Iterations\s+is\s+1\s+before approval", checks):
            report("LOOP_HIGH_IMPACT_CAP_INVALID", fixture["id"], failures)
        if not re.search(r"Approval Gate\s+appears\s+before execution", checks):
            report("LOOP_APPROVAL_NOT_BLOCKING", fixture["id"], failures)


def main():
    failures = []
    try:
        config = load_release_config(ROOT)
    except ReleaseConfigError as exc:
        report(exc.code, str(exc), failures)
        return 1
    configure_paths(config)
    fixtures = load_loop_fixtures(failures)
    if fixtures is None:
        return 1
    for fixture in fixtures:
        validate_fixture(fixture, failures)
    if failures:
        print(f"Loop fixture validation failed: {len(failures)} issue(s).")
        return 1
    print(f"Loop fixture validation passed: {len(fixtures)} loop fixtures.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
