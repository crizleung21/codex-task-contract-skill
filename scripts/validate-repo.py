#!/usr/bin/env python3
"""Validate the v0.5.1 repository inventory and static invariants."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from lib.release_config import ReleaseConfigError, load_release_config

ROOT = Path(__file__).resolve().parents[1]

REQUIRED_FILES = (
    ".agents/plugins/marketplace.json",
    ".github/workflows/validate.yml",
    ".markdownlint-cli2.jsonc",
    "AGENTS.md",
    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "IMPLEMENTATION__PLAN.md",
    "README.md",
    "SECURITY.md",
    "config/release.json",
    "docs/behavior-contract.md",
    "docs/ci.md",
    "docs/installation.md",
    "docs/plugin-manifest.md",
    "docs/plugin-packaging.md",
    "docs/release-process.md",
    "docs/roadmap.md",
    "docs/schema-design.md",
    "docs/snapshot-testing.md",
    "docs/testing.md",
    "docs/validator-design.md",
    "package-lock.json",
    "package.json",
    "requirements-validation.in",
    "requirements-validation.lock",
    "schemas/expected-output.schema.json",
    "schemas/fixture-manifest.schema.json",
    "schemas/loop-contract.schema.json",
    "schemas/plugin-local-invariants.schema.json",
    "schemas/release-config.schema.json",
    "schemas/subagent-contract.schema.json",
    "schemas/task-contract.schema.json",
    "scripts/install-git-hooks.sh",
    "scripts/lib/__init__.py",
    "scripts/lib/release_config.py",
    "scripts/lint-markdown.sh",
    "scripts/pre-commit-hook.sh",
    "scripts/render-fixture-matrix.py",
    "scripts/report-integrity-baseline.py",
    "scripts/smoke-test-package-layout.sh",
    "scripts/sync-plugin-package.py",
    "scripts/sync-plugin-package.sh",
    "scripts/test-loop-runner.py",
    "scripts/validate-docs.py",
    "scripts/validate-expected-output-metadata.py",
    "scripts/validate-fixture-inventory.py",
    "scripts/validate-installation-metadata.py",
    "scripts/validate-local-links.py",
    "scripts/validate-loop-contract-fixtures.py",
    "scripts/validate-loop-contract-fixtures.sh",
    "scripts/validate-plugin-sync.py",
    "scripts/validate-release-config.py",
    "scripts/validate-release-consistency.py",
    "scripts/validate-release.sh",
    "scripts/validate-repo.py",
    "scripts/validate-repo.sh",
    "scripts/validate-schemas.py",
    "scripts/validate-snapshot-metadata.py",
    "scripts/validate-staged-tree.sh",
    "tests/integrity/mutations.json",
    "tests/integrity/test_integrity_mutations.py",
    "tests/schema/cases.json",
)

OBSOLETE_FILES = (
    "scripts/run-snapshots.py",
    "scripts/smoke-test-installation.sh",
    "scripts/validate-contract-semantics.py",
)


def load_json(path: Path, failures: list[str]):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        failures.append(f"JSON_INVALID:{path.relative_to(ROOT)}:{exc}")
        return None


def main() -> int:
    failures: list[str] = []
    try:
        config = load_release_config(ROOT)
    except ReleaseConfigError as exc:
        print(f"FAIL: {exc}")
        return 1

    checklist = f"docs/{config['release_tag']}-release-checklist.md"
    required = (*REQUIRED_FILES, checklist, config["manifest_path"])
    for relative in required:
        if not (ROOT / relative).is_file():
            failures.append(f"REQUIRED_FILE_MISSING:{relative}")
    for relative in OBSOLETE_FILES:
        if (ROOT / relative).exists():
            failures.append(f"OBSOLETE_FILE_PRESENT:{relative}")

    canonical_skill = config.path("canonical_skill_path")
    packaged_skill = config.path("packaged_skill_path")
    for label, path in (("canonical", canonical_skill), ("packaged", packaged_skill)):
        if not (path / "SKILL.md").is_file():
            failures.append(f"SKILL_ENTRYPOINT_MISSING:{label}")
        for directory in ("assets", "references", "tests"):
            if not (path / directory).is_dir():
                failures.append(f"SKILL_DIRECTORY_MISSING:{label}:{directory}")
        for relative in (
            "tests/FIXTURE_MATRIX.md",
            "tests/fixture-manifest.json",
            "tests/loop-regression-tests.json",
        ):
            if not (path / relative).is_file():
                failures.append(f"SKILL_TEST_ARTIFACT_MISSING:{label}:{relative}")

    package = load_json(ROOT / "package.json", failures)
    if isinstance(package, dict):
        if package.get("version") != config["release_target"]:
            failures.append("PACKAGE_JSON_RELEASE_TARGET_MISMATCH")
        engines = package.get("engines")
        if not isinstance(engines, dict):
            failures.append("PACKAGE_JSON_ENGINES_MISSING")
        else:
            if engines.get("node") != "22.17.1":
                failures.append("PACKAGE_JSON_NODE_RUNTIME_MISMATCH")
            if engines.get("npm") != "10.9.2":
                failures.append("PACKAGE_JSON_NPM_RUNTIME_MISMATCH")
        dependency = package.get("devDependencies", {}).get("markdownlint-cli2")
        if not isinstance(dependency, str) or not dependency:
            failures.append("MARKDOWNLINT_DEPENDENCY_MISSING")

    lock = load_json(ROOT / "package-lock.json", failures)
    if isinstance(lock, dict):
        root_package = lock.get("packages", {}).get("", {})
        if root_package.get("version") != config["release_target"]:
            failures.append("PACKAGE_LOCK_RELEASE_TARGET_MISMATCH")
        if "node_modules/markdownlint-cli2" not in lock.get("packages", {}):
            failures.append("PACKAGE_LOCK_MARKDOWNLINT_MISSING")

    skill_text = (canonical_skill / "SKILL.md").read_text(encoding="utf-8")
    for term in ("name: task-contract", "Approval Gate", "Loop Contract Mode", "Adjustment Strategy"):
        if term not in skill_text:
            failures.append(f"CANONICAL_SKILL_TERM_MISSING:{term}")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"Repository validation failed: {len(failures)} issue(s).")
        return 1
    print("Repository validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
