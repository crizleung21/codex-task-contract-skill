"""Regression harness for known repository-integrity false negatives."""

from __future__ import annotations

import json
import os
import shutil
import stat
import sys
from pathlib import Path

from tests.integrity.helpers import (
    MUTATIONS_BY_ID,
    REPOSITORY_ROOT,
    IntegrityMutationTestCase,
    disposable_checkout,
    file_sha256,
    registered_mutation,
    run_command,
)


def _write_json(path, value) -> None:
    path.write_text(
        json.dumps(value, indent=2) + "\n",
        encoding="utf-8",
    )


def _validation_env() -> dict[str, str]:
    environment = os.environ.copy()
    python_bin = str(Path(sys.executable).parent)
    environment["PATH"] = python_bin + os.pathsep + environment.get("PATH", "")
    return environment


def _initialize_git(test: IntegrityMutationTestCase, checkout: Path) -> None:
    commands = (
        ("init", "--quiet"),
        ("config", "user.name", "Integrity Tests"),
        ("config", "user.email", "integrity@example.invalid"),
        ("config", "commit.gpgsign", "false"),
        ("add", "-A"),
        ("commit", "--quiet", "--no-verify", "-m", "integrity baseline"),
    )
    for arguments in commands:
        test.assert_command_succeeds(
            ("git", "-C", checkout, *arguments),
            cwd=checkout,
        )


def _link_validation_node_modules(
    test: IntegrityMutationTestCase,
    checkout: Path,
) -> None:
    source = REPOSITORY_ROOT / "node_modules"
    test.assertTrue(
        (source / ".bin/markdownlint-cli2").is_file(),
        "run npm ci --ignore-scripts before the integrity suite",
    )
    (checkout / "node_modules").symlink_to(source, target_is_directory=True)


class PackageParityTests(IntegrityMutationTestCase):
    def _assert_package_drift(
        self,
        *,
        mutation_id: str,
        relative: str,
        source: str,
        commit_mutation: bool,
    ) -> None:
        canonical = "skills/task-contract/SKILL.md"
        packaged = (
            "plugin/codex-task-contract-skill/"
            "skills/task-contract/SKILL.md"
        )
        guarded = {relative}
        if source == "index":
            guarded.update((canonical, packaged))
        for guarded_path in guarded:
            self.guard_source_file(REPOSITORY_ROOT / guarded_path)

        with disposable_checkout() as (checkout, temp_root):
            _initialize_git(self, checkout)
            marker = "\n<!-- integrity mutation: package parity -->\n"
            mutation_paths = (
                (canonical, packaged)
                if source == "index"
                else (relative,)
            )
            for mutation_path in mutation_paths:
                path = checkout / mutation_path
                path.write_text(
                    path.read_text(encoding="utf-8") + marker,
                    encoding="utf-8",
                )
            self.assert_command_succeeds(
                ("git", "-C", checkout, "add", "--", relative),
                cwd=checkout,
            )
            if commit_mutation:
                self.assert_command_succeeds(
                    (
                        "git",
                        "-C",
                        checkout,
                        "commit",
                        "--quiet",
                        "--no-verify",
                        "-m",
                        "introduce package drift",
                    ),
                    cwd=checkout,
                )
                status = self.assert_command_succeeds(
                    ("git", "-C", checkout, "status", "--porcelain=v1"),
                    cwd=checkout,
                )
                self.assertEqual(status.stdout, "")
                result = run_command(
                    ("bash", checkout / "scripts/validate-release.sh"),
                    cwd=temp_root,
                    env=_validation_env(),
                )
            else:
                worktree = self.assert_command_succeeds(
                    (
                        sys.executable,
                        checkout / "scripts/validate-plugin-sync.py",
                        "--source",
                        "worktree",
                    ),
                    cwd=temp_root,
                )
                self.assertIn("passed for worktree", worktree.output)
                staged_before = self.assert_command_succeeds(
                    ("git", "-C", checkout, "diff", "--cached", "--binary"),
                    cwd=checkout,
                ).stdout
                unstaged_before = self.assert_command_succeeds(
                    ("git", "-C", checkout, "diff", "--binary"),
                    cwd=checkout,
                ).stdout
                result = run_command(
                    ("bash", checkout / "scripts/pre-commit-hook.sh"),
                    cwd=temp_root,
                    env=_validation_env(),
                )
                staged_after = self.assert_command_succeeds(
                    ("git", "-C", checkout, "diff", "--cached", "--binary"),
                    cwd=checkout,
                ).stdout
                unstaged_after = self.assert_command_succeeds(
                    ("git", "-C", checkout, "diff", "--binary"),
                    cwd=checkout,
                ).stdout
                self.assertEqual(staged_after, staged_before)
                self.assertEqual(unstaged_after, unstaged_before)

            self.assertNotEqual(
                result.returncode,
                0,
                msg=f"validator accepted package drift:\n{result.output}",
            )
            self.assertIn(
                MUTATIONS_BY_ID[mutation_id]["diagnostic"],
                result.output,
            )

    @registered_mutation("ci_committed_package_drift")
    def test_ci_rejects_committed_package_drift(self) -> None:
        self._assert_package_drift(
            mutation_id="ci_committed_package_drift",
            relative=(
                "plugin/codex-task-contract-skill/"
                "skills/task-contract/SKILL.md"
            ),
            source="worktree",
            commit_mutation=True,
        )

    @registered_mutation("precommit_index_only_canonical_change")
    def test_precommit_rejects_index_only_canonical_change(self) -> None:
        self._assert_package_drift(
            mutation_id="precommit_index_only_canonical_change",
            relative="skills/task-contract/SKILL.md",
            source="index",
            commit_mutation=False,
        )

    @registered_mutation("precommit_index_only_package_change")
    def test_precommit_rejects_index_only_package_change(self) -> None:
        self._assert_package_drift(
            mutation_id="precommit_index_only_package_change",
            relative=(
                "plugin/codex-task-contract-skill/"
                "skills/task-contract/SKILL.md"
            ),
            source="index",
            commit_mutation=False,
        )


