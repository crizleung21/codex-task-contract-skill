#!/usr/bin/env python3
"""Validate release identity, status transitions, gates, and CI contract."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

from lib.release_config import ReleaseConfigError, load_release_config

ROOT = Path(__file__).resolve().parents[1]
BASELINE_V050 = "1f47e8bd676c56f7aeb07a8038a484e71587c71c"
REQUIRED_GATES = {f"IP-RG-{number:02d}" for number in range(1, 9)}
ALLOWED_RESULTS = {"Pending", "Pass", "Fail", "Blocked"}
PLACEHOLDERS = {"", "Not recorded", "Pending"}
DERIVED_CANDIDATE = "Derived from release-candidate HEAD"
DERIVED_FINAL = "Derived from released HEAD"
ACTIVE_README_STATUS = {
    "development": re.compile(r"^.+ in development; no release claim$"),
    "release-candidate": re.compile(r"^.+ at release candidate; not released$"),
    "released": re.compile(r"^.+ released$"),
}
ACTIVE_ROADMAP_STATUS = {
    "development": "active development target.",
    "release-candidate": "active release-candidate target.",
    "released": "released.",
}
FULL_SHA = re.compile(r"^[0-9a-f]{40}$")
PUBLISHED_AT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
PINNED_ACTION = re.compile(r"^\s*uses:\s*[^@\s]+@[0-9a-f]{40}(?:\s+#.*)?$", re.MULTILINE)
UNPINNED_ACTION = re.compile(r"^\s*uses:\s*(\S+)", re.MULTILINE)
GATE_ROW = re.compile(
    r"^\|\s*`(?P<gate>IP-RG-\d{2})(?:\s+[^`]*)?`\s*"
    r"\|\s*(?P<result>[^|]+?)\s*"
    r"\|\s*(?P<evidence>[^|]+?)\s*"
    r"\|\s*(?P<commit>[^|]+?)\s*"
    r"\|\s*(?P<reviewer>[^|]+?)\s*"
    r"\|\s*(?P<date>[^|]+?)\s*\|$",
    re.MULTILINE,
)


def git_text(*args: str) -> str | None:
    process = subprocess.run(
        ["git", "-C", str(ROOT), *args],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    return process.stdout.strip() if process.returncode == 0 else None


def read_json_from_git(revision: str) -> dict | None:
    content = git_text("show", f"{revision}:config/release.json")
    if content is None:
        return None
    try:
        value = json.loads(content)
    except json.JSONDecodeError:
        return None
    return value if isinstance(value, dict) else None


def git_is_ancestor(ancestor: str, descendant: str) -> bool:
    process = subprocess.run(
        ["git", "-C", str(ROOT), "merge-base", "--is-ancestor", ancestor, descendant],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return process.returncode == 0


def prior_release_config(current: dict) -> dict | None:
    head = read_json_from_git("HEAD")
    if head != current:
        return head
    return read_json_from_git("HEAD^")


def validate_transition(current: dict, failures: list[str]) -> None:
    previous = prior_release_config(current)
    if previous is None:
        return
    current_status = current["release_status"]
    previous_target = previous.get("release_target")
    current_target = current["release_target"]
    if previous_target != current_target:
        if current_status != "development":
            failures.append("RELEASE_STATUS_NEW_TARGET_NOT_DEVELOPMENT")
        if previous.get("release_tag") != current["baseline_tag"]:
            failures.append("RELEASE_BASELINE_TRANSITION_MISMATCH")
        return
    previous_status = previous.get("release_status")
    allowed = {
        "development": {"development", "release-candidate"},
        "release-candidate": {"release-candidate", "released"},
        "released": {"released"},
    }
    if previous_status not in allowed:
        failures.append("RELEASE_STATUS_PREVIOUS_UNKNOWN")
    elif current_status not in allowed[previous_status]:
        failures.append(f"RELEASE_STATUS_TRANSITION:{previous_status}->{current_status}")


def table_value(text: str, field: str) -> str | None:
    pattern = re.compile(
        rf"^\|\s*{re.escape(field)}\s*\|\s*[^|]+\|\s*(?P<value>[^|]+?)\s*\|$",
        re.MULTILINE,
    )
    match = pattern.search(text)
    return match.group("value").strip() if match else None


def evidence_value(text: str, field: str) -> str | None:
    pattern = re.compile(
        rf"^\|\s*{re.escape(field)}\s*\|\s*(?P<value>[^|]+?)\s*\|$",
        re.MULTILINE,
    )
    match = pattern.search(text)
    return match.group("value").strip() if match else None


def plain_cell(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    if len(stripped) >= 2 and stripped.startswith("`") and stripped.endswith("`"):
        return stripped[1:-1].strip()
    return stripped


def validate_checklist(config, text: str, failures: list[str]) -> None:
    expected_identity = {
        "Release target": config["release_target"],
        "Release tag": config["release_tag"],
        "Baseline tag": config["baseline_tag"],
        "Baseline commit": BASELINE_V050 if config["baseline_tag"] == "v0.5.0" else None,
        "Schema version": config["schema_version"],
        "Release status": config["release_status"],
        "Python reference runtime": "3.12.13",
        "Node.js reference runtime": "22.17.1",
    }
    for field, expected in expected_identity.items():
        recorded = table_value(text, field)
        if recorded is None:
            failures.append(f"CHECKLIST_IDENTITY_MISSING:{field}")
        elif expected is not None and expected not in recorded:
            failures.append(f"CHECKLIST_IDENTITY_MISMATCH:{field}")

    rows = list(GATE_ROW.finditer(text))
    by_gate: dict[str, re.Match[str]] = {}
    for row in rows:
        gate = row.group("gate")
        if gate in by_gate:
            failures.append(f"CHECKLIST_GATE_DUPLICATE:{gate}")
        by_gate[gate] = row
        result = row.group("result").strip()
        if result not in ALLOWED_RESULTS:
            failures.append(f"CHECKLIST_GATE_RESULT_INVALID:{gate}")
        if result == "Fail":
            failures.append(f"CHECKLIST_GATE_RECORDED_FAILURE:{gate}")
        if result == "Pass":
            values = {
                "evidence": row.group("evidence").strip(),
                "commit": row.group("commit").strip(),
                "reviewer": row.group("reviewer").strip(),
                "date": row.group("date").strip(),
            }
            for field, value in values.items():
                if value in PLACEHOLDERS:
                    failures.append(f"CHECKLIST_PASS_EVIDENCE_MISSING:{gate}:{field}")
            if not FULL_SHA.fullmatch(values["commit"]):
                failures.append(f"CHECKLIST_PASS_COMMIT_INVALID:{gate}")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", values["date"]):
                failures.append(f"CHECKLIST_PASS_DATE_INVALID:{gate}")

    for gate in sorted(REQUIRED_GATES - set(by_gate)):
        failures.append(f"CHECKLIST_GATE_MISSING:{gate}")

    status = config["release_status"]
    candidate = plain_cell(table_value(text, "Candidate commit"))
    final_commit = plain_cell(table_value(text, "Final tag commit"))
    if status == "release-candidate":
        if candidate != DERIVED_CANDIDATE:
            failures.append("CHECKLIST_CANDIDATE_MUST_BE_HEAD_DERIVED")
        if final_commit not in PLACEHOLDERS:
            failures.append("CHECKLIST_FINAL_TAG_PREMATURE")
    if status == "released":
        exact_ci_commit = evidence_value(text, "Exact candidate commit")
        ci_url = evidence_value(text, "CI workflow URL")
        ci_result = evidence_value(text, "CI result")
        review_date = evidence_value(text, "Review date")
        release_url = evidence_value(text, "GitHub Release URL")
        published_at = evidence_value(text, "Published at")
        exact_final_commit = plain_cell(
            evidence_value(text, "Exact final release commit")
        )
        final_ci_url = evidence_value(text, "Final release CI workflow URL")
        final_ci_result = evidence_value(text, "Final release CI result")
        if candidate is None or not FULL_SHA.fullmatch(candidate):
            failures.append("CHECKLIST_CANDIDATE_COMMIT_INVALID")
        if final_commit != DERIVED_FINAL and (
            final_commit is None or not FULL_SHA.fullmatch(final_commit)
        ):
            failures.append("CHECKLIST_FINAL_COMMIT_INVALID")
        if final_commit == DERIVED_FINAL and exact_final_commit != DERIVED_FINAL:
            failures.append("CHECKLIST_FINAL_CI_COMMIT_MUST_BE_HEAD_DERIVED")
        if exact_ci_commit is None or not FULL_SHA.fullmatch(exact_ci_commit):
            failures.append("CHECKLIST_CI_COMMIT_INVALID")
        elif candidate is not None and exact_ci_commit != candidate:
            failures.append("CHECKLIST_CI_COMMIT_NOT_CANDIDATE")
        if (
            ci_url is None
            or not ci_url.startswith("https://github.com/")
            or "/actions/runs/" not in ci_url
        ):
            failures.append("CHECKLIST_CI_URL_INVALID")
        if ci_result is None or ci_result.lower() not in {"pass", "green", "success"}:
            failures.append("CHECKLIST_CI_RESULT_INVALID")
        if review_date is None or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", review_date):
            failures.append("CHECKLIST_REVIEW_DATE_INVALID")
        if candidate is not None and FULL_SHA.fullmatch(candidate):
            for gate in sorted(REQUIRED_GATES):
                row = by_gate.get(gate)
                if row is None or row.group("result").strip() != "Pass":
                    failures.append(f"CHECKLIST_RELEASED_GATE_NOT_PASS:{gate}")
                    continue
                if row.group("commit").strip() != candidate:
                    failures.append(f"CHECKLIST_GATE_COMMIT_NOT_CANDIDATE:{gate}")
        if final_commit != DERIVED_FINAL:
            if "Not recorded" in text or re.search(
                r"^- \[ \]",
                text,
                re.MULTILINE,
            ):
                failures.append("CHECKLIST_RELEASED_EVIDENCE_INCOMPLETE")
            if (
                release_url is None
                or not release_url.startswith("https://github.com/")
                or f"/releases/tag/{config['release_tag']}" not in release_url
            ):
                failures.append("CHECKLIST_RELEASE_URL_INVALID")
            if published_at is None or not PUBLISHED_AT.fullmatch(published_at):
                failures.append("CHECKLIST_PUBLISHED_AT_INVALID")
            if exact_final_commit != final_commit:
                failures.append("CHECKLIST_FINAL_CI_COMMIT_INVALID")
            if (
                final_ci_url is None
                or not final_ci_url.startswith("https://github.com/")
                or "/actions/runs/" not in final_ci_url
            ):
                failures.append("CHECKLIST_FINAL_CI_URL_INVALID")
            if final_ci_result is None or final_ci_result.lower() not in {
                "pass",
                "green",
                "success",
            }:
                failures.append("CHECKLIST_FINAL_CI_RESULT_INVALID")


def validate_tag_binding(config, text: str, failures: list[str]) -> None:
    """Bind release evidence to the immutable final release tag target."""

    status = config["release_status"]
    head_sha = git_text("rev-parse", "HEAD")
    tag_sha = git_text("rev-parse", f"{config['release_tag']}^{{commit}}")
    if status == "release-candidate":
        if tag_sha is not None:
            failures.append(f"RELEASE_TAG_PREMATURE:{config['release_tag']}")
        return
    if status != "released":
        return

    candidate = plain_cell(table_value(text, "Candidate commit"))
    final_commit = plain_cell(table_value(text, "Final tag commit"))
    if candidate is not None and FULL_SHA.fullmatch(candidate):
        if head_sha is None or not git_is_ancestor(candidate, head_sha):
            failures.append("RELEASE_CANDIDATE_NOT_ANCESTOR_OF_HEAD")
        candidate_config = read_json_from_git(candidate)
        if candidate_config is None:
            failures.append("RELEASE_CANDIDATE_CONFIG_UNREADABLE")
        else:
            expected = {
                "release_target": config["release_target"],
                "release_tag": config["release_tag"],
                "baseline_tag": config["baseline_tag"],
                "schema_version": config["schema_version"],
            }
            for field, value in expected.items():
                if candidate_config.get(field) != value:
                    failures.append(f"RELEASE_CANDIDATE_CONFIG_MISMATCH:{field}")
            if candidate_config.get("release_status") != "release-candidate":
                failures.append("RELEASE_CANDIDATE_STATUS_INVALID")

    if final_commit == DERIVED_FINAL:
        if tag_sha is not None and head_sha is not None and tag_sha != head_sha:
            failures.append(f"RELEASE_TAG_NOT_AT_FINAL_HEAD:{config['release_tag']}")
        return

    if tag_sha is None:
        failures.append(f"RELEASE_TAG_MISSING:{config['release_tag']}")
        return
    if final_commit is not None and FULL_SHA.fullmatch(final_commit) and tag_sha != final_commit:
        failures.append(f"RELEASE_TAG_COMMIT_MISMATCH:{config['release_tag']}")
    if head_sha is None or not git_is_ancestor(tag_sha, head_sha):
        failures.append(f"RELEASE_TAG_NOT_ANCESTOR_OF_HEAD:{config['release_tag']}")
    if (
        candidate is not None
        and FULL_SHA.fullmatch(candidate)
        and not git_is_ancestor(candidate, tag_sha)
    ):
        failures.append("RELEASE_CANDIDATE_NOT_ANCESTOR_OF_TAG")

    tagged_config = read_json_from_git(tag_sha)
    if tagged_config is None:
        failures.append(f"RELEASE_TAG_CONFIG_UNREADABLE:{config['release_tag']}")
        return
    expected = {
        "release_target": config["release_target"],
        "release_tag": config["release_tag"],
        "baseline_tag": config["baseline_tag"],
        "schema_version": config["schema_version"],
    }
    for field, value in expected.items():
        if tagged_config.get(field) != value:
            failures.append(f"RELEASE_TAG_CONFIG_MISMATCH:{field}")
    if tagged_config.get("release_status") != "released":
        failures.append("RELEASE_TAG_STATUS_NOT_RELEASED")


def target_section(text: str, heading: str) -> str | None:
    match = re.search(
        rf"^{re.escape(heading)}(?:[ \t]+[^\n]*)?$\n"
        r"(?P<body>.*?)(?=^##(?:#)?\s|\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )
    return match.group("body") if match else None


def validate_active_surface_status(
    config,
    contents: dict[str, str],
    failures: list[str],
) -> None:
    """Require the active target's own status declaration to match config."""

    status = config["release_status"]
    readme = contents["README.md"]
    readme_match = re.search(
        rf"^\|\s*Active target\s*\|\s*`{re.escape(config['release_tag'])}`\s*"
        r"\|\s*(?P<state>[^|]+?)\s*\|$",
        readme,
        re.MULTILINE,
    )
    if readme_match is None:
        failures.append("RELEASE_STATUS_DECLARATION_MISSING:README.md")
    elif not ACTIVE_README_STATUS[status].fullmatch(
        readme_match.group("state").strip()
    ):
        failures.append("RELEASE_STATUS_DECLARATION_MISMATCH:README.md")

    roadmap = contents["docs/roadmap.md"]
    roadmap_section = target_section(roadmap, f"## {config['release_tag']}")
    roadmap_match = (
        re.search(r"^Status:\s*(?P<state>[^\n]+)$", roadmap_section, re.MULTILINE)
        if roadmap_section is not None
        else None
    )
    if roadmap_match is None:
        failures.append("RELEASE_STATUS_DECLARATION_MISSING:docs/roadmap.md")
    elif roadmap_match.group("state").strip() != ACTIVE_ROADMAP_STATUS[status]:
        failures.append("RELEASE_STATUS_DECLARATION_MISMATCH:docs/roadmap.md")

    changelog = contents["CHANGELOG.md"]
    changelog_section = target_section(changelog, f"### {config['release_tag']}")
    changelog_match = (
        re.search(
            r"^Status:\s*(?P<state>development|release-candidate|released)\b",
            changelog_section,
            re.MULTILINE,
        )
        if changelog_section is not None
        else None
    )
    if changelog_match is None:
        failures.append("RELEASE_STATUS_DECLARATION_MISSING:CHANGELOG.md")
    elif changelog_match.group("state") != status:
        failures.append("RELEASE_STATUS_DECLARATION_MISMATCH:CHANGELOG.md")


