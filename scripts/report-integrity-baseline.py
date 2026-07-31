#!/usr/bin/env python3
"""Verify mutation registration and emit the immutable v0.5.0 baseline."""

from __future__ import annotations

import argparse
import json
import sys
import unittest
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
if str(REPOSITORY_ROOT) not in sys.path:
    sys.path.insert(0, str(REPOSITORY_ROOT))


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Report registered integrity mutation baseline evidence.",
    )
    parser.add_argument(
        "--verify-registration",
        action="store_true",
        help="verify one-to-one registry coverage of mutation test methods",
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="write the baseline report to this JSON path",
    )
    return parser.parse_args()


def _iter_cases(suite: unittest.TestSuite) -> list[unittest.TestCase]:
    cases: list[unittest.TestCase] = []
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            cases.extend(_iter_cases(item))
        else:
            cases.append(item)
    return cases


def _registration_errors(
    registry: dict[str, Any],
    test_module: Any,
) -> list[str]:
    registered_by_test = {
        mutation["test"]: mutation["id"]
        for mutation in registry["mutations"]
    }
    suite = unittest.defaultTestLoader.loadTestsFromModule(test_module)
    discovered: dict[str, str] = {}
    errors: list[str] = []

    for case in _iter_cases(suite):
        method_name = case._testMethodName
        short_name = f"{case.__class__.__name__}.{method_name}"
        method = getattr(case, method_name)
        mutation_id = getattr(method, "_integrity_mutation_id", None)
        if mutation_id is None:
            errors.append(f"unregistered mutation test method: {short_name}")
            continue
        if mutation_id in discovered.values():
            errors.append(f"mutation id registered more than once: {mutation_id}")
        discovered[short_name] = mutation_id

    for test_name, mutation_id in sorted(registered_by_test.items()):
        found_id = discovered.get(test_name)
        if found_id is None:
            errors.append(f"registered test was not discovered: {test_name}")
        elif found_id != mutation_id:
            errors.append(
                f"{test_name} declares {found_id}, registry declares {mutation_id}"
            )
    for test_name in sorted(set(discovered) - set(registered_by_test)):
        errors.append(f"discovered test is absent from registry: {test_name}")
    return errors


def _build_report(registry: dict[str, Any]) -> dict[str, Any]:
    mutations = []
    expected_counts = {"false_negative": 0, "rejected": 0}
    for mutation in registry["mutations"]:
        expected_counts[mutation["expected"]] += 1
        item = {
            "id": mutation["id"],
            "test": mutation["test"],
            "owner": mutation["owner"],
            "baseline_expected": mutation["baseline_expected"],
            "current_expected": mutation["expected"],
            "baseline_evidence": mutation["baseline_evidence"],
        }
        if "diagnostic" in mutation:
            item["diagnostic"] = mutation["diagnostic"]
        if "diagnostics" in mutation:
            item["diagnostics"] = mutation["diagnostics"]
        mutations.append(item)

    return {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "baseline": registry["baseline"],
        "summary": {
            "registered": len(mutations),
            "baseline_false_negatives": len(mutations),
            "current_false_negatives": expected_counts["false_negative"],
            "current_rejected": expected_counts["rejected"],
        },
        "mutations": mutations,
    }


def main() -> int:
    args = _parse_args()
    try:
        from tests.integrity import test_integrity_mutations
        from tests.integrity.helpers import load_registry

        registry = load_registry(REPOSITORY_ROOT)
    except (ImportError, ValueError) as exc:
        print(f"FAIL [MUTATION_REGISTRY_INVALID] {exc}", file=sys.stderr)
        return 1

    errors = _registration_errors(registry, test_integrity_mutations)
    if errors:
        for error in errors:
            print(f"FAIL [MUTATION_REGISTRATION] {error}", file=sys.stderr)
        return 1

    if args.verify_registration:
        print(
            "Integrity mutation registration valid: "
            f"{len(registry['mutations'])} mutation(s)."
        )

    report = _build_report(registry)
    if args.output is not None:
        try:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(
                json.dumps(report, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
        except OSError as exc:
            print(
                f"FAIL [BASELINE_WRITE_FAILED] {args.output}: {exc}",
                file=sys.stderr,
            )
            return 1
        print(f"Integrity baseline report written: {args.output}")
    elif not args.verify_registration:
        print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
