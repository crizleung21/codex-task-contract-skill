#!/usr/bin/env python3
"""Meta-validate Draft 2020-12 schemas and run an explicit case oracle."""

import json
import sys
from pathlib import Path

from lib.release_config import ReleaseConfigError, load_release_config

try:
    from jsonschema import Draft202012Validator
    from jsonschema.exceptions import SchemaError
except ImportError:
    Draft202012Validator = None
    SchemaError = Exception

ROOT = Path(__file__).resolve().parents[1]
SCHEMA_DIR = ROOT / "schemas"
CASES_FILE = ROOT / "tests" / "schema" / "cases.json"
VALID_DIR = ROOT / "tests" / "schema" / "valid"
INVALID_DIR = ROOT / "tests" / "schema" / "invalid"

REQUIRED_SCHEMAS = {
    "task-contract.schema.json",
    "loop-contract.schema.json",
    "expected-output.schema.json",
    "release-config.schema.json",
    "plugin-local-invariants.schema.json",
    "subagent-contract.schema.json",
    "fixture-manifest.schema.json",
}
REQUIRED_TOP_LEVEL_FIELDS = {
    "$schema",
    "$id",
    "title",
    "description",
    "type",
    "additionalProperties",
    "required",
    "properties",
}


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


def json_path(parts):
    result = "$"
    for part in parts:
        if isinstance(part, int):
            result += f"[{part}]"
        elif str(part).isidentifier():
            result += f".{part}"
        else:
            result += f"[{json.dumps(str(part))}]"
    return result


def validate_schema_file(path, expected_schema_version, failures):
    schema = load_json(
        path,
        "SCHEMA_FILE_MISSING",
        "SCHEMA_INVALID_JSON",
        failures,
    )
    if schema is None:
        return None
    if not isinstance(schema, dict):
        report("SCHEMA_DOCUMENT_SHAPE_INVALID", path.relative_to(ROOT), failures)
        return None

    missing = sorted(REQUIRED_TOP_LEVEL_FIELDS - set(schema))
    if missing:
        report(
            "SCHEMA_TOP_LEVEL_FIELDS_MISSING",
            f"{path.relative_to(ROOT)}: {missing}",
            failures,
        )
    if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
        report("SCHEMA_DRAFT_MISMATCH", path.relative_to(ROOT), failures)
    if schema.get("type") != "object":
        report("SCHEMA_TOP_LEVEL_TYPE_INVALID", path.relative_to(ROOT), failures)
    if not isinstance(schema.get("required"), list) or not schema.get("required"):
        report("SCHEMA_REQUIRED_EMPTY", path.relative_to(ROOT), failures)
    schema_id = schema.get("$id")
    if (
        not isinstance(schema_id, str)
        or "codex-task-contract-skill/schemas/" not in schema_id
    ):
        report("SCHEMA_ID_INVALID", path.relative_to(ROOT), failures)
    if "additionalProperties" not in schema:
        report("SCHEMA_ADDITIONAL_PROPERTIES_UNDECLARED", path.relative_to(ROOT), failures)

    properties = schema.get("properties")
    version_property = (
        properties.get("schema_version", {}) if isinstance(properties, dict) else {}
    )
    if version_property.get("default") != expected_schema_version:
        report(
            "SCHEMA_VERSION_DEFAULT_MISMATCH",
            f"{path.relative_to(ROOT)}: {version_property.get('default')} "
            f"!= {expected_schema_version}",
            failures,
        )

    if Draft202012Validator is not None:
        try:
            Draft202012Validator.check_schema(schema)
        except SchemaError as exc:
            report(
                "SCHEMA_META_INVALID",
                f"{path.relative_to(ROOT)}: {exc.message}",
                failures,
            )
    return schema


def safe_repo_path(value, case_id, field, failures):
    if not isinstance(value, str) or not value:
        report("SCHEMA_CASE_PATH_INVALID", f"{case_id}.{field}", failures)
        return None
    path = (ROOT / value).resolve()
    try:
        path.relative_to(ROOT)
    except ValueError:
        report("SCHEMA_CASE_PATH_ESCAPE", f"{case_id}.{field}: {value}", failures)
        return None
    return path