class FixtureIntegrityTests(IntegrityMutationTestCase):
    @registered_mutation("zero_fixtures")
    def test_rejects_zero_fixtures(self) -> None:
        relative = "skills/task-contract/tests/fixture-manifest.json"
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            path = checkout / relative
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["fixtures"] = []
            _write_json(path, manifest)
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-fixture-inventory.py",
                MUTATIONS_BY_ID["zero_fixtures"]["diagnostic"],
            )

    @registered_mutation("zero_loop_cases")
    def test_rejects_zero_loop_cases(self) -> None:
        relative = "skills/task-contract/tests/loop-regression-tests.json"
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            path = checkout / relative
            suite = json.loads(path.read_text(encoding="utf-8"))
            suite["test_cases"] = []
            _write_json(path, suite)
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/test-loop-runner.py",
                MUTATIONS_BY_ID["zero_loop_cases"]["diagnostic"],
            )

    @registered_mutation("snapshot_taxonomy_mismatch")
    def test_rejects_snapshot_taxonomy_mismatch(self) -> None:
        variants = (
            (
                "mode",
                "skills/task-contract/tests/snapshots/"
                "simple-writing-task.snapshot.md",
                "## Expected Base Mode\n\nCompact Contract",
                "## Expected Base Mode\n\nFull Contract",
                "SNAPSHOT_MODE_MISMATCH",
            ),
            (
                "approval",
                "skills/task-contract/tests/snapshots/"
                "high-risk-refactor-task.snapshot.md",
                "## Approval Requirements\n\n"
                "Required before any codebase refactoring begins.",
                "## Approval Requirements\n\nNone",
                "SNAPSHOT_APPROVAL_MISMATCH",
            ),
        )
        self.assertEqual(
            set(MUTATIONS_BY_ID["snapshot_taxonomy_mismatch"]["diagnostics"]),
            {variant[4] for variant in variants},
        )
        for name, relative, original, replacement, diagnostic in variants:
            with self.subTest(mutation=name):
                self.guard_source_file(REPOSITORY_ROOT / relative)
                with disposable_checkout() as (checkout, temp_root):
                    path = checkout / relative
                    text = path.read_text(encoding="utf-8")
                    self.assertEqual(text.count(original), 1)
                    path.write_text(
                        text.replace(original, replacement, 1),
                        encoding="utf-8",
                    )
                    self.assert_validator_rejects(
                        checkout,
                        temp_root,
                        "scripts/validate-snapshot-metadata.py",
                        diagnostic,
                    )

    @registered_mutation("expected_without_required_checks")
    def test_rejects_expected_without_required_checks(self) -> None:
        relative = (
            "skills/task-contract/tests/expected/"
            "simple-writing-task.expected.md"
        )
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            path = checkout / relative
            text = path.read_text(encoding="utf-8")
            self.assertEqual(text.count("## Required Checks"), 1)
            path.write_text(
                text.replace("## Required Checks", "## Required Checkz", 1),
                encoding="utf-8",
            )
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-expected-output-metadata.py",
                MUTATIONS_BY_ID["expected_without_required_checks"]["diagnostic"],
            )


