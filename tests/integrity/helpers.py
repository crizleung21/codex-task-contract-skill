"""Shared helpers for isolated integrity mutation regressions."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, TypeVar

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = Path("tests/integrity/mutations.json")

_EXPECTED_STATES = {"false_negative", "rejected"}
_T = TypeVar("_T", bound=Callable[..., Any])


class RegistryError(ValueError):
    """The mutation registry is malformed or internally inconsistent."""


class _DuplicateKeyError(ValueError):
    pass


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise _DuplicateKeyError(key)
        result[key] = value
    return result


def load_registry(root: Path = REPOSITORY_ROOT) -> dict[str, Any]:
    """Load and structurally validate the integrity mutation registry."""

    path = Path(root) / REGISTRY_PATH
    try:
        registry = json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=_reject_duplicate_keys,
        )
    except FileNotFoundError as exc:
        raise RegistryError(f"missing mutation registry: {REGISTRY_PATH}") from exc
    except _DuplicateKeyError as exc:
        raise RegistryError(f"duplicate registry key: {exc}") from exc
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise RegistryError(f"invalid mutation registry JSON: {exc}") from exc

    if not isinstance(registry, dict):
        raise RegistryError("mutation registry must be an object")
    if registry.get("schema_version") != 1:
        raise RegistryError("mutation registry schema_version must be 1")
    baseline = registry.get("baseline")
    if not isinstance(baseline, dict) or baseline.get("tag") != "v0.5.0":
        raise RegistryError("mutation registry must identify baseline tag v0.5.0")
    mutations = registry.get("mutations")
    if not isinstance(mutations, list) or not mutations:
        raise RegistryError("mutation registry must contain at least one mutation")

    ids: set[str] = set()
    tests: set[str] = set()
    required = {
        "id",
        "test",
        "owner",
        "baseline_expected",
        "expected",
        "baseline_evidence",
    }
    for index, mutation in enumerate(mutations):
        label = f"mutations[{index}]"
        if not isinstance(mutation, dict):
            raise RegistryError(f"{label} must be an object")
        missing = sorted(required - mutation.keys())
        if missing:
            raise RegistryError(f"{label} missing fields: {', '.join(missing)}")
        mutation_id = mutation["id"]
        test = mutation["test"]
        if not isinstance(mutation_id, str) or not mutation_id:
            raise RegistryError(f"{label}.id must be a non-empty string")
        if mutation_id in ids:
            raise RegistryError(f"duplicate mutation id: {mutation_id}")
        ids.add(mutation_id)
        if not isinstance(test, str) or test.count(".") != 1:
            raise RegistryError(f"{label}.test must be ClassName.test_method")
        if test in tests:
            raise RegistryError(f"duplicate registered test: {test}")
        tests.add(test)
        if mutation["baseline_expected"] != "false_negative":
            raise RegistryError(
                f"{label}.baseline_expected must remain false_negative"
            )
        if mutation["expected"] not in _EXPECTED_STATES:
            raise RegistryError(
                f"{label}.expected must be one of {sorted(_EXPECTED_STATES)}"
            )
        owner = mutation["owner"]
        if not isinstance(owner, str) or not owner.startswith("IP-"):
            raise RegistryError(f"{label}.owner must be an implementation package")
        if (
            mutation["expected"] == "rejected"
            and mutation.get("implemented_by") != owner
        ):
            raise RegistryError(
                f"{label}.implemented_by must match owner when rejected"
            )
        diagnostic = mutation.get("diagnostic")
        diagnostics = mutation.get("diagnostics")
        if not isinstance(diagnostic, str) and not (
            isinstance(diagnostics, list)
            and diagnostics
            and all(isinstance(item, str) and item for item in diagnostics)
        ):
            raise RegistryError(
                f"{label} must declare diagnostic or diagnostics"
            )
        evidence = mutation["baseline_evidence"]
        if not isinstance(evidence, dict):
            raise RegistryError(f"{label}.baseline_evidence must be an object")
        for field in (
            "validator",
            "command",
            "observed_exit_code",
            "observed_result",
        ):
            if field not in evidence:
                raise RegistryError(
                    f"{label}.baseline_evidence missing field: {field}"
                )
        if evidence["observed_result"] != "false_negative":
            raise RegistryError(
                f"{label}.baseline_evidence must record a false_negative"
            )
        if evidence["observed_exit_code"] != 0:
            raise RegistryError(
                f"{label}.baseline_evidence exit code must record acceptance"
            )
    return registry


REGISTRY = load_registry()
MUTATIONS_BY_ID: Mapping[str, Mapping[str, Any]] = {
    mutation["id"]: mutation
    for mutation in REGISTRY["mutations"]
}


def registered_mutation(mutation_id: str) -> Callable[[_T], _T]:
    """Bind one unittest method to its registry entry.

    Baseline false negatives are marked as expected failures. When an owning
    package changes the registry state to ``rejected``, the expected-failure
    marker disappears and that package must provide the executable regression.
    """

    try:
        mutation = MUTATIONS_BY_ID[mutation_id]
    except KeyError as exc:
        raise RegistryError(f"unregistered mutation id: {mutation_id}") from exc

    def decorate(function: _T) -> _T:
        setattr(function, "_integrity_mutation_id", mutation_id)
        if mutation["expected"] == "false_negative":
            setattr(function, "__unittest_expecting_failure__", True)
        return function

    return decorate


@dataclass(frozen=True)
class CommandResult:
    command: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str

    @property
    def output(self) -> str:
        return self.stdout + self.stderr


def run_command(
    command: Sequence[str | Path],
    *,
    cwd: Path,
    timeout: float = 30,
    env: Mapping[str, str] | None = None,
) -> CommandResult:
    """Run a production validator with captured, deterministic evidence."""

    normalized = tuple(str(part) for part in command)
    completed = subprocess.run(
        normalized,
        cwd=cwd,
        env=None if env is None else dict(env),
        check=False,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    return CommandResult(
        command=normalized,
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )


def _ignore_copy(directory: str, names: list[str]) -> set[str]:
    del directory
    ignored = {
        ".git",
        ".mypy_cache",
        ".pytest_cache",
        "__pycache__",
        "node_modules",
    }
    return ignored.intersection(names)


@contextmanager
def disposable_checkout(
    source: Path = REPOSITORY_ROOT,
) -> Iterator[tuple[Path, Path]]:
    """Copy the checkout to a temporary root and yield (checkout, temp root)."""

    with tempfile.TemporaryDirectory(prefix="task-contract-integrity-") as temp:
        temp_root = Path(temp)
        checkout = temp_root / "checkout"
        shutil.copytree(
            source,
            checkout,
            symlinks=True,
            ignore=_ignore_copy,
        )
        yield checkout, temp_root


def file_sha256(path: Path) -> str:
    """Hash a file to prove mutation tests left the source checkout untouched."""

    return hashlib.sha256(path.read_bytes()).hexdigest()


class IntegrityMutationTestCase(unittest.TestCase):
    """Base class that enforces registry state transitions."""

    def guard_source_file(self, path: Path) -> None:
        """Register a cleanup assertion that the source file stays unchanged."""

        original = file_sha256(path)

        def verify() -> None:
            self.assertEqual(
                file_sha256(path),
                original,
                f"mutation test modified source checkout file: {path}",
            )

        self.addCleanup(verify)

    def assert_validator_rejects(
        self,
        checkout: Path,
        temp_root: Path,
        script: str,
        diagnostic: str,
        *,
        arguments: Sequence[str] = (),
        env: Mapping[str, str] | None = None,
    ) -> CommandResult:
        """Run one copied production validator and assert its stable rejection."""

        result = run_command(
            (sys.executable, checkout / script, *arguments),
            cwd=temp_root,
            env=env,
        )
        self.assertNotEqual(
            result.returncode,
            0,
            msg=f"validator accepted mutation:\n{result.output}",
        )
        self.assertIn(
            diagnostic,
            result.output,
            msg=f"validator emitted the wrong diagnostic:\n{result.output}",
        )
        return result

    def assert_command_succeeds(
        self,
        command: Sequence[str | Path],
        *,
        cwd: Path,
        env: Mapping[str, str] | None = None,
        timeout: float = 30,
    ) -> CommandResult:
        """Run a command and fail with its complete evidence on nonzero exit."""

        result = run_command(command, cwd=cwd, env=env, timeout=timeout)
        self.assertEqual(
            result.returncode,
            0,
            msg=f"command failed: {' '.join(result.command)}\n{result.output}",
        )
        return result

    def assert_owner_pending(self, mutation_id: str) -> None:
        mutation = MUTATIONS_BY_ID[mutation_id]
        if mutation["expected"] != "false_negative":
            self.fail(
                f"{mutation_id} is marked rejected; {mutation['owner']} must "
                "replace the baseline assertion with an executable regression"
            )
        self.fail(
            f"baseline false negative retained for {mutation_id}; "
            f"owning work package: {mutation['owner']}"
        )