def load_cases(failures):
    data = load_json(
        CASES_FILE,
        "SCHEMA_CASE_MANIFEST_MISSING",
        "SCHEMA_CASE_MANIFEST_INVALID_JSON",
        failures,
    )
    if data is None:
        return None
    if (
        not isinstance(data, dict)
        or set(data) != {"cases"}
        or not isinstance(data["cases"], list)
        or not data["cases"]
    ):
        report("EMPTY_SCHEMA_CASE_SET", "tests/schema/cases.json", failures)
        return None
    return data["cases"]


def validate_case_manifest(cases, failures):
    case_ids = []
    instance_paths = []
    schema_paths = []
    valid_manifest_paths = set()
    invalid_manifest_paths = set()

    for index, case in enumerate(cases):
        case_id = case.get("id", f"index-{index}") if isinstance(case, dict) else f"index-{index}"
        if not isinstance(case, dict):
            report("SCHEMA_CASE_SHAPE_INVALID", case_id, failures)
            continue
        expected_valid = case.get("expected_valid")
        required = {"id", "schema", "instance", "expected_valid"}
        if expected_valid is False:
            required.add("expected_error")
        if set(case) != required:
            report(
                "SCHEMA_CASE_SHAPE_INVALID",
                f"{case_id}: expected exactly {sorted(required)}",
                failures,
            )
            continue
        if not isinstance(case["id"], str) or not case["id"]:
            report("SCHEMA_CASE_ID_INVALID", f"index {index}", failures)
            continue
        if not isinstance(expected_valid, bool):
            report("SCHEMA_CASE_VALIDITY_INVALID", case_id, failures)
            continue

        case_ids.append(case_id)
        schema_path = safe_repo_path(case["schema"], case_id, "schema", failures)
        instance_path = safe_repo_path(case["instance"], case_id, "instance", failures)
        if schema_path:
            schema_paths.append(str(schema_path.relative_to(ROOT)))
        if instance_path:
            rel_instance = str(instance_path.relative_to(ROOT))
            instance_paths.append(rel_instance)
            expected_prefix = "tests/schema/valid/" if expected_valid else "tests/schema/invalid/"
            if not rel_instance.startswith(expected_prefix):
                report(
                    "SCHEMA_CASE_DIRECTORY_MISMATCH",
                    f"{case_id}: {rel_instance}",
                    failures,
                )
            if expected_valid:
                valid_manifest_paths.add(rel_instance)
            else:
                invalid_manifest_paths.add(rel_instance)

        if expected_valid is False:
            oracle = case["expected_error"]
            required_oracle = {"validator", "instance_path", "diagnostic_code"}
            if not isinstance(oracle, dict) or set(oracle) != required_oracle:
                report("SCHEMA_CASE_ORACLE_INVALID", case_id, failures)
            elif any(not isinstance(oracle[key], str) or not oracle[key] for key in required_oracle):
                report("SCHEMA_CASE_ORACLE_INVALID", case_id, failures)

    if len(case_ids) != len(set(case_ids)):
        report("DUPLICATE_SCHEMA_CASE_ID", case_ids, failures)
    if len(instance_paths) != len(set(instance_paths)):
        report("DUPLICATE_SCHEMA_INSTANCE_PATH", instance_paths, failures)

    actual_valid = {
        str(path.relative_to(ROOT))
        for path in VALID_DIR.glob("*.json")
        if path.is_file()
    } if VALID_DIR.is_dir() else set()
    actual_invalid = {
        str(path.relative_to(ROOT))
        for path in INVALID_DIR.glob("*.json")
        if path.is_file()
    } if INVALID_DIR.is_dir() else set()
    if not actual_valid:
        report("EMPTY_VALID_SCHEMA_CORPUS", VALID_DIR.relative_to(ROOT), failures)
    if not actual_invalid:
        report("EMPTY_INVALID_SCHEMA_CORPUS", INVALID_DIR.relative_to(ROOT), failures)
    if actual_valid != valid_manifest_paths:
        report(
            "SCHEMA_VALID_CASE_BIJECTION_MISMATCH",
            f"unlisted={sorted(actual_valid - valid_manifest_paths)}, "
            f"missing={sorted(valid_manifest_paths - actual_valid)}",
            failures,
        )
    if actual_invalid != invalid_manifest_paths:
        report(
            "SCHEMA_INVALID_CASE_BIJECTION_MISMATCH",
            f"unlisted={sorted(actual_invalid - invalid_manifest_paths)}, "
            f"missing={sorted(invalid_manifest_paths - actual_invalid)}",
            failures,
        )

    required_paths = {f"schemas/{name}" for name in REQUIRED_SCHEMAS}
    uncovered = sorted(required_paths - set(schema_paths))
    if uncovered:
        report("SCHEMA_CASE_COVERAGE_MISSING", uncovered, failures)