class SchemaIntegrityTests(IntegrityMutationTestCase):
    @registered_mutation("invalid_schema_keyword_type")
    def test_rejects_invalid_schema_keyword_type(self) -> None:
        relative = "schemas/task-contract.schema.json"
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            path = checkout / relative
            schema = json.loads(path.read_text(encoding="utf-8"))
            schema["required"] = "invalid-meta-schema-type"
            _write_json(path, schema)
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-schemas.py",
                MUTATIONS_BY_ID["invalid_schema_keyword_type"]["diagnostic"],
            )

    @registered_mutation("invalid_instance_in_valid_corpus")
    def test_rejects_invalid_instance_in_valid_corpus(self) -> None:
        relative = "tests/schema/valid/task-contract.compact.json"
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            path = checkout / relative
            instance = json.loads(path.read_text(encoding="utf-8"))
            self.assertIn("base_mode", instance)
            del instance["base_mode"]
            _write_json(path, instance)
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-schemas.py",
                MUTATIONS_BY_ID["invalid_instance_in_valid_corpus"]["diagnostic"],
            )


class InstallationIntegrityTests(IntegrityMutationTestCase):
    @registered_mutation("invalid_marketplace_json")
    def test_rejects_invalid_marketplace_json(self) -> None:
        relative = ".agents/plugins/marketplace.json"
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            (checkout / relative).write_text("{ invalid JSON\n", encoding="utf-8")
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-installation-metadata.py",
                MUTATIONS_BY_ID["invalid_marketplace_json"]["diagnostic"],
            )

    @registered_mutation("missing_marketplace_plugin_entry")
    def test_rejects_missing_marketplace_plugin_entry(self) -> None:
        relative = ".agents/plugins/marketplace.json"
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            path = checkout / relative
            marketplace = json.loads(path.read_text(encoding="utf-8"))
            marketplace["plugins"] = []
            _write_json(path, marketplace)
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-installation-metadata.py",
                MUTATIONS_BY_ID[
                    "missing_marketplace_plugin_entry"
                ]["diagnostic"],
            )

    @registered_mutation("marketplace_source_outside_repo")
    def test_rejects_marketplace_source_outside_repo(self) -> None:
        relative = ".agents/plugins/marketplace.json"
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            outside = temp_root / "outside-package"
            outside.mkdir()
            path = checkout / relative
            marketplace = json.loads(path.read_text(encoding="utf-8"))
            marketplace["plugins"][0]["source"]["path"] = "../outside-package"
            _write_json(path, marketplace)
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-installation-metadata.py",
                MUTATIONS_BY_ID[
                    "marketplace_source_outside_repo"
                ]["diagnostic"],
            )

    @registered_mutation("manifest_package_name_mismatch")
    def test_rejects_manifest_package_name_mismatch(self) -> None:
        relative = (
            "plugin/codex-task-contract-skill/"
            ".codex-plugin/plugin.json"
        )
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            path = checkout / relative
            manifest = json.loads(path.read_text(encoding="utf-8"))
            manifest["name"] = "mismatched-package-name"
            _write_json(path, manifest)
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-installation-metadata.py",
                MUTATIONS_BY_ID[
                    "manifest_package_name_mismatch"
                ]["diagnostic"],
            )

    @registered_mutation("machine_specific_markdown_link")
    def test_rejects_machine_specific_markdown_link(self) -> None:
        relative = "README.md"
        self.guard_source_file(REPOSITORY_ROOT / relative)
        with disposable_checkout() as (checkout, temp_root):
            path = checkout / relative
            path.write_text(
                path.read_text(encoding="utf-8")
                + "\n[Host-only path](file:///Users/example/private.md)\n",
                encoding="utf-8",
            )
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-local-links.py",
                MUTATIONS_BY_ID["machine_specific_markdown_link"]["diagnostic"],
            )

    @registered_mutation("relocated_checkout")
    def test_relocated_checkout_passes(self) -> None:
        with disposable_checkout() as (checkout, temp_root):
            relocated_parent = temp_root / "relocated root"
            relocated_parent.mkdir()
            relocated = relocated_parent / "renamed clean checkout"
            checkout.rename(relocated)
            _initialize_git(self, relocated)
            status = self.assert_command_succeeds(
                ("git", "-C", relocated, "status", "--porcelain=v1"),
                cwd=temp_root,
            )
            self.assertEqual(status.stdout, "")

            result = self.assert_command_succeeds(
                (
                    sys.executable,
                    relocated / "scripts/validate-installation-metadata.py",
                ),
                cwd=temp_root,
            )
            self.assertIn("Installation metadata validation passed.", result.output)
            smoke = self.assert_command_succeeds(
                ("bash", relocated / "scripts/smoke-test-package-layout.sh"),
                cwd=temp_root,
                env=_validation_env(),
            )
            self.assertIn("Package-layout smoke test passed", smoke.output)


