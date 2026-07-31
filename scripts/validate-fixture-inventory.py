#!/usr/bin/env python3
import json
import re
import sys
from pathlib import Path

from lib.release_config import ReleaseConfigError, load_release_config

ROOT = Path(__file__).resolve().parents[1]
TEST_ROOT: Path
MANIFEST: Path
MATRIX: Path
FIXTURE_DIR: Path
EXPECTED_DIR: Path
SNAPSHOT_DIR: Path

BASE_MODES = {"Compact Contract", "Full Contract", "Loop Contract Mode"}
MODIFIERS = {"approval_gate", "subagent_delegation"}
RISK_CLASSES = {"low", "medium", "high", "destructive"}


def configure_paths(config) -> None:
    global TEST_ROOT, MANIFEST, MATRIX, FIXTURE_DIR, EXPECTED_DIR, SNAPSHOT_DIR
    TEST_ROOT = config.path("canonical_skill_path") / "tests"
    MANIFEST = TEST_ROOT / "fixture-manifest.json"
    MATRIX = TEST_ROOT / "FIXTURE_MATRIX.md"
    FIXTURE_DIR = TEST_ROOT / "fixtures"
    EXPECTED_DIR = TEST_ROOT / "expected"
    SNAPSHOT_DIR = TEST_ROOT / "snapshots"


def report(code, message, failures):
    failures.append(code)
    print(f"ERROR {code}: {message}")


def load_json(path, missing_code, invalid_code, failures):
    if not path.is_file():
        report(missing_code, path.relative_to(ROOT), failures)
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        report(invalid_code, f"{path.relative_to(ROOT)}: {exc}", failures)
        return None


def markdown_sections(text):
    sections = {}
    current = None
    for line in text.splitlines():
        match = re.match(r"^## (.+?)\s*$", line)
        if match:
            current = match.group(1)
            if current in sections:
                sections[current] = None
            else:
                sections[current] = []
        elif current is not None and sections[current] is not None:
            sections[current].append(line)
    return sections


def nonempty_block(sections, heading):
    block = sections.get(heading)
    if block is None:
        return None
    if not any(line.strip() for line in block):
        return None
    return block


