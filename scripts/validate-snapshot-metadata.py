#!/usr/bin/env python3
"""Validate snapshot protocol metadata, not generated assistant output."""

import json
import re
import sys
from pathlib import Path

from lib.release_config import ReleaseConfigError, load_release_config

ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT: Path
MANIFEST: Path
SNAPSHOT_README: Path

PLACEHOLDERS = ("...", "[placeholder]", "TBD", "TODO")
REQUIRED_HEADINGS = (
    "Expected Base Mode",
    "Expected Modifiers",
    "Required Sections",
    "Required Fields",
    "Required Checks",
    "Approval Requirements",
    "Forbidden Patterns",
    "Reviewer Notes",
)
LOOP_FIELDS = (
    "loop_objective",
    "loop_type",
    "iteration_unit",
    "observation_method",
    "adjustment_strategy",
    "validation_method",
    "stop_conditions",
    "max_iterations",
    "escalation_triggers",
    "loop_log",
)
SUBAGENT_FIELDS = (
    "subagent_contract",
    "subagent_contract.scope_boundary",
    "subagent_contract.allowed_paths",
    "subagent_contract.allowed_tools",
    "subagent_contract.recursion_lock",
    "subagent_contract.evidence_required",
)


def configure_paths(config) -> None:
    global TEST_ROOT, MANIFEST, SNAPSHOT_README
    TEST_ROOT = config.path("canonical_skill_path") / "tests"
    MANIFEST = TEST_ROOT / "fixture-manifest.json"
    SNAPSHOT_README = TEST_ROOT / "snapshots" / "README.md"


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
                    "SNAPSHOT_DUPLICATE_SECTION",
                    f"{path.relative_to(ROOT)}: {current}",
                    failures,
                )
                sections[current] = None
            else:
                sections[current] = []
        elif current is not None and sections[current] is not None:
            sections[current].append(line)
    return sections


def nonempty_lines(sections, heading):
    block = sections.get(heading)
    if block is None:
        return None
    lines = [line.strip() for line in block if line.strip()]
    return lines or None


def bullet_items(lines, path, heading, failures):
    items = []
    for line in lines:
        match = re.match(r"^-\s+(.+?)\s*$", line)
        if not match:
            report(
                "SNAPSHOT_LIST_INVALID",
                f"{path.relative_to(ROOT)}: {heading}: {line}",
                failures,
            )
            continue
        items.append(match.group(1))
    return items


def validate_fixture(fixture, failures):
    path = ROOT / fixture["snapshot"]
    if not path.is_file():
        report("SNAPSHOT_MISSING", fixture["snapshot"], failures)
        return
    text = path.read_text(encoding="utf-8")
    if not text.strip():
        report("SNAPSHOT_EMPTY", fixture["snapshot"], failures)
        return
    if not re.search(r"^# Snapshot:\s+\S", text, re.MULTILINE):
        report("SNAPSHOT_TITLE_INVALID", path.relative_to(ROOT), failures)
    for placeholder in PLACEHOLDERS:
        if placeholder in text:
            report(
                "SNAPSHOT_PLACEHOLDER",
                f"{path.relative_to(ROOT)}: {placeholder}",
                failures,
            )

    sections = split_sections(text, path, failures)
    parsed = {}
    for heading in REQUIRED_HEADINGS:
        lines = nonempty_lines(sections, heading)
        if lines is None:
            report(
                "SNAPSHOT_SECTION_MISSING",
                f"{path.relative_to(ROOT)}: {heading}",
                failures,
            )
        parsed[heading] = lines
    if any(parsed[heading] is None for heading in REQUIRED_HEADINGS):
        return

    mode_lines = parsed["Expected Base Mode"]
    if len(mode_lines) != 1:
        report("SNAPSHOT_BASE_MODE_INVALID", path.relative_to(ROOT), failures)
    elif mode_lines[0] != fixture["base_mode"]:
        report(
            "SNAPSHOT_MODE_MISMATCH",
            f"{fixture['id']}: {mode_lines[0]} != {fixture['base_mode']}",
            failures,
        )

    modifier_lines = parsed["Expected Modifiers"]
    if modifier_lines == ["[]"]:
        modifiers = []
    else:
        modifiers = bullet_items(
            modifier_lines, path, "Expected Modifiers", failures
        )
    if modifiers != fixture["modifiers"]:
        report(
            "SNAPSHOT_MODIFIERS_MISMATCH",
            f"{fixture['id']}: {modifiers} != {fixture['modifiers']}",
            failures,
        )

    required_sections = bullet_items(
        parsed["Required Sections"], path, "Required Sections", failures
    )
    required_fields = bullet_items(
        parsed["Required Fields"], path, "Required Fields", failures
    )
    required_checks = bullet_items(
        parsed["Required Checks"], path, "Required Checks", failures
    )
    bullet_items(parsed["Forbidden Patterns"], path, "Forbidden Patterns", failures)

    if required_sections:
        if required_sections[0] != "Auto-Skeleton":
            report("SNAPSHOT_AUTO_SKELETON_NOT_FIRST", fixture["id"], failures)
        if required_sections[-1] != "Next Step":
            report("SNAPSHOT_NEXT_STEP_NOT_LAST", fixture["id"], failures)
        if required_sections != fixture["required_sections"]:
            report(
                "SNAPSHOT_SECTION_AUTHORITY_MISMATCH",
                (
                    f"{fixture['id']}: snapshot={required_sections}, "
                    f"manifest={fixture['required_sections']}"
                ),
                failures,
            )
    if not required_fields:
        report("SNAPSHOT_REQUIRED_FIELDS_EMPTY", fixture["id"], failures)
    if not required_checks:
        report("SNAPSHOT_REQUIRED_CHECKS_EMPTY", fixture["id"], failures)

    approval_text = "\n".join(parsed["Approval Requirements"])
    approval_required = not approval_text.lower().startswith("none")
    if approval_required != fixture["approval_required"]:
        report("SNAPSHOT_APPROVAL_MISMATCH", fixture["id"], failures)
    if fixture["approval_required"]:
        for item in ("Approval Gate",):
            if item not in required_sections:
                report("SNAPSHOT_APPROVAL_SECTION_MISSING", fixture["id"], failures)
        if "approval_gate" not in required_fields:
            report("SNAPSHOT_APPROVAL_FIELD_MISSING", fixture["id"], failures)

    if fixture["loop_required"]:
        for field in LOOP_FIELDS:
            if field not in required_fields:
                report(
                    "SNAPSHOT_LOOP_FIELD_MISSING",
                    f"{fixture['id']}: {field}",
                    failures,
                )
    if fixture["subagent_required"]:
        for field in SUBAGENT_FIELDS:
            if field not in required_fields:
                report(
                    "SNAPSHOT_SUBAGENT_FIELD_MISSING",
                    f"{fixture['id']}: {field}",
                    failures,
                )


def main():
    failures = []
    try:
        config = load_release_config(ROOT)
    except ReleaseConfigError as exc:
        report(exc.code, str(exc), failures)
        return 1
    configure_paths(config)
    if not SNAPSHOT_README.is_file() or not SNAPSHOT_README.read_text(
        encoding="utf-8"
    ).strip():
        report("SNAPSHOT_POLICY_MISSING", SNAPSHOT_README.relative_to(ROOT), failures)

    fixtures = load_manifest(failures)
    if fixtures is None:
        return 1
    for fixture in fixtures:
        validate_fixture(fixture, failures)
    if failures:
        print(f"Snapshot metadata validation failed: {len(failures)} issue(s).")
        return 1
    print(f"Snapshot metadata validation passed: {len(fixtures)} snapshots.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
