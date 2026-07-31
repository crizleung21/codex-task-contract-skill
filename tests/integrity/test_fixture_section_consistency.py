"""Focused regressions for fixture required-section consistency."""

from __future__ import annotations

from pathlib import Path

from tests.integrity.helpers import (
    REPOSITORY_ROOT,
    IntegrityMutationTestCase,
    disposable_checkout,
)


EXPECTED = Path(
    "skills/task-contract/tests/expected/simple-writing-task.expected.md"
)
SNAPSHOT = Path(
    "skills/task-contract/tests/snapshots/simple-writing-task.snapshot.md"
)


class FixtureSectionConsistencyTests(IntegrityMutationTestCase):
    """Require manifest, expected, and snapshot section lists to agree exactly."""

    def _replace_once(
        self,
        checkout: Path,
        relative: Path,
        original: str,
        replacement: str,
    ) -> None:
        path = checkout / relative
        text = path.read_text(encoding="utf-8")
        self.assertEqual(text.count(original), 1)
        path.write_text(
            text.replace(original, replacement, 1),
            encoding="utf-8",
        )

    def _assert_inventory_rejects(
        self,
        checkout: Path,
        temp_root: Path,
        diagnostic: str,
    ) -> None:
        self.assert_validator_rejects(
            checkout,
            temp_root,
            "scripts/validate-fixture-inventory.py",
            diagnostic,
        )

    def test_committed_fixture_sections_match_manifest_authority(self) -> None:
        with disposable_checkout() as (checkout, temp_root):
            self.assert_command_succeeds(
                (
                    "python3",
                    checkout / "scripts/validate-fixture-inventory.py",
                ),
                cwd=temp_root,
            )

    def test_rejects_expected_section_missing_from_snapshot_pair(self) -> None:
        self.guard_source_file(REPOSITORY_ROOT / EXPECTED)
        with disposable_checkout() as (checkout, temp_root):
            self._replace_once(
                checkout,
                EXPECTED,
                "2. Optimized Task\n3. Output Contract\n4. Next Step",
                "2. Optimized Task\n3. Next Step",
            )
            self._assert_inventory_rejects(
                checkout,
                temp_root,
                "SECTION_SET_MISMATCH",
            )
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-expected-output-metadata.py",
                "EXPECTED_SECTION_AUTHORITY_MISMATCH",
            )

    def test_rejects_snapshot_section_extra_to_expected_pair(self) -> None:
        self.guard_source_file(REPOSITORY_ROOT / SNAPSHOT)
        with disposable_checkout() as (checkout, temp_root):
            self._replace_once(
                checkout,
                SNAPSHOT,
                "- Output Contract\n- Next Step",
                "- Output Contract\n- Reviewer Notes\n- Next Step",
            )
            self._assert_inventory_rejects(
                checkout,
                temp_root,
                "SECTION_SET_MISMATCH",
            )
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-snapshot-metadata.py",
                "SNAPSHOT_SECTION_AUTHORITY_MISMATCH",
            )

    def test_rejects_snapshot_section_order_contradiction(self) -> None:
        self.guard_source_file(REPOSITORY_ROOT / SNAPSHOT)
        with disposable_checkout() as (checkout, temp_root):
            self._replace_once(
                checkout,
                SNAPSHOT,
                "- Optimized Task\n- Output Contract",
                "- Output Contract\n- Optimized Task",
            )
            self._assert_inventory_rejects(
                checkout,
                temp_root,
                "SECTION_ORDER_MISMATCH",
            )
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-snapshot-metadata.py",
                "SNAPSHOT_SECTION_AUTHORITY_MISMATCH",
            )

    def test_rejects_matching_files_that_contradict_manifest(self) -> None:
        self.guard_source_file(REPOSITORY_ROOT / EXPECTED)
        self.guard_source_file(REPOSITORY_ROOT / SNAPSHOT)
        with disposable_checkout() as (checkout, temp_root):
            self._replace_once(
                checkout,
                EXPECTED,
                "3. Output Contract",
                "3. Delivery Contract",
            )
            self._replace_once(
                checkout,
                SNAPSHOT,
                "- Output Contract",
                "- Delivery Contract",
            )
            self._assert_inventory_rejects(
                checkout,
                temp_root,
                "EXPECTED_SECTION_AUTHORITY_MISMATCH",
            )
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-expected-output-metadata.py",
                "EXPECTED_SECTION_AUTHORITY_MISMATCH",
            )
            self.assert_validator_rejects(
                checkout,
                temp_root,
                "scripts/validate-snapshot-metadata.py",
                "SNAPSHOT_SECTION_AUTHORITY_MISMATCH",
            )
