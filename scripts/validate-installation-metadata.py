#!/usr/bin/env python3
"""Validate repository-local plugin metadata and relocatable package layout."""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import tempfile
from pathlib import Path

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

from lib.release_config import ReleaseConfigError, load_release_config, safe_resolve_path

ROOT = Path(__file__).resolve().parents[1]
SUPPORTED_INSTALLATION_POLICIES = {"AVAILABLE", "REQUIRED"}
SUPPORTED_AUTHENTICATION_POLICIES = {"ON_INSTALL", "NONE"}


class MetadataError(ValueError):
    """Stable validation failure."""


def load_json(path: Path, code: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise MetadataError(f"{code}_MISSING:{path}") from exc
    except json.JSONDecodeError as exc:
        raise MetadataError(f"{code}_JSON_INVALID:{path}:{exc.msg}") from exc


def within(root: Path, candidate: Path, code: str) -> Path:
    resolved_root = root.resolve()
    resolved_candidate = candidate.resolve()
    try:
        resolved_candidate.relative_to(resolved_root)
    except ValueError as exc:
        raise MetadataError(f"{code}:repository-escape:{candidate}") from exc
    return resolved_candidate


def validate_relocated_package(package_source: Path, plugin_name: str, skill_name: str) -> None:
    with tempfile.TemporaryDirectory(prefix="task-contract-package-") as temporary:
        relocated_root = Path(temporary) / "relocated"
        package = relocated_root / plugin_name
        shutil.copytree(package_source, package, symlinks=True)
        manifest_path = package / ".codex-plugin" / "plugin.json"
        manifest = load_json(manifest_path, "RELOCATED_MANIFEST")
        skills_value = manifest.get("skills")
        if not isinstance(skills_value, str):
            raise MetadataError("RELOCATED_SKILLS_PATH:missing-or-invalid")
        skills_root = within(package, package / skills_value, "RELOCATED_SKILLS_PATH")
        if not skills_root.is_dir():
            raise MetadataError("RELOCATED_SKILLS_PATH:not-a-directory")
        if not (skills_root / skill_name / "SKILL.md").is_file():
            raise MetadataError("RELOCATED_SKILL:missing")
        for path in package.rglob("*"):
            if path.is_symlink():
                within(package, path, "RELOCATED_SYMLINK")


def validate(root: Path = ROOT, relocate: bool = True) -> None:
    config = load_release_config(root)
    manifest_path = config.path("manifest_path")
    manifest = load_json(manifest_path, "PLUGIN_MANIFEST")
    if manifest.get("name") != config["plugin_name"]:
        raise MetadataError("MANIFEST_NAME_MISMATCH")
    if manifest.get("version") != config["release_target"]:
        raise MetadataError("MANIFEST_VERSION_MISMATCH")
    if manifest.get("skills") != config["plugin_skills_path"]:
        raise MetadataError("MANIFEST_SKILLS_PATH_MISMATCH")

    marketplace_path = root / ".agents" / "plugins" / "marketplace.json"
    marketplace = load_json(marketplace_path, "MARKETPLACE")
    plugins = marketplace.get("plugins")
    if not isinstance(plugins, list):
        raise MetadataError("MARKETPLACE_PLUGINS:must-be-array")
    matches = [item for item in plugins if isinstance(item, dict) and item.get("name") == config["plugin_name"]]
    if len(matches) != 1:
        raise MetadataError(f"MARKETPLACE_PLUGIN_COUNT:{len(matches)}")
    if len({item.get("name") for item in plugins if isinstance(item, dict)}) != len(plugins):
        raise MetadataError("MARKETPLACE_PLUGIN_NAMES:not-unique")

    entry = matches[0]
    source = entry.get("source")
    if not isinstance(source, dict) or source.get("source") != "local":
        raise MetadataError("MARKETPLACE_SOURCE_KIND_MISMATCH")
    source_path = source.get("path")
    if not isinstance(source_path, str) or not source_path:
        raise MetadataError("MARKETPLACE_SOURCE_PATH:missing")
    try:
        package_root = safe_resolve_path(
            root,
            source_path,
            field="marketplace.source.path",
            expected_kind="directory",
        )
    except ReleaseConfigError as exc:
        raise MetadataError(f"MARKETPLACE_SOURCE_PATH:{exc.code}") from exc
    expected_package_root = manifest_path.parent.parent.resolve()
    if package_root != expected_package_root:
        raise MetadataError("MARKETPLACE_SOURCE_PATH_MISMATCH")
    if not package_root.is_dir():
        raise MetadataError("MARKETPLACE_SOURCE_PATH:not-a-directory")

    policy = entry.get("policy")
    if not isinstance(policy, dict):
        raise MetadataError("MARKETPLACE_POLICY:missing")
    if policy.get("installation") not in SUPPORTED_INSTALLATION_POLICIES:
        raise MetadataError("MARKETPLACE_INSTALLATION_POLICY:unsupported")
    if policy.get("authentication") not in SUPPORTED_AUTHENTICATION_POLICIES:
        raise MetadataError("MARKETPLACE_AUTHENTICATION_POLICY:unsupported")

    canonical_path = config.path("canonical_skill_path")
    packaged_path = config.path("packaged_skill_path")
    if not canonical_path.is_dir() or not (canonical_path / "SKILL.md").is_file():
        raise MetadataError("CANONICAL_SKILL_PATH:invalid")
    if not packaged_path.is_dir() or not (packaged_path / "SKILL.md").is_file():
        raise MetadataError("PACKAGED_SKILL_PATH:invalid")

    schema_path = root / "schemas" / "plugin-local-invariants.schema.json"
    schema = load_json(schema_path, "LOCAL_INVARIANTS_SCHEMA")
    Draft202012Validator.check_schema(schema)
    instance = {
        "schema_version": config["schema_version"],
        "plugin_name": manifest["name"],
        "plugin_version": manifest["version"],
        "skills_path": manifest["skills"],
        "canonical_skill_path": config["canonical_skill_path"],
        "packaged_skill_path": config["packaged_skill_path"],
        "manifest_path": config["manifest_path"],
        "local_only": True,
    }
    errors = sorted(Draft202012Validator(schema).iter_errors(instance), key=lambda item: list(item.path))
    if errors:
        error = errors[0]
        location = "/".join(str(part) for part in error.path) or "/"
        raise MetadataError(f"LOCAL_INVARIANTS_INSTANCE:{location}:{error.validator}")

    if relocate:
        validate_relocated_package(package_root, config["plugin_name"], config["skill_name"])


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-relocate", action="store_true")
    args = parser.parse_args()
    try:
        validate(relocate=not args.no_relocate)
    except (MetadataError, ReleaseConfigError, SchemaError, TypeError) as exc:
        print(f"FAIL: {exc}")
        return 1
    except Exception as exc:
        print(f"FAIL: INSTALLATION_METADATA:{type(exc).__name__}:{exc}")
        return 1
    print("Installation metadata validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