class ConfigurationIntegrityTests(IntegrityMutationTestCase):
    @registered_mutation("invalid_configured_paths")
    def test_rejects_nonexistent_config_paths(self) -> None:
        source_config = REPOSITORY_ROOT / "config/release.json"
        source_hash = file_sha256(source_config)
        mutation = MUTATIONS_BY_ID["invalid_configured_paths"]

        variants = (
            ("nonexistent", "skills/does-not-exist/", "CONFIG_PATH_MISSING"),
            (
                "wrong-type",
                "plugin/codex-task-contract-skill/.codex-plugin/plugin.json",
                "CONFIG_PATH_TYPE",
            ),
            ("absolute", None, "CONFIG_PATH_ABSOLUTE"),
            ("traversal", "../outside", "CONFIG_PATH_TRAVERSAL"),
            ("symlink-escape", "escape-link", "CONFIG_PATH_SYMLINK_ESCAPE"),
        )
        self.assertEqual(
            set(mutation["diagnostics"]),
            {variant[2] for variant in variants},
        )

        for name, configured_path, diagnostic in variants:
            with self.subTest(mutation=name), disposable_checkout() as (
                checkout,
                temp_root,
            ):
                config_path = checkout / "config/release.json"
                config = json.loads(config_path.read_text(encoding="utf-8"))
                if name == "absolute":
                    configured_path = str(
                        (checkout / "skills/task-contract").resolve()
                    )
                elif name == "symlink-escape":
                    outside = temp_root / "outside"
                    outside.mkdir()
                    (checkout / "escape-link").symlink_to(
                        outside,
                        target_is_directory=True,
                    )
                config["canonical_skill_path"] = configured_path
                config_path.write_text(
                    json.dumps(config, indent=2) + "\n",
                    encoding="utf-8",
                )

                result = run_command(
                    (
                        sys.executable,
                        checkout / "scripts/validate-release-config.py",
                        "--root",
                        checkout,
                    ),
                    cwd=temp_root,
                )
                self.assertNotEqual(
                    result.returncode,
                    0,
                    msg=f"validator accepted {name} mutation:\n{result.output}",
                )
                self.assertIn(
                    f"[{diagnostic}]",
                    result.output,
                    msg=f"wrong diagnostic for {name}:\n{result.output}",
                )

        self.assertEqual(
            file_sha256(source_config),
            source_hash,
            "mutation test modified the source release configuration",
        )


