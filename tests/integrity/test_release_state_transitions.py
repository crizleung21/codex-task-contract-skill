"""Focused regressions for the realizable release evidence lifecycle."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_ROOT = REPOSITORY_ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS_ROOT))
SPEC = importlib.util.spec_from_file_location(
    "validate_release_consistency",
    SCRIPTS_ROOT / "validate-release-consistency.py",
)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("cannot load validate-release-consistency.py")
RELEASE_VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RELEASE_VALIDATOR)

CANDIDATE_SHA = "1" * 40
FINAL_SHA = "2" * 40
EVIDENCE_SHA = "3" * 40


def release_config(status: str) -> dict[str, str]:
    return {
        "release_target": "0.5.1",
        "release_tag": "v0.5.1",
        "release_status": status,
        "baseline_tag": "v0.5.0",
        "schema_version": "0.5.0-draft",
    }


def checklist(
    status: str,
    *,
    candidate: str,
    final_commit: str,
    gates_pass: bool,
    publication: bool = True,
) -> str:
    gate_rows = []
    for number in range(1, 9):
        if gates_pass:
            gate_rows.append(
                f"| `IP-RG-{number:02d} Gate` | Pass | validator output | "
                f"{candidate} | Release Reviewer | 2026-07-27 |"
            )
        else:
            gate_rows.append(
                f"| `IP-RG-{number:02d} Gate` | Pending | Not recorded | "
                "Not recorded | Not recorded | Not recorded |"
            )
    release_url = (
        "https://github.com/example/repo/releases/tag/v0.5.1"
        if publication
        else "Pending"
    )
    published_at = "2026-07-27T12:34:56Z" if publication else "Pending"
    final_is_literal = final_commit != RELEASE_VALIDATOR.DERIVED_FINAL
    return f"""# Release checklist

| Field | Required value | Recorded value |
|---|---|---|
| Release target | `0.5.1` | `0.5.1` |
| Release tag | `v0.5.1` | `v0.5.1` |
| Baseline tag | `v0.5.0` | `v0.5.0` |
| Baseline commit | Full SHA | {RELEASE_VALIDATOR.BASELINE_V050} |
| Schema version | `0.5.0-draft` | `0.5.0-draft` |
| Release status | lifecycle | `{status}` |
| Candidate commit | lifecycle value | {candidate} |
| Final tag commit | lifecycle value | {final_commit} |
| Python reference runtime | exact | `3.12.13` |
| Node.js reference runtime | exact | `22.17.1` |

| Gate | Result | Evidence | Commit | Reviewer | Date |
|---|---|---|---|---|---|
{chr(10).join(gate_rows)}

