"""Authoritative, fail-closed release configuration loading."""

from __future__ import annotations

import json
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import MappingProxyType
from typing import Any, Literal

CONFIG_RELATIVE_PATH = Path("config/release.json")
SCHEMA_RELATIVE_PATH = Path("schemas/release-config.schema.json")

_REPOSITORY_PATHS: Mapping[str, Literal["file", "directory"]] = {
    "canonical_skill_path": "directory",
    "packaged_skill_path": "directory",
    "manifest_path": "file",
}


class ReleaseConfigError(ValueError):
    """A release configuration failure with a stable diagnostic code."""

    def __init__(self, code: str, location: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.location = location
        self.message = message

    def __str__(self) -> str:
        return f"[{self.code}] {self.location}: {self.message}"


@dataclass(frozen=True)
class ReleaseConfig(Mapping[str, Any]):
    """Validated release data plus canonical paths.

    The object implements ``Mapping``, so consumers can use ``config[key]`` and
    ``config.get(key)``. Configured paths are available through ``path(name)``.
    """

    root: Path
    data: Mapping[str, Any]
    resolved_paths: Mapping[str, Path]

    def __getitem__(self, key: str) -> Any:
        return self.data[key]

    def __iter__(self) -> Iterator[str]:
        return iter(self.data)

    def __len__(self) -> int:
        return len(self.data)

    def path(self, name: str) -> Path:
        """Return one validated, canonical configured path."""

        try:
            return self.resolved_paths[name]
        except KeyError as exc:
            raise KeyError(f"{name!r} is not a configured path") from exc

    def as_dict(self) -> dict[str, Any]:
        """Return a mutable copy of the JSON values."""

        return dict(self.data)


class _DuplicateKeyError(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKeyError(key)
        result[key] = value
    return result


def _read_json(path: Path, *, label: str, invalid_code: str) -> Any:
    if not path.is_file():
        raise ReleaseConfigError(
            "CONFIG_FILE_MISSING",
            label,
            "required JSON file does not exist",
        )
    try:
        return json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
        )
    except _DuplicateKeyError as exc:
        raise ReleaseConfigError(
            "CONFIG_DUPLICATE_KEY",
            label,
            f"duplicate key {str(exc)!r} is not allowed",
        ) from exc
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ReleaseConfigError(
            invalid_code,
            label,
            f"cannot parse JSON: {exc}",
        ) from exc


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.relative_to(parent)
    except ValueError:
        return False
    return True


def safe_resolve_path(
    repository_root: Path,
    raw_path: str,
    *,
    field: str = "path",
    expected_kind: Literal["file", "directory"] | None = None,
    base: Path | None = None,
) -> Path:
    """Resolve a configured path without permitting repository escape.

    ``raw_path`` is relative to ``base`` (or the repository root when ``base``
    is omitted). Both lexical traversal and symlink traversal outside the
    canonical repository root are rejected. The returned path is canonical.
    """

    location = f"{CONFIG_RELATIVE_PATH.as_posix()}#/{field}"
    if not isinstance(raw_path, str) or not raw_path:
        raise ReleaseConfigError(
            "CONFIG_PATH_INVALID",
            location,
            "path must be a non-empty string",
        )
    if "\x00" in raw_path:
        raise ReleaseConfigError(
            "CONFIG_PATH_INVALID",
            location,
            "path must not contain a NUL byte",
        )
    if "\\" in raw_path:
        raise ReleaseConfigError(
            "CONFIG_PATH_SEPARATOR",
            location,
            "path must use POSIX '/' separators",
        )

    posix_path = PurePosixPath(raw_path)
    windows_path = PureWindowsPath(raw_path)
    if posix_path.is_absolute() or windows_path.is_absolute() or windows_path.drive:
        raise ReleaseConfigError(
            "CONFIG_PATH_ABSOLUTE",
            location,
            "absolute or drive-qualified paths are not allowed",
        )
    if ".." in posix_path.parts:
        raise ReleaseConfigError(
            "CONFIG_PATH_TRAVERSAL",
            location,
            "'..' path traversal is not allowed",
        )

    try:
        canonical_root = Path(repository_root).resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ReleaseConfigError(
            "CONFIG_ROOT_INVALID",
            str(repository_root),
            f"repository root cannot be resolved: {exc}",
        ) from exc
    if not canonical_root.is_dir():
        raise ReleaseConfigError(
            "CONFIG_ROOT_INVALID",
            str(repository_root),
            "repository root is not a directory",
        )

    join_base = canonical_root if base is None else Path(base)
    try:
        canonical_base = join_base.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ReleaseConfigError(
            "CONFIG_PATH_BASE_INVALID",
            location,
            f"path base cannot be resolved: {exc}",
        ) from exc
    if not canonical_base.is_dir() or not _is_within(canonical_base, canonical_root):
        raise ReleaseConfigError(
            "CONFIG_PATH_BASE_INVALID",
            location,
            "path base must be a directory inside the repository",
        )

    candidate = canonical_base.joinpath(*posix_path.parts)
    try:
        resolved_non_strict = candidate.resolve(strict=False)
    except (OSError, RuntimeError) as exc:
        raise ReleaseConfigError(
            "CONFIG_PATH_INVALID",
            location,
            f"path cannot be resolved: {exc}",
        ) from exc
    if not _is_within(resolved_non_strict, canonical_root):
        raise ReleaseConfigError(
            "CONFIG_PATH_SYMLINK_ESCAPE",
            location,
            "path resolves outside the repository through a symlink",
        )
    if not candidate.exists():
        raise ReleaseConfigError(
            "CONFIG_PATH_MISSING",
            location,
            f"configured target does not exist: {raw_path}",
        )

    try:
        resolved = candidate.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ReleaseConfigError(
            "CONFIG_PATH_INVALID",
            location,
            f"path cannot be resolved: {exc}",
        ) from exc
    if not _is_within(resolved, canonical_root):
        raise ReleaseConfigError(
            "CONFIG_PATH_SYMLINK_ESCAPE",
            location,
            "path resolves outside the repository through a symlink",
        )
    if expected_kind == "file" and not resolved.is_file():
        raise ReleaseConfigError(
            "CONFIG_PATH_TYPE",
            location,
            f"configured target must be a file: {raw_path}",
        )
    if expected_kind == "directory" and not resolved.is_dir():
        raise ReleaseConfigError(
            "CONFIG_PATH_TYPE",
            location,
            f"configured target must be a directory: {raw_path}",
        )
    return resolved


def _json_pointer(parts: Iterator[Any]) -> str:
    escaped = [
        str(part).replace("~", "~0").replace("/", "~1")
        for part in parts
    ]
    return "" if not escaped else "/" + "/".join(escaped)


def _validate_against_schema(
    config: Any,
    schema: Any,
    *,
    schema_label: str,
) -> None:
    try:
        from jsonschema import Draft202012Validator
        from jsonschema.exceptions import SchemaError
    except ImportError as exc:
        raise ReleaseConfigError(
            "DEPENDENCY_MISSING",
            "requirements-validation.lock",
            "jsonschema is required; install the hash-locked validation dependencies",
        ) from exc

    try:
        Draft202012Validator.check_schema(schema)
    except SchemaError as exc:
        raise ReleaseConfigError(
            "CONFIG_SCHEMA_INVALID",
            schema_label,
            f"release configuration schema is invalid: {exc.message}",
        ) from exc

    errors = sorted(
        Draft202012Validator(schema).iter_errors(config),
        key=lambda error: tuple(str(part) for part in error.absolute_path),
    )
    if errors:
        error = errors[0]
        pointer = _json_pointer(iter(error.absolute_path))
        raise ReleaseConfigError(
            "CONFIG_SCHEMA_INVALID",
            f"{CONFIG_RELATIVE_PATH.as_posix()}{pointer}",
            error.message,
        )


def _version_tuple(version: str) -> tuple[int, int, int]:
    return tuple(int(part) for part in version.split("."))  # type: ignore[return-value]


def _validate_release_invariants(config: Mapping[str, Any]) -> None:
    release_target = config["release_target"]
    release_tag = config["release_tag"]
    baseline_tag = config["baseline_tag"]
    if release_tag != f"v{release_target}":
        raise ReleaseConfigError(
            "CONFIG_RELEASE_TAG_MISMATCH",
            f"{CONFIG_RELATIVE_PATH.as_posix()}#/release_tag",
            f"release_tag must equal v{release_target}",
        )
    if baseline_tag == release_tag:
        raise ReleaseConfigError(
            "CONFIG_BASELINE_EQUALS_TARGET",
            f"{CONFIG_RELATIVE_PATH.as_posix()}#/baseline_tag",
            "baseline_tag must identify an earlier release",
        )
    if _version_tuple(baseline_tag[1:]) >= _version_tuple(release_target):
        raise ReleaseConfigError(
            "CONFIG_BASELINE_ORDER",
            f"{CONFIG_RELATIVE_PATH.as_posix()}#/baseline_tag",
            "baseline_tag must be earlier than release_target",
        )


def _validate_manifest(
    config: Mapping[str, Any],
    *,
    manifest_path: Path,
) -> Mapping[str, Any]:
    manifest = _read_json(
        manifest_path,
        label=config["manifest_path"],
        invalid_code="MANIFEST_JSON_INVALID",
    )
    if not isinstance(manifest, dict):
        raise ReleaseConfigError(
            "MANIFEST_INVALID",
            config["manifest_path"],
            "plugin manifest must be a JSON object",
        )
    expected = {
        "name": config["plugin_name"],
        "version": config["release_target"],
        "skills": config["plugin_skills_path"],
    }
    for field, expected_value in expected.items():
        if manifest.get(field) != expected_value:
            raise ReleaseConfigError(
                "MANIFEST_CONFIG_MISMATCH",
                f"{config['manifest_path']}#/{field}",
                f"expected {expected_value!r}, found {manifest.get(field)!r}",
            )
    return manifest


def _validate_schema_defaults(root: Path, schema_version: str) -> None:
    schema_dir = root / "schemas"
    if not schema_dir.is_dir():
        raise ReleaseConfigError(
            "SCHEMA_DIRECTORY_MISSING",
            "schemas",
            "schema directory does not exist",
        )
    schema_paths = sorted(schema_dir.glob("*.schema.json"))
    if not schema_paths:
        raise ReleaseConfigError(
            "SCHEMA_CORPUS_EMPTY",
            "schemas",
            "no JSON schemas were found",
        )
    for schema_path in schema_paths:
        relative = schema_path.relative_to(root).as_posix()
        schema = _read_json(
            schema_path,
            label=relative,
            invalid_code="SCHEMA_JSON_INVALID",
        )
        if not isinstance(schema, dict):
            raise ReleaseConfigError(
                "SCHEMA_JSON_INVALID",
                relative,
                "schema must be a JSON object",
            )
        found = (
            schema.get("properties", {})
            .get("schema_version", {})
            .get("default")
        )
        if found != schema_version:
            raise ReleaseConfigError(
                "SCHEMA_VERSION_MISMATCH",
                f"{relative}#/properties/schema_version/default",
                f"expected {schema_version!r}, found {found!r}",
            )


def load_release_config(root: Path | None = None) -> ReleaseConfig:
    """Load and fully validate ``config/release.json``.

    ``root`` defaults to the repository that contains this module. Validation
    covers the JSON Schema, release/tag invariants, configured path safety and
    types, manifest consistency, and schema-version defaults.
    """

    requested_root = (
        Path(__file__).resolve().parents[2]
        if root is None
        else Path(root)
    )
    try:
        canonical_root = requested_root.resolve(strict=True)
    except (OSError, RuntimeError) as exc:
        raise ReleaseConfigError(
            "CONFIG_ROOT_INVALID",
            str(requested_root),
            f"repository root cannot be resolved: {exc}",
        ) from exc
    if not canonical_root.is_dir():
        raise ReleaseConfigError(
            "CONFIG_ROOT_INVALID",
            str(requested_root),
            "repository root is not a directory",
        )

    config_path = canonical_root / CONFIG_RELATIVE_PATH
    schema_path = canonical_root / SCHEMA_RELATIVE_PATH
    config = _read_json(
        config_path,
        label=CONFIG_RELATIVE_PATH.as_posix(),
        invalid_code="CONFIG_JSON_INVALID",
    )
    schema = _read_json(
        schema_path,
        label=SCHEMA_RELATIVE_PATH.as_posix(),
        invalid_code="CONFIG_SCHEMA_INVALID",
    )
    _validate_against_schema(
        config,
        schema,
        schema_label=SCHEMA_RELATIVE_PATH.as_posix(),
    )
    _validate_release_invariants(config)

    resolved_paths: dict[str, Path] = {}
    for field, expected_kind in _REPOSITORY_PATHS.items():
        resolved_paths[field] = safe_resolve_path(
            canonical_root,
            config[field],
            field=field,
            expected_kind=expected_kind,
        )

    manifest_path = resolved_paths["manifest_path"]
    plugin_root = manifest_path.parent.parent
    if plugin_root.name != config["plugin_name"]:
        raise ReleaseConfigError(
            "CONFIG_PLUGIN_ROOT_MISMATCH",
            f"{CONFIG_RELATIVE_PATH.as_posix()}#/manifest_path",
            "manifest plugin directory must match plugin_name",
        )
    resolved_paths["plugin_skills_path"] = safe_resolve_path(
        canonical_root,
        config["plugin_skills_path"],
        field="plugin_skills_path",
        expected_kind="directory",
        base=plugin_root,
    )

    canonical_skill = resolved_paths["canonical_skill_path"]
    packaged_skill = resolved_paths["packaged_skill_path"]
    plugin_skills = resolved_paths["plugin_skills_path"]
    if canonical_skill.name != config["skill_name"]:
        raise ReleaseConfigError(
            "CONFIG_SKILL_PATH_MISMATCH",
            f"{CONFIG_RELATIVE_PATH.as_posix()}#/canonical_skill_path",
            "canonical skill directory name must match skill_name",
        )
    if packaged_skill != plugin_skills / config["skill_name"]:
        raise ReleaseConfigError(
            "CONFIG_PACKAGED_PATH_MISMATCH",
            f"{CONFIG_RELATIVE_PATH.as_posix()}#/packaged_skill_path",
            "packaged skill path must be plugin_skills_path/skill_name",
        )

    _validate_manifest(config, manifest_path=manifest_path)
    _validate_schema_defaults(canonical_root, config["schema_version"])

    return ReleaseConfig(
        root=canonical_root,
        data=MappingProxyType(dict(config)),
        resolved_paths=MappingProxyType(resolved_paths),
    )