class MarkdownLintTests(IntegrityMutationTestCase):
    @registered_mutation("missing_markdown_linter")
    def test_missing_linter_fails_closed(self) -> None:
        with disposable_checkout() as (checkout, temp_root):
            result = run_command(
                ("bash", checkout / "scripts/lint-markdown.sh"),
                cwd=temp_root,
                env=_validation_env(),
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(
                MUTATIONS_BY_ID["missing_markdown_linter"]["diagnostic"],
                result.output,
            )

    @registered_mutation("invalid_markdown")
    def test_invalid_markdown_fails(self) -> None:
        with disposable_checkout() as (checkout, temp_root):
            _link_validation_node_modules(self, checkout)
            (checkout / "integrity-invalid.md").write_text(
                "# Top-level heading\n\n### Skipped heading level\n",
                encoding="utf-8",
            )
            result = run_command(
                ("bash", checkout / "scripts/lint-markdown.sh"),
                cwd=temp_root,
                env=_validation_env(),
                timeout=60,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(
                MUTATIONS_BY_ID["invalid_markdown"]["diagnostic"],
                result.output,
            )
            self.assertIn("MD001", result.output)


class WrapperAndHookTests(IntegrityMutationTestCase):
    @registered_mutation("wrappers_outside_root")
    def test_wrappers_run_outside_repository_root(self) -> None:
        simple_wrappers = (
            "scripts/validate-repo.sh",
            "scripts/validate-loop-contract-fixtures.sh",
            "scripts/sync-plugin-package.sh",
        )
        for script in simple_wrappers:
            with self.subTest(wrapper=script), disposable_checkout() as (
                checkout,
                temp_root,
            ):
                self.assert_command_succeeds(
                    ("bash", checkout / script),
                    cwd=temp_root,
                    env=_validation_env(),
                    timeout=60,
                )

        with self.subTest(wrapper="scripts/pre-commit-hook.sh"), (
            disposable_checkout()
        ) as (checkout, temp_root):
            _initialize_git(self, checkout)
            self.assert_command_succeeds(
                ("bash", checkout / "scripts/pre-commit-hook.sh"),
                cwd=temp_root,
                env=_validation_env(),
                timeout=60,
            )

        with self.subTest(wrapper="scripts/validate-release.sh"), (
            disposable_checkout()
        ) as (checkout, temp_root):
            shutil.copytree(
                REPOSITORY_ROOT / ".git",
                checkout / ".git",
                symlinks=True,
            )
            _link_validation_node_modules(self, checkout)
            self.assert_command_succeeds(
                ("bash", checkout / "scripts/validate-release.sh"),
                cwd=temp_root,
                env=_validation_env(),
                timeout=120,
            )

    @registered_mutation("existing_hook_overwrite")
    def test_existing_hook_is_not_overwritten(self) -> None:
        sentinel = b"#!/usr/bin/env bash\necho sentinel\n"
        with disposable_checkout() as (checkout, temp_root):
            self.assert_command_succeeds(
                ("git", "-C", checkout, "init", "--quiet"),
                cwd=checkout,
            )
            hook = checkout / ".git/hooks/pre-commit"
            hook.write_bytes(sentinel)
            hook.chmod(0o751)
            original_mode = stat.S_IMODE(hook.stat().st_mode)
            result = run_command(
                ("bash", checkout / "scripts/install-git-hooks.sh"),
                cwd=temp_root,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(
                MUTATIONS_BY_ID["existing_hook_overwrite"]["diagnostic"],
                result.output,
            )
            self.assertEqual(hook.read_bytes(), sentinel)
            self.assertEqual(stat.S_IMODE(hook.stat().st_mode), original_mode)
            self.assertEqual(list(hook.parent.glob("pre-commit.backup-*")), [])
            self.assertEqual(list(hook.parent.glob("pre-commit.tmp.*")), [])

    @registered_mutation("force_hook_backup")
    def test_force_install_backs_up_existing_hook(self) -> None:
        sentinel = b"#!/usr/bin/env bash\necho sentinel\n"
        with disposable_checkout() as (checkout, temp_root):
            self.assert_command_succeeds(
                ("git", "-C", checkout, "init", "--quiet"),
                cwd=checkout,
            )
            hook = checkout / ".git/hooks/pre-commit"
            hook.write_bytes(sentinel)
            hook.chmod(0o751)
            original_mode = stat.S_IMODE(hook.stat().st_mode)
            result = self.assert_command_succeeds(
                (
                    "bash",
                    checkout / "scripts/install-git-hooks.sh",
                    "--force",
                ),
                cwd=temp_root,
            )
            self.assertIn(
                MUTATIONS_BY_ID["force_hook_backup"]["diagnostic"],
                result.output,
            )
            backups = list(hook.parent.glob("pre-commit.backup-*"))
            self.assertEqual(len(backups), 1)
            self.assertEqual(backups[0].read_bytes(), sentinel)
            self.assertEqual(
                stat.S_IMODE(backups[0].stat().st_mode),
                original_mode,
            )
            self.assertEqual(
                hook.read_bytes(),
                (checkout / "scripts/pre-commit-hook.sh").read_bytes(),
            )
            self.assertTrue(hook.stat().st_mode & stat.S_IXUSR)
            self.assertEqual(list(hook.parent.glob("pre-commit.tmp.*")), [])