def validate_workflow(text: str, failures: list[str]) -> None:
    required = (
        "permissions:",
        "contents: read",
        "fetch-depth: 0",
        "timeout-minutes:",
        "requirements-validation.lock",
        "npm ci --ignore-scripts",
        "bash scripts/validate-release.sh",
        "unittest discover",
        "git diff --exit-code",
        "git status --porcelain=v1",
    )
    for token in required:
        if token not in text:
            failures.append(f"CI_CONTRACT_MISSING:{token}")
    if "sync-plugin-package" in text:
        failures.append("CI_MUTATING_SYNC_PRESENT")
    for match in UNPINNED_ACTION.finditer(text):
        line = match.group(0)
        if not PINNED_ACTION.fullmatch(line):
            failures.append(f"CI_ACTION_NOT_PINNED:{match.group(1)}")


def main() -> int:
    failures: list[str] = []
    try:
        config = load_release_config(ROOT)
    except ReleaseConfigError as exc:
        print(f"FAIL: {exc}")
        return 1

    current = config.as_dict()
    validate_transition(current, failures)

    baseline_sha = git_text("rev-parse", f"{config['baseline_tag']}^{{commit}}")
    if config["baseline_tag"] == "v0.5.0" and baseline_sha != BASELINE_V050:
        failures.append("BASELINE_TAG_MOVED:v0.5.0")

    checklist_path = ROOT / "docs" / f"{config['release_tag']}-release-checklist.md"
    if not checklist_path.is_file():
        failures.append(f"ACTIVE_CHECKLIST_MISSING:{checklist_path.relative_to(ROOT)}")
    else:
        checklist = checklist_path.read_text(encoding="utf-8")
        validate_checklist(config, checklist, failures)
        validate_tag_binding(config, checklist, failures)

    active_surfaces = (
        ROOT / "README.md",
        ROOT / "CHANGELOG.md",
        ROOT / "docs" / "roadmap.md",
        ROOT / "docs" / "release-process.md",
    )
    surface_contents: dict[str, str] = {}
    for path in active_surfaces:
        if not path.is_file():
            failures.append(f"RELEASE_SURFACE_MISSING:{path.relative_to(ROOT)}")
            continue
        content = path.read_text(encoding="utf-8")
        surface_contents[path.relative_to(ROOT).as_posix()] = content
        if config["release_tag"] not in content:
            failures.append(f"RELEASE_SURFACE_TARGET_MISSING:{path.relative_to(ROOT)}")
        if config["baseline_tag"] not in content:
            failures.append(f"RELEASE_SURFACE_BASELINE_MISSING:{path.relative_to(ROOT)}")
    required_status_surfaces = {"README.md", "CHANGELOG.md", "docs/roadmap.md"}
    if required_status_surfaces <= surface_contents.keys():
        validate_active_surface_status(current, surface_contents, failures)

    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    for token in ("v0.3.1", "v0.3.2", "v0.5.0", "2026-06-28"):
        if token not in changelog:
            failures.append(f"CHANGELOG_HISTORY_MISSING:{token}")

    archive = ROOT / "docs" / "archive" / "v0.5.0-release-checklist.md"
    if not archive.is_file():
        failures.append("HISTORICAL_CHECKLIST_ARCHIVE_MISSING:v0.5.0")
    if (ROOT / "docs" / "v0.5.0-release-checklist.md").exists():
        failures.append("HISTORICAL_CHECKLIST_STILL_ACTIVE:v0.5.0")

    workflow_path = ROOT / ".github" / "workflows" / "validate.yml"
    if not workflow_path.is_file():
        failures.append("CI_WORKFLOW_MISSING")
    else:
        validate_workflow(workflow_path.read_text(encoding="utf-8"), failures)

    obsolete = (
        "scripts/run-snapshots.py",
        "scripts/validate-contract-semantics.py",
        "scripts/smoke-test-installation.sh",
    )
    for relative in obsolete:
        if (ROOT / relative).exists():
            failures.append(f"OBSOLETE_VALIDATOR_PRESENT:{relative}")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}")
        print(f"Release consistency validation failed: {len(failures)} issue(s).")
        return 1
    print("Release consistency validation passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