def run_case(case, schemas, failures):
    required = {"id", "schema", "instance", "expected_valid"}
    if case.get("expected_valid") is False:
        required.add("expected_error")
    if set(case) != required:
        return
    if not isinstance(case.get("id"), str) or not isinstance(
        case.get("expected_valid"), bool
    ):
        return
    if case["expected_valid"] is False:
        oracle = case.get("expected_error")
        required_oracle = {"validator", "instance_path", "diagnostic_code"}
        if not isinstance(oracle, dict) or set(oracle) != required_oracle:
            return

    case_id = case["id"]
    schema_path = safe_repo_path(case["schema"], case_id, "schema", failures)
    instance_path = safe_repo_path(case["instance"], case_id, "instance", failures)
    if schema_path is None or instance_path is None:
        return
    if not schema_path.is_file():
        report("SCHEMA_CASE_SCHEMA_MISSING", case["schema"], failures)
        return
    instance = load_json(
        instance_path,
        "SCHEMA_CASE_INSTANCE_MISSING",
        "SCHEMA_CASE_INSTANCE_INVALID_JSON",
        failures,
    )
    if instance is None:
        return
    schema = schemas.get(schema_path.name)
    if schema is None:
        report("SCHEMA_CASE_SCHEMA_UNVALIDATED", case["schema"], failures)
        return

    errors = sorted(
        Draft202012Validator(schema).iter_errors(instance),
        key=lambda item: (json_path(item.absolute_path), item.validator or ""),
    )
    if case["expected_valid"]:
        if errors:
            first = errors[0]
            report(
                "SCHEMA_VALID_CASE_REJECTED",
                f"{case_id}: validator={first.validator}, "
                f"path={json_path(first.absolute_path)}, message={first.message}",
                failures,
            )
        return

    oracle = case["expected_error"]
    if not errors:
        report(
            oracle["diagnostic_code"],
            f"{case_id}: invalid instance unexpectedly passed",
            failures,
        )
        return
    matched = any(
        error.validator == oracle["validator"]
        and json_path(error.absolute_path) == oracle["instance_path"]
        for error in errors
    )
    if not matched:
        observed = [
            {
                "validator": error.validator,
                "instance_path": json_path(error.absolute_path),
            }
            for error in errors
        ]
        report(
            "SCHEMA_INVALID_CASE_ORACLE_MISMATCH",
            f"{case_id}: expected={oracle}, observed={observed}",
            failures,
        )


def main():
    failures = []
    if Draft202012Validator is None:
        report(
            "SCHEMA_DEPENDENCY_MISSING",
            "install the locked jsonschema validation dependencies",
            failures,
        )
        return 1

    try:
        config = load_release_config(ROOT)
    except ReleaseConfigError as exc:
        report(exc.code, str(exc), failures)
        return 1
    expected_schema_version = config["schema_version"]

    actual_schemas = {
        path.name for path in SCHEMA_DIR.glob("*.schema.json") if path.is_file()
    } if SCHEMA_DIR.is_dir() else set()
    if actual_schemas != REQUIRED_SCHEMAS:
        report(
            "SCHEMA_INVENTORY_MISMATCH",
            f"missing={sorted(REQUIRED_SCHEMAS - actual_schemas)}, "
            f"unlisted={sorted(actual_schemas - REQUIRED_SCHEMAS)}",
            failures,
        )

    schemas = {}
    for filename in sorted(REQUIRED_SCHEMAS):
        path = SCHEMA_DIR / filename
        schema = validate_schema_file(path, expected_schema_version, failures)
        if schema is not None:
            schemas[filename] = schema

    cases = load_cases(failures)
    if cases is not None:
        validate_case_manifest(cases, failures)
        for case in cases:
            if isinstance(case, dict) and isinstance(case.get("expected_valid"), bool):
                run_case(case, schemas, failures)

    if failures:
        print(f"Schema validation failed: {len(failures)} issue(s).")
        return 1
    print(
        f"Schema validation passed: {len(schemas)} schemas, "
        f"{len(cases) if cases else 0} cases."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