| Evidence | Recorded value |
|---|---|
| Exact candidate commit | {candidate if gates_pass else "Not recorded"} |
| CI workflow URL | {"https://github.com/example/repo/actions/runs/123" if gates_pass else "Not recorded"} |
| CI result | {"Pass" if gates_pass else "Pending"} |
| Review date | {"2026-07-27" if gates_pass else "Not recorded"} |
| Exact final release commit | {final_commit if final_is_literal else RELEASE_VALIDATOR.DERIVED_FINAL} |
| Final release CI workflow URL | {"https://github.com/example/repo/actions/runs/456" if publication and final_is_literal else "Not recorded"} |
| Final release CI result | {"Pass" if publication and final_is_literal else "Pending"} |
| GitHub Release URL | {release_url} |
| Published at | {published_at} |
"""


class ReleaseStateTransitionTests(unittest.TestCase):
    def test_release_candidate_uses_head_derived_marker(self) -> None:
        text = checklist(
            "release-candidate",
            candidate=RELEASE_VALIDATOR.DERIVED_CANDIDATE,
            final_commit="Not recorded",
            gates_pass=False,
        )
        failures: list[str] = []

        RELEASE_VALIDATOR.validate_checklist(
            release_config("release-candidate"),
            text,
            failures,
        )

        self.assertEqual(failures, [])

    def test_release_candidate_rejects_self_referential_literal_sha(self) -> None:
        text = checklist(
            "release-candidate",
            candidate=CANDIDATE_SHA,
            final_commit=CANDIDATE_SHA,
            gates_pass=False,
        )
        failures: list[str] = []

        RELEASE_VALIDATOR.validate_checklist(
            release_config("release-candidate"),
            text,
            failures,
        )

        self.assertIn("CHECKLIST_CANDIDATE_MUST_BE_HEAD_DERIVED", failures)
        self.assertIn("CHECKLIST_FINAL_TAG_PREMATURE", failures)

    def test_pre_tag_released_state_uses_final_head_derived_marker(self) -> None:
        text = checklist(
            "released",
            candidate=CANDIDATE_SHA,
            final_commit=RELEASE_VALIDATOR.DERIVED_FINAL,
            gates_pass=True,
            publication=False,
        )
        failures: list[str] = []

        RELEASE_VALIDATOR.validate_checklist(
            release_config("released"),
            text,
            failures,
        )

        self.assertEqual(failures, [])

    def test_post_publication_state_accepts_distinct_candidate_and_final(self) -> None:
        text = checklist(
            "released",
            candidate=CANDIDATE_SHA,
            final_commit=FINAL_SHA,
            gates_pass=True,
        )
        failures: list[str] = []

        RELEASE_VALIDATOR.validate_checklist(
            release_config("released"),
            text,
            failures,
        )

        self.assertEqual(failures, [])

    def test_released_state_requires_post_publication_evidence(self) -> None:
        text = checklist(
            "released",
            candidate=CANDIDATE_SHA,
            final_commit=FINAL_SHA,
            gates_pass=True,
            publication=False,
        )
        failures: list[str] = []

        RELEASE_VALIDATOR.validate_checklist(
            release_config("released"),
            text,
            failures,
        )

        self.assertIn("CHECKLIST_RELEASE_URL_INVALID", failures)
        self.assertIn("CHECKLIST_PUBLISHED_AT_INVALID", failures)
        self.assertIn("CHECKLIST_FINAL_CI_URL_INVALID", failures)
        self.assertIn("CHECKLIST_FINAL_CI_RESULT_INVALID", failures)

    def test_transition_allows_candidate_to_released_but_rejects_skip(self) -> None:
        failures: list[str] = []
        with mock.patch.object(
            RELEASE_VALIDATOR,
            "prior_release_config",
            return_value=release_config("release-candidate"),
        ):
            RELEASE_VALIDATOR.validate_transition(
                release_config("released"),
                failures,
            )
        self.assertEqual(failures, [])

        failures = []
        with mock.patch.object(
            RELEASE_VALIDATOR,
            "prior_release_config",
            return_value=release_config("development"),
        ):
            RELEASE_VALIDATOR.validate_transition(
                release_config("released"),
                failures,
            )
        self.assertIn("RELEASE_STATUS_TRANSITION:development->released", failures)

        failures = []
        with mock.patch.object(
            RELEASE_VALIDATOR,
            "prior_release_config",
            return_value=release_config("released"),
        ):
            RELEASE_VALIDATOR.validate_transition(
                release_config("released"),
                failures,
            )
        self.assertEqual(failures, [])

    def test_active_status_is_scoped_to_v051_declarations(self) -> None:
        contents = {
            "README.md": """
| Track | Version | State |
|---|---|---|
| Released baseline | `v0.5.0` | Released |
| Active target | `v0.5.1` | Integrity patch in development; no release claim |
""",
            "docs/roadmap.md": """
## v0.5.0

Status: released.

## v0.5.1 — Integrity Patch

Status: active development target.
""",
            "CHANGELOG.md": """
### v0.5.1 Integrity Patch

Status: development. No release is claimed.

### v0.5.0