def parse_expected(path, failures):
    text = path.read_text(encoding="utf-8")
    sections = markdown_sections(text)
    required_sections = nonempty_block(sections, "Required Sections")
    required_checks = nonempty_block(sections, "Required Checks")
    if required_sections is None:
        report("EXPECTED_REQUIRED_SECTIONS_MISSING", path.relative_to(ROOT), failures)
        return None
    if required_checks is None:
        report("EXPECTED_REQUIRED_CHECKS_MISSING", path.relative_to(ROOT), failures)
        return None

    mode_match = re.search(r"^Base Mode:\s*(.+?)\s*$", text, re.MULTILINE)
    if not mode_match:
        report("EXPECTED_BASE_MODE_MISSING", path.relative_to(ROOT), failures)
        return None

    modifiers_match = re.search(
        r"^Modifiers:\s*(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    if not modifiers_match:
        report("EXPECTED_MODIFIERS_MISSING", path.relative_to(ROOT), failures)
        return None
    modifiers_block = modifiers_match.group(1).strip()
    if modifiers_block == "[]":
        modifiers = []
    else:
        modifiers = [
            match.group(1)
            for line in modifiers_block.splitlines()
            if (match := re.match(r"^\s*-\s+([a-z_]+)\s*$", line))
        ]
        if not modifiers:
            report("EXPECTED_MODIFIERS_INVALID", path.relative_to(ROOT), failures)
            return None

    ordered = []
    numbers = []
    for line in required_sections:
        match = re.match(r"^\s*(\d+)\.\s+(.+?)\s*$", line)
        if match:
            numbers.append(int(match.group(1)))
            ordered.append(match.group(2))
    if not ordered or numbers != list(range(1, len(numbers) + 1)):
        report("EXPECTED_SECTION_ORDER_INVALID", path.relative_to(ROOT), failures)
        return None

    checks = [line[2:].strip() for line in required_checks if line.startswith("- ")]
    if not checks:
        report("EXPECTED_REQUIRED_CHECKS_EMPTY", path.relative_to(ROOT), failures)
        return None

    return {
        "base_mode": mode_match.group(1).strip(),
        "modifiers": modifiers,
        "required_sections": ordered,
        "required_checks": checks,
    }


def parse_snapshot(path, failures):
    text = path.read_text(encoding="utf-8")
    sections = markdown_sections(text)
    required = [
        "Expected Base Mode",
        "Expected Modifiers",
        "Required Sections",
        "Required Fields",
        "Required Checks",
        "Approval Requirements",
        "Forbidden Patterns",
        "Reviewer Notes",
    ]
    for heading in required:
        if nonempty_block(sections, heading) is None:
            report("SNAPSHOT_SECTION_MISSING", f"{path.relative_to(ROOT)}: {heading}", failures)
            return None

    mode_lines = [
        line.strip()
        for line in sections["Expected Base Mode"]
        if line.strip()
    ]
    if len(mode_lines) != 1:
        report("SNAPSHOT_BASE_MODE_INVALID", path.relative_to(ROOT), failures)
        return None

    modifier_lines = [
        line.strip()
        for line in sections["Expected Modifiers"]
        if line.strip()
    ]
    if modifier_lines == ["[]"]:
        modifiers = []
    else:
        modifiers = []
        for line in modifier_lines:
            match = re.match(r"^-\s+([a-z_]+)\s*$", line)
            if not match:
                report("SNAPSHOT_MODIFIERS_INVALID", path.relative_to(ROOT), failures)
                return None
            modifiers.append(match.group(1))

    ordered = []
    for line in sections["Required Sections"]:
        match = re.match(r"^-\s+(.+?)\s*$", line)
        if match:
            ordered.append(match.group(1))
    if not ordered:
        report("SNAPSHOT_REQUIRED_SECTIONS_EMPTY", path.relative_to(ROOT), failures)
        return None

    approval_text = "\n".join(sections["Approval Requirements"]).strip()
    approval_required = not approval_text.lower().startswith("none")
    return {
        "base_mode": mode_lines[0],
        "modifiers": modifiers,
        "required_sections": ordered,
        "approval_required": approval_required,
    }


def actual_paths(directory, pattern):
    if not directory.is_dir():
        return set()
    return {
        str(path.relative_to(ROOT))
        for path in directory.glob(pattern)
        if path.is_file()
    }


def compare_set(label, manifest_paths, actual, failures):
    if manifest_paths != actual:
        missing = sorted(manifest_paths - actual)
        extra = sorted(actual - manifest_paths)
        report(
            "FIXTURE_PATH_BIJECTION_MISMATCH",
            f"{label}: missing={missing}, unlisted={extra}",
            failures,
        )


def matrix_rows(failures):
    if not MATRIX.is_file():
        report("FIXTURE_MATRIX_MISSING", MATRIX.relative_to(ROOT), failures)
        return []
    rows = []
    for line in MATRIX.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^\| `([a-z0-9-]+)` \|", line)
        if match:
            rows.append(match.group(1))
    if not rows:
        report("FIXTURE_MATRIX_EMPTY", MATRIX.relative_to(ROOT), failures)
    return rows


def main():
    failures = []
    try:
        config = load_release_config(ROOT)
    except ReleaseConfigError as exc:
        report(exc.code, str(exc), failures)
        return 1
    configure_paths(config)
    data = load_json(
        MANIFEST,
        "FIXTURE_MANIFEST_MISSING",
        "FIXTURE_MANIFEST_INVALID_JSON",
        failures,
    )
    if data is None:
        return 1
    if not isinstance(data, dict) or set(data) != {"schema_version", "fixtures"}:
        report(
            "FIXTURE_MANIFEST_SHAPE_INVALID",
            "top-level keys must be schema_version and fixtures",
            failures,
        )
        return 1
    if data["schema_version"] != config["schema_version"]:
        report(
            "FIXTURE_MANIFEST_SCHEMA_VERSION_MISMATCH",
            f"{data['schema_version']!r} != {config['schema_version']!r}",
            failures,
        )

    fixtures = data.get("fixtures")
    if not isinstance(fixtures, list) or not fixtures:
        report("EMPTY_FIXTURE_SET", "fixture-manifest.json contains no fixtures", failures)
        return 1

    ids = []
    path_values = []
    manifest_prompt_paths = set()
    manifest_expected_paths = set()
    manifest_snapshot_paths = set()

    required_keys = {
        "id",
        "prompt",
        "expected_output",
        "snapshot",
        "base_mode",
        "modifiers",
        "required_sections",
        "risk_class",
        "approval_required",
        "loop_required",
        "subagent_required",
    }
    canonical_prefix = config["canonical_skill_path"].rstrip("/")
    for index, fixture in enumerate(fixtures):
        if not isinstance(fixture, dict) or set(fixture) != required_keys:
            report(
                "FIXTURE_MANIFEST_ENTRY_SHAPE",
                f"fixtures[{index}] must contain exactly {sorted(required_keys)}",
                failures,
            )
            continue
        fixture_id = fixture["id"]
        if (
            not isinstance(fixture_id, str)
            or not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", fixture_id)
        ):
            report("FIXTURE_ID_INVALID", f"fixtures[{index}].id", failures)
            continue
        path_fields = ("prompt", "expected_output", "snapshot")
        if any(
            not isinstance(fixture[field], str) or not fixture[field]
            for field in path_fields
        ):
            report("FIXTURE_PATH_INVALID", fixture_id, failures)
            continue
        ids.append(fixture_id)
        paths = [
            fixture["prompt"],
            fixture["expected_output"],
            fixture["snapshot"],
        ]
        path_values.extend(paths)
        manifest_prompt_paths.add(paths[0])
        manifest_expected_paths.add(paths[1])
        manifest_snapshot_paths.add(paths[2])

        if (
            not isinstance(fixture["base_mode"], str)
            or fixture["base_mode"] not in BASE_MODES
        ):
            report("FIXTURE_BASE_MODE_INVALID", fixture_id, failures)
        modifiers_valid = not (
            not isinstance(fixture["modifiers"], list)
            or any(
                not isinstance(modifier, str)
                for modifier in fixture["modifiers"]
            )
            or len(set(fixture["modifiers"])) != len(fixture["modifiers"])
            or not set(fixture["modifiers"]).issubset(MODIFIERS)
        )
        if not modifiers_valid:
            report("FIXTURE_MODIFIERS_INVALID", fixture_id, failures)
        required_sections = fixture["required_sections"]
        required_sections_valid = (
            isinstance(required_sections, list)
            and bool(required_sections)
            and all(
                isinstance(section, str) and bool(section.strip())
                for section in required_sections
            )
            and len(set(required_sections)) == len(required_sections)
        )
        if not required_sections_valid:
            report("FIXTURE_REQUIRED_SECTIONS_INVALID", fixture_id, failures)
        else:
            if required_sections[0] != "Auto-Skeleton":
                report("FIXTURE_AUTO_SKELETON_NOT_FIRST", fixture_id, failures)
            if required_sections[-1] != "Next Step":
                report("FIXTURE_NEXT_STEP_NOT_LAST", fixture_id, failures)
        if (
            not isinstance(fixture["risk_class"], str)
            or fixture["risk_class"] not in RISK_CLASSES
        ):
            report("FIXTURE_RISK_CLASS_INVALID", fixture_id, failures)
        for field in ("approval_required", "loop_required", "subagent_required"):
            if not isinstance(fixture[field], bool):
                report("FIXTURE_BOOLEAN_INVALID", f"{fixture_id}.{field}", failures)

        expected_paths = {
            "prompt": f"{canonical_prefix}/tests/fixtures/{fixture_id}.md",
            "expected_output": (
                f"{canonical_prefix}/tests/expected/{fixture_id}.expected.md"
            ),
            "snapshot": (
                f"{canonical_prefix}/tests/snapshots/{fixture_id}.snapshot.md"
            ),
        }
        for field, expected_path in expected_paths.items():
            if fixture[field] != expected_path:
                report(
                    "FIXTURE_STEM_MISMATCH",
                    f"{fixture_id}.{field}: {fixture[field]} != {expected_path}",
                    failures,
                )

        if modifiers_valid and fixture["approval_required"] != (
            "approval_gate" in fixture["modifiers"]
        ):
            report("FIXTURE_APPROVAL_MODIFIER_MISMATCH", fixture_id, failures)
        if required_sections_valid and fixture["approval_required"] != (
            "Approval Gate" in required_sections
        ):
            report("FIXTURE_APPROVAL_SECTION_MISMATCH", fixture_id, failures)
        if fixture["loop_required"] != (
            fixture["base_mode"] == "Loop Contract Mode"
        ):
            report("FIXTURE_LOOP_MODE_MISMATCH", fixture_id, failures)
        if modifiers_valid and fixture["subagent_required"] != (
            "subagent_delegation" in fixture["modifiers"]
        ):
            report("FIXTURE_SUBAGENT_MODIFIER_MISMATCH", fixture_id, failures)
        if required_sections_valid and fixture["subagent_required"] != (
            "Subagent Contract" in required_sections
        ):
            report("FIXTURE_SUBAGENT_SECTION_MISMATCH", fixture_id, failures)

        for rel_path in paths:
            path = ROOT / rel_path
            if not path.is_file():
                report("FIXTURE_ARTIFACT_MISSING", rel_path, failures)
            elif not path.read_text(encoding="utf-8").strip():
                report("FIXTURE_ARTIFACT_EMPTY", rel_path, failures)

        expected_path = ROOT / fixture["expected_output"]
        snapshot_path = ROOT / fixture["snapshot"]
        if expected_path.is_file() and snapshot_path.is_file():
            expected = parse_expected(expected_path, failures)
            snapshot = parse_snapshot(snapshot_path, failures)
            if expected and snapshot:
                if expected["base_mode"] != fixture["base_mode"]:
                    report("EXPECTED_MODE_MISMATCH", fixture_id, failures)
                if snapshot["base_mode"] != fixture["base_mode"]:
                    report("SNAPSHOT_MODE_MISMATCH", fixture_id, failures)
                if expected["modifiers"] != fixture["modifiers"]:
                    report("EXPECTED_MODIFIERS_MISMATCH", fixture_id, failures)
                if snapshot["modifiers"] != fixture["modifiers"]:
                    report("SNAPSHOT_MODIFIERS_MISMATCH", fixture_id, failures)
                if snapshot["approval_required"] != fixture["approval_required"]:
                    report("SNAPSHOT_APPROVAL_MISMATCH", fixture_id, failures)

                if required_sections_valid:
                    if expected["required_sections"] != required_sections:
                        report(
                            "EXPECTED_SECTION_AUTHORITY_MISMATCH",
                            (
                                f"{fixture_id}: "
                                f"expected={expected['required_sections']}, "
                                f"manifest={required_sections}"
                            ),
                            failures,
                        )
                    if snapshot["required_sections"] != required_sections:
                        report(
                            "SNAPSHOT_SECTION_AUTHORITY_MISMATCH",
                            (
                                f"{fixture_id}: "
                                f"snapshot={snapshot['required_sections']}, "
                                f"manifest={required_sections}"
                            ),
                            failures,
                        )

                expected_sections = expected["required_sections"]
                snapshot_sections = snapshot["required_sections"]
                if set(expected_sections) != set(snapshot_sections):
                    report(
                        "SECTION_SET_MISMATCH",
                        (
                            f"{fixture_id}: "
                            f"missing_from_snapshot="
                            f"{sorted(set(expected_sections) - set(snapshot_sections))}, "
                            f"extra_in_snapshot="
                            f"{sorted(set(snapshot_sections) - set(expected_sections))}"
                        ),
                        failures,
                    )
                elif expected_sections != snapshot_sections:
                    report(
                        "SECTION_ORDER_MISMATCH",
                        (
                            f"{fixture_id}: "
                            f"expected={expected_sections}, "
                            f"snapshot={snapshot_sections}"
                        ),
                        failures,
                    )

    if len(set(ids)) != len(ids):
        report("DUPLICATE_FIXTURE_ID", ids, failures)
    if len(set(path_values)) != len(path_values):
        report("DUPLICATE_FIXTURE_PATH", path_values, failures)

    compare_set(
        "prompts",
        manifest_prompt_paths,
        actual_paths(FIXTURE_DIR, "*.md"),
        failures,
    )
    compare_set(
        "expected outputs",
        manifest_expected_paths,
        actual_paths(EXPECTED_DIR, "*.expected.md"),
        failures,
    )
    compare_set(
        "snapshots",
        manifest_snapshot_paths,
        actual_paths(SNAPSHOT_DIR, "*.snapshot.md"),
        failures,
    )

    rows = matrix_rows(failures)
    if rows != ids:
        report(
            "FIXTURE_MATRIX_BIJECTION_MISMATCH",
            f"manifest={ids}, matrix={rows}",
            failures,
        )

    if failures:
        print(f"Fixture inventory validation failed: {len(failures)} issue(s).")
        return 1
    print(f"Fixture inventory validation passed: {len(fixtures)} fixtures.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