Status: released.
""",
        }
        failures: list[str] = []

        RELEASE_VALIDATOR.validate_active_surface_status(
            release_config("development"),
            contents,
            failures,
        )
        self.assertEqual(failures, [])

        failures = []
        RELEASE_VALIDATOR.validate_active_surface_status(
            release_config("released"),
            contents,
            failures,
        )
        self.assertEqual(
            sorted(failures),
            [
                "RELEASE_STATUS_DECLARATION_MISMATCH:CHANGELOG.md",
                "RELEASE_STATUS_DECLARATION_MISMATCH:README.md",
                "RELEASE_STATUS_DECLARATION_MISMATCH:docs/roadmap.md",
            ],
        )


class AnnotatedTagBindingTests(unittest.TestCase):
    def git(self, root: Path, *arguments: str) -> str:
        completed = subprocess.run(
            ("git", "-C", str(root), *arguments),
            check=True,
            capture_output=True,
            text=True,
        )
        return completed.stdout.strip()

    def write_config(self, root: Path, status: str) -> None:
        path = root / "config" / "release.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(release_config(status), indent=2) + "\n",
            encoding="utf-8",
        )

    def test_released_evidence_commit_resolves_annotated_candidate_tag(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-state-") as temp:
            root = Path(temp)
            self.git(root, "init", "--quiet")
            self.git(root, "config", "user.name", "Release Tests")
            self.git(root, "config", "user.email", "release@example.invalid")
            self.git(root, "config", "commit.gpgsign", "false")

            self.write_config(root, "release-candidate")
            self.git(root, "add", "config/release.json")
            self.git(root, "commit", "--quiet", "-m", "release candidate")
            candidate = self.git(root, "rev-parse", "HEAD")

            self.write_config(root, "released")
            self.git(root, "add", "config/release.json")
            self.git(root, "commit", "--quiet", "-m", "final release")
            final = self.git(root, "rev-parse", "HEAD")
            self.assertNotEqual(candidate, final)

            pre_tag_text = checklist(
                "released",
                candidate=candidate,
                final_commit=RELEASE_VALIDATOR.DERIVED_FINAL,
                gates_pass=True,
                publication=False,
            )
            failures: list[str] = []
            with mock.patch.object(RELEASE_VALIDATOR, "ROOT", root):
                RELEASE_VALIDATOR.validate_tag_binding(
                    release_config("released"),
                    pre_tag_text,
                    failures,
                )
            self.assertEqual(failures, [])

            self.git(root, "tag", "-a", "v0.5.1", "-m", "v0.5.1", final)
            self.assertEqual(
                self.git(root, "rev-parse", "v0.5.1^{commit}"),
                final,
            )

            evidence_path = root / "release-evidence.txt"
            evidence_path.write_text("published\n", encoding="utf-8")
            self.git(root, "add", "release-evidence.txt")
            self.git(root, "commit", "--quiet", "-m", "release evidence")
            evidence = self.git(root, "rev-parse", "HEAD")
            self.assertNotEqual(final, evidence)

            text = checklist(
                "released",
                candidate=candidate,
                final_commit=final,
                gates_pass=True,
            )
            failures = []
            with mock.patch.object(RELEASE_VALIDATOR, "ROOT", root):
                RELEASE_VALIDATOR.validate_tag_binding(
                    release_config("released"),
                    text,
                    failures,
                )
            self.assertEqual(failures, [])

            moved_record = checklist(
                "released",
                candidate=candidate,
                final_commit=EVIDENCE_SHA,
                gates_pass=True,
            )
            failures = []
            with mock.patch.object(RELEASE_VALIDATOR, "ROOT", root):
                RELEASE_VALIDATOR.validate_tag_binding(
                    release_config("released"),
                    moved_record,
                    failures,
                )
            self.assertIn("RELEASE_TAG_COMMIT_MISMATCH:v0.5.1", failures)


if __name__ == "__main__":
    unittest.main()
