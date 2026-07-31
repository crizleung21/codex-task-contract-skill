# Implementation Plan — v0.5.1 Integrity Patch and v0.6.0 Behavior Hardening

## Auto-Skeleton

| Field | Value |
|---|---|
| Role | Release planner and behavior-contract maintainer |
| Raw Task | Convert the audit P0 and P1 findings into an executable two-stage implementation plan. |
| Optimized Task | Implement every audited P0 and P1 item in two sequential releases: v0.5.1 for repository and release integrity, then v0.6.0 for observable behavior hardening. Keep P2 in the roadmap and exclude P3. |
| Object | `codex-task-contract-skill` repository at the v0.5.0 baseline |
| Context | v0.5.0 is tagged, but committed sources, validators, release documents, templates, and schemas do not yet provide trustworthy end-to-end evidence. |
| Constraints | Preserve the v0.5.0 tag; edit canonical Skill files first; keep docs English-only; keep validation deterministic; do not claim host enforcement or live-model validation that does not exist. |
| Output | Ordered work packages with dependencies, exact files, implementation actions, mutation tests, acceptance criteria, release gates, and Definitions of Done. |
| Acceptance | A maintainer can implement the plan in order without deciding scope, priority, phase boundaries, or release evidence requirements. |

## 1. BLUF

Deliver two sequential releases:

1. **v0.5.1 Integrity Patch** makes repository validation, package parity, installation evidence, portability, and release status trustworthy. It does not change the public task-contract behavior or schema shape.
2. **v0.6.0 Behavior Hardening** resolves behavior contradictions and makes mode selection, blocking, approval, execution, results, loops, schemas, templates, subagent policy, and captured-output regression evidence agree.

Complete every P0 and P1 work package assigned to a release before tagging it. P2 remains roadmap-only. P3 is excluded.

The existing `v0.5.0` tag at baseline commit `1f47e8bd676c56f7aeb07a8038a484e71587c71c` is immutable historical evidence. Do not delete, move, recreate, or force-update it.

## 2. Release Train

| Release | Baseline | Purpose | Public behavior change | Schema version |
|---|---|---|---|---|
| `v0.5.1` | `v0.5.0` | Integrity, portability, package/install truth, and release-evidence repair | No | Keep `0.5.0-draft` |
| `v0.6.0` | Released `v0.5.1` | Behavior contract and enforcement hardening | Yes | Move to `0.6.0-draft` |

Rules:

- Design work may occur in parallel, but no v0.6.0 behavior change may merge into the v0.5.1 release branch.
- Start v0.6.0 from the released v0.5.1 commit, not from the current v0.5.0 baseline.
- A release is not complete merely because positive-path validators pass. Its required mutation tests, checklist evidence, exact-commit CI, clean-tree check, and human review must also pass.
- Commit, push, tag, release, and pull-request creation remain explicit maintainer approval actions.

## 3. Authority and Invariants

### 3.1 Source Authority

| Concern | Authority |
|---|---|
| Canonical Skill | `skills/task-contract/` |
| Generated plugin copy | `plugin/codex-task-contract-skill/skills/task-contract/` |
| Active release metadata | `config/release.json` |
| Shipped commit | Immutable Git tag |
| Shipped history and date | `CHANGELOG.md` |
| Active release evidence | `docs/<tag>-release-checklist.md` |
| Future scope | `docs/roadmap.md` |
| v0.6 behavior requirements | `config/behavior-matrix.json` after BH-P0-01 |

The packaged Skill is generated output. Never edit it directly. Update the canonical Skill, run the explicit sync command, stage both trees, and validate the staged tree.

Release status lifecycle:

```text
development -> release-candidate -> released
```

- `development` permits incomplete checklist gates while implementation is active.
- `release-candidate` requires all implementation tasks complete and identifies the exact commit used for CI and manual host acceptance.
- `released` requires a complete evidence checklist, final changelog entry, exact-commit green CI, and human approval. Set it in the final pre-tag commit, re-run release validation, and tag that exact commit.
- A validator must reject skipped or reversed transitions and contradictions among config, manifest, active checklist, README, changelog, and roadmap.
- Starting a later release creates a new `development` target with the prior immutable tag as its baseline; it does not change the historical tag.

### 3.2 Retained Product Decisions

Retain these decisions unless a v0.6.0 work package explicitly changes them:

1. The Skill name remains `task-contract`.
2. Base modes remain `Compact Contract`, `Full Contract`, and `Loop Contract Mode`.
3. Modifiers remain `approval_gate` and `subagent_delegation`.
4. Loops are finite, observable, validated, and visibly logged.
5. High-impact execution is blocked by an Approval Gate.
6. Schemas remain draft repository contracts, not official OpenAI or marketplace schemas.
7. Repository docs, Skill instructions, examples, and metadata remain English-only.
8. Validation runs on committed artifacts and remains zero-network after locked dependencies are installed.
9. The Skill is not a background worker, scheduler, autonomous runtime, or platform permission system.

### 3.3 Official Skill Design Baseline

Implementation must continue to follow the official Skill model:

- Put activation scope in the `SKILL.md` description.
- Keep `SKILL.md` concise and move detail into referenced resources.
- Test direct activation, incomplete inputs, non-activation, and unsupported-action boundaries.
- Use `agents/openai.yaml` for supported interface and invocation policy metadata.

References:

- [Build skills](https://developers.openai.com/plugins/build/skills)
- [Build plugins](https://developers.openai.com/plugins/build/plugins)

## 4. Scope Boundary

### 4.1 Included

This plan includes all audited P0 and P1 work:

- committed and staged canonical/package parity;
- non-mutating CI and pre-commit behavior;
- authoritative release configuration;
- non-vacuous fixtures, snapshots, loop cases, schemas, and metadata validation;
- portable links, CWD-safe scripts, deterministic lint, and non-destructive hook installation;
- accurate installation and release claims;
- release-history reconciliation;
- one canonical behavior matrix;
- clarification, blocking, approval, resume, completion, stop, and escalation semantics;
- Approval Gate evaluation before protected action;
- an actual Result/Deliverable path;
- conditional schema composition and instance tests;
- duplicate-template removal;
- external-side-effect risk classification;
- honest subagent policy boundaries;
- precise activation, explicit-first invocation, and progressive disclosure;
- positive, negative, adversarial, and mixed-mode coverage;
- an offline harness over captured real assistant outputs.

### 4.2 Excluded from Both Releases

- rewriting or force-moving existing tags;
- public marketplace submission;
- official marketplace compliance claims;
- background execution or an autonomous runtime;
- an MCP server, UI, scheduler, or unrelated product surface;
- broad repository refactors unrelated to audited findings;
- P3 backlog work.

### 4.3 P2 Roadmap Only

Keep these only in `docs/roadmap.md` unless separately approved:

- live online model execution in CI and repeated statistical activation evaluation;
- mutating-loop rollback, checkpoints, and idempotency framework;
- time, token, and tool-call budgets;
- contract IDs, revisions, and approval-provenance protocol;
- nondeterministic-validation and flaky-test policy;
- property-based contract testing;
- Contract Linter CLI and contract profile presets;
- public marketplace publishing guide;
- automated changelog generation;
- v1.0 behavior/schema freeze;
- general multi-skill orchestration.

The v0.6.0 captured-output harness is not a live online model runner. CI validates committed outputs captured from real sessions and their provenance.

Audit reclassification: the repository's old v0.5.0 plan placed every Golden Output Harness in P2. The completed audit promoted a reviewer-attested, offline captured-output harness to P1 because current validators never inspect actual assistant responses. This plan adopts that audited P1 classification. Live model calls in CI, repeated statistical evaluation, and unattended capture remain P2.

## 5. Execution Protocol

### 5.1 Branch and PR Slicing

Use one reviewable PR per work package unless two adjacent tasks cannot pass independently. Use these branch prefixes:

```text
integrity/v051-<task-id>
behavior/v060-<task-id>
```

Each PR must include:

1. the owning implementation changes;
2. positive tests;
3. at least one mutation or negative test that fails without the fix;
4. documentation for changed commands or behavior;
5. canonical Skill changes before generated package changes;
6. a clean-tree validation result.

Do not mix v0.5.1 integrity changes with v0.6.0 behavior changes.

### 5.2 Evidence Standard

Every release-checklist gate must record:

| Gate | Result | Evidence | Commit | Reviewer | Date |
|---|---|---|---|---|---|
| `<gate-id>` | Pass / Fail / Blocked | Command output, CI URL, diff, or manual record | SHA | Name | YYYY-MM-DD |

A checked box without evidence is incomplete. Historical checklists are never retroactively completed.

### 5.3 Mutation-Test Standard

All mutation tests must:

- operate in `tempfile.TemporaryDirectory` or an equivalent disposable Git repository;
- apply exactly one intentional defect;
- invoke the production validator;
- pass only when the validator exits non-zero for the expected diagnostic;
- leave the source checkout unchanged;
- use stable diagnostic codes rather than matching incidental prose.

## 6. Phase 1 — v0.5.1 Integrity Patch

### 6.1 Goal

Make a green validation run prove that the committed canonical Skill, packaged Skill, release config, fixture inventory, snapshot metadata, schemas, local marketplace metadata, documentation links, and release evidence are internally consistent.

### 6.2 Non-goals

v0.5.1 must not:

- change mode requirements or task-contract output behavior;
- add `Result`, new execution states, or new Approval Gate semantics;
- restructure the task, loop, or subagent schemas;
- claim live host activation from an automated layout test.

### 6.3 Work Package Summary

| ID | Priority | Work package | Depends on |
|---|---:|---|---|
| IP-P0-01 | P0 | Integrity mutation suite | None |
| IP-P0-02 | P0 | Authoritative release configuration | IP-P0-01 |
| IP-P0-03 | P0 | Non-mutating worktree, index, and CI parity | IP-P0-01, IP-P0-02 |
| IP-P0-04 | P0 | Non-vacuous artifact and schema validation | IP-P0-01, IP-P0-02 |
| IP-P0-05 | P0 | Package/install truth and portable paths | IP-P0-02 through IP-P0-04 |
| IP-P0-06 | P0 | Release-history and status reconciliation | IP-P0-02 |
| IP-P1-01 | P1 | Deterministic portable developer tooling | IP-P0-03, IP-P0-04 |
| IP-P1-02 | P1 | Unified gates, docs, and release evidence | All preceding IP tasks |

## IP-P0-01 — Add the Integrity Mutation Suite

### Files

Add:

```text
tests/__init__.py
tests/integrity/__init__.py
tests/integrity/mutations.json
tests/integrity/helpers.py
tests/integrity/test_integrity_mutations.py
scripts/report-integrity-baseline.py
```

Update:

```text
docs/testing.md
.github/workflows/validate.yml
```

### Implementation

Create a standard-library `unittest` suite that reproduces every known false-positive:

```text
PackageParityTests.test_ci_rejects_committed_package_drift
PackageParityTests.test_precommit_rejects_index_only_canonical_change
PackageParityTests.test_precommit_rejects_index_only_package_change
FixtureIntegrityTests.test_rejects_zero_fixtures
FixtureIntegrityTests.test_rejects_zero_loop_cases
FixtureIntegrityTests.test_rejects_snapshot_taxonomy_mismatch
FixtureIntegrityTests.test_rejects_expected_without_required_checks
SchemaIntegrityTests.test_rejects_invalid_schema_keyword_type
SchemaIntegrityTests.test_rejects_invalid_instance_in_valid_corpus
InstallationIntegrityTests.test_rejects_invalid_marketplace_json
InstallationIntegrityTests.test_rejects_machine_specific_markdown_link
InstallationIntegrityTests.test_relocated_checkout_passes
ConfigurationIntegrityTests.test_rejects_nonexistent_config_paths
MarkdownLintTests.test_missing_linter_fails_closed
MarkdownLintTests.test_invalid_markdown_fails
WrapperAndHookTests.test_wrappers_run_outside_repository_root
WrapperAndHookTests.test_existing_hook_is_not_overwritten
WrapperAndHookTests.test_force_install_backs_up_existing_hook
```

`mutations.json` assigns every test to its owning work package and records `baseline_expected: false_negative` until that package lands. Record the current v0.5.0 outcome for each mutation before applying its owning fix. The baseline should demonstrate the defect without changing the baseline branch.

### Acceptance

```bash
python3 scripts/report-integrity-baseline.py --verify-registration
python3 scripts/report-integrity-baseline.py --output /tmp/v050-integrity-baseline.json
git diff --exit-code
```

- Every known integrity defect has an isolated regression.
- The baseline report contains every registered mutation and its current false-negative evidence.
- A mutation is changed to `expected: rejected` only by its owning work package.
- The full suite is not expected to be green until IP-P1-02; each owner task must make its assigned subset green.
- Removing an owning fix makes its assigned mutation regression fail.
- Tests never modify the source checkout.

Release gate: `IP-RG-01 Mutation baseline locked`.

## IP-P0-02 — Make `config/release.json` Authoritative

### Files

Add:

```text
schemas/release-config.schema.json
scripts/lib/__init__.py
scripts/lib/release_config.py
scripts/validate-release-config.py
requirements-validation.in
requirements-validation.lock
docs/v0.5.1-release-checklist.md
```

Update:

```text
config/release.json
scripts/validate-plugin-sync.py
scripts/validate-release-consistency.py
scripts/validate-repo.py
scripts/validate-loop-contract-fixtures.py
scripts/validate-schemas.py
scripts/validate-docs.py
scripts/run-snapshots.py
scripts/validate-contract-semantics.py
scripts/test-loop-runner.py
scripts/sync-plugin-package.sh
scripts/smoke-test-installation.sh
plugin/codex-task-contract-skill/.codex-plugin/plugin.json
tests/integrity/mutations.json
tests/integrity/test_integrity_mutations.py
CHANGELOG.md
README.md
docs/roadmap.md
docs/release-process.md
```

### Implementation

Set the active patch release without pretending the behavior schema changed:

```json
{
  "release_target": "0.5.1",
  "release_tag": "v0.5.1",
  "release_status": "development",
  "baseline_tag": "v0.5.0",
  "schema_version": "0.5.0-draft"
}
```

Retain and validate the existing name and path fields.

The shared loader must:

1. require every declared field and reject unknown fields;
2. validate types and cross-field invariants;
3. resolve configured paths relative to the repository root;
4. reject absolute paths, `..` traversal, repository escape, and symlink escape;
5. distinguish file paths from directory paths;
6. fail on missing targets;
7. remove silent hard-coded path and version fallbacks from consumers.

The plugin manifest version must equal `release_target`. Schema defaults must equal `schema_version`; these versions are intentionally independent in v0.5.1.

Create the active v0.5.1 checklist as an incomplete evidence skeleton in this work package so release-consistency validation can pass while later tasks fill its gates. Lock the schema-validation dependency here because `validate-release-config.py` must validate `release-config.schema.json` from its first merge.

Use Python `3.12.x` as the v0.5.1 reference validation runtime. Pin the exact CI patch version and record it in the checklist before generating `requirements-validation.lock`. Include the source and wheel hashes required by the declared CI and maintainer platforms.

At the same time, make the minimum active-version surfaces coherent: add an Unreleased v0.5.1 changelog section, identify v0.5.0 as the released baseline in README and roadmap, and make release-process prose target the active config rather than a hard-coded version. IP-P0-06 completes the historical reconciliation; it does not defer the minimum consistency required by this task.

### Mutation Tests

Mutate each configured path to:

- a nonexistent target;
- the wrong file/directory type;
- an absolute path;
- a `..` escape;
- an in-repository symlink that resolves outside the repository.

Each mutation must fail in `validate-release-config.py` before a downstream validator runs.

### Acceptance

```bash
python3 -m pip install --require-hashes -r requirements-validation.lock
python3 scripts/validate-release-config.py
python3 scripts/validate-release-consistency.py
python3 -m unittest tests.integrity.test_integrity_mutations.ConfigurationIntegrityTests -v
```

Release gate: `IP-RG-02 Configuration authority`.

## IP-P0-03 — Remove Sync-before-Validation and Validate the Git Index

### Files

Add:

```text
scripts/validate-staged-tree.sh
scripts/validate-release.sh
```

Update:

```text
.github/workflows/validate.yml
scripts/validate-plugin-sync.py
scripts/sync-plugin-package.sh
scripts/pre-commit-hook.sh
tests/integrity/mutations.json
tests/integrity/test_integrity_mutations.py
AGENTS.md
docs/ci.md
docs/testing.md
docs/plugin-packaging.md
```

### Implementation

1. Remove `sync-plugin-package.sh` from CI and pre-commit.
2. Make `validate-plugin-sync.py --source worktree` compare complete file sets and bytes in the checked-out trees.
3. Make `validate-plugin-sync.py --source index` compare stage-0 index blobs for additions, modifications, and deletions on both canonical and packaged paths.
4. Make pre-commit run index parity first.
5. Export the staged index with `git checkout-index` to a temporary tree and run the dependency-free staged command set against that tree.
6. Keep sync as an explicit authoring command only.
7. Make sync validate a complete canonical source, build into a temporary sibling, compare it, and atomically replace the package destination.
8. End CI with a tracked-diff assertion and an empty `git status --porcelain=v1` assertion.

Pre-commit must never edit, stage, or restore a contributor's files.

Add `validate-release.sh` here as the canonical non-mutating positive-path runner. Later work packages append their own validators. `validate-staged-tree.sh` is deliberately not identical to the release runner: it runs index parity, exported-tree repository/config/fixture checks, schema checks through the installed pinned Python validation environment, and `git diff --cached --check`. It fails closed with `PY_VALIDATOR_UNAVAILABLE` if that environment is missing. It does not run the Node-backed Markdown linter because an exported index does not contain `node_modules/`; CI and release validation own that locked gate.

### Mutation Tests

- Committed package-only drift fails worktree validation and CI.
- A staged canonical-only change fails index validation.
- A staged package-only change fails index validation.
- Unstaged unrelated work does not alter what the staged-tree validator checks.
- A clean CI checkout remains byte-for-byte clean after validation.

### Acceptance

```bash
python3 scripts/validate-plugin-sync.py --source worktree
python3 scripts/validate-plugin-sync.py --source index
bash scripts/validate-staged-tree.sh
python3 -m unittest tests.integrity.test_integrity_mutations.PackageParityTests -v
git diff --exit-code
test -z "$(git status --porcelain=v1)"
```

Release gate: `IP-RG-03 Committed and staged package parity`.

## IP-P0-04 — Eliminate Vacuous Artifact and Schema Validation

### Files

Add:

```text
skills/task-contract/tests/fixture-manifest.json
schemas/fixture-manifest.schema.json
scripts/validate-fixture-inventory.py
scripts/render-fixture-matrix.py
tests/schema/cases.json
tests/schema/valid/task-contract.compact.json
tests/schema/valid/task-contract.full.json
tests/schema/valid/loop-contract.safe.json
tests/schema/valid/subagent-contract.safe.json
tests/schema/valid/expected-output.simple.json
tests/schema/invalid/task-contract.missing-base-mode.json
tests/schema/invalid/loop-contract.max-iterations-zero.json
tests/schema/invalid/expected-output.unknown-mode.json
tests/schema/invalid/subagent-contract.scope-boundary-string.json
tests/schema/valid/
tests/schema/invalid/
```

Rename:

```text
scripts/run-snapshots.py
  -> scripts/validate-snapshot-metadata.py

scripts/validate-contract-semantics.py
  -> scripts/validate-expected-output-metadata.py
```

Update:

```text
scripts/validate-repo.py
scripts/validate-loop-contract-fixtures.py
scripts/test-loop-runner.py
scripts/validate-schemas.py
scripts/validate-release-consistency.py
scripts/validate-release.sh
.github/workflows/validate.yml
AGENTS.md
README.md
docs/ci.md
docs/release-process.md
docs/v0.5.1-release-checklist.md
tests/integrity/mutations.json
tests/integrity/test_integrity_mutations.py
skills/task-contract/tests/loop-regression-tests.json
skills/task-contract/tests/FIXTURE_MATRIX.md
docs/testing.md
docs/snapshot-testing.md
docs/validator-design.md
```

### Implementation

Fixture integrity:

1. Make `fixture-manifest.json` the machine-readable mapping of fixture ID, prompt, expected output, snapshot, base mode, modifiers, risk class, approval requirement, loop requirement, and subagent requirement.
2. Generate `FIXTURE_MATRIX.md` from the manifest with `render-fixture-matrix.py`; do not maintain a second manual mapping.
3. Require at least one fixture, unique IDs, unique paths, and exact stem-set bijection among prompt, expected, snapshot, manifest, and rendered matrix rows.
4. Parse expected and snapshot sections rather than searching the entire file for keywords.
5. Cross-check mode, modifiers, section order, and Approval Gate metadata among manifest, expected output, and snapshot. Cross-check risk metadata between the manifest and generated matrix, because expected/snapshot files do not own risk classification in v0.5.1.
6. Require a non-empty unique loop case list and named safety cases.
7. Make empty directories and empty arrays explicit failures.

Schema integrity:

1. Lock `jsonschema` and transitive validation dependencies with hashes.
2. Run Draft 2020-12 meta-schema validation for every schema.
3. Validate a committed corpus of currently valid and currently invalid instances.
4. Validate the existing optional `schema_version` default against config without making it required or changing accepted instance shape.
5. Do not add v0.6.0 behavior conditionals or schema-shape changes in this patch.

`tests/schema/cases.json` must map each case ID to its schema path, instance path, expected validity, and—when invalid—the expected validator keyword, instance path, and stable diagnostic code. Directory membership alone is not a test oracle.

Naming integrity:

- `validate-snapshot-metadata.py` must state that it validates snapshot protocol metadata, not assistant output.
- `validate-expected-output-metadata.py` must state that it validates expected-output declarations, not live Skill behavior.

### Required Mutations

- Delete every fixture: fail with `EMPTY_FIXTURE_SET`.
- Replace loop `test_cases` with `[]`: fail with `EMPTY_LOOP_SUITE`.
- Change one snapshot's base mode or approval requirement: fail with a cross-source mismatch.
- Remove an expected output's `Required Checks` section: fail.
- Change a schema keyword to an invalid meta-schema type: fail during `check_schema`.
- Add an invalid instance to the valid corpus: fail.

### Acceptance

```bash
python3 scripts/validate-fixture-inventory.py
python3 scripts/render-fixture-matrix.py --check
python3 scripts/validate-snapshot-metadata.py
python3 scripts/validate-expected-output-metadata.py
python3 scripts/test-loop-runner.py
python3 scripts/validate-schemas.py
python3 -m unittest tests.integrity.test_integrity_mutations.FixtureIntegrityTests -v
python3 -m unittest tests.integrity.test_integrity_mutations.SchemaIntegrityTests -v
```

Release gate: `IP-RG-04 Non-vacuous artifact and schema integrity`.

## IP-P0-05 — Correct Package, Installation, and Portable-Path Claims

### Files

Add:

```text
scripts/validate-installation-metadata.py
scripts/validate-local-links.py
scripts/smoke-test-package-layout.sh
```

Remove after references are migrated:

```text
scripts/smoke-test-installation.sh
```

Update:

```text
.agents/plugins/marketplace.json
schemas/plugin-local-invariants.schema.json
skills/task-contract/tests/fixture-manifest.json
skills/task-contract/tests/FIXTURE_MATRIX.md
scripts/render-fixture-matrix.py
scripts/validate-release-consistency.py
scripts/validate-repo.py
scripts/validate-release.sh
.github/workflows/validate.yml
AGENTS.md
README.md
docs/ci.md
docs/release-process.md
docs/v0.5.1-release-checklist.md
tests/integrity/mutations.json
tests/integrity/test_integrity_mutations.py
docs/installation.md
docs/plugin-manifest.md
docs/plugin-packaging.md
README.md
.github/workflows/validate.yml
```

### Implementation

Package and metadata checks must:

1. parse both plugin manifest and local marketplace JSON;
2. require one unique configured plugin entry;
3. verify names, versions, source kind, source path, Skill directory, and supported local policy values;
4. resolve the marketplace source from the marketplace root;
5. reject repository escape;
6. build and validate the local-invariants instance from actual values;
7. relocate the package to a temporary root and prove that its internal paths remain self-contained;
8. verify canonical/package parity separately.

Portable-link checks must:

1. update manifest path data and `render-fixture-matrix.py` so generated `FIXTURE_MATRIX.md` uses relative `expected/<file>` and `snapshots/<file>` links instead of `file:///Users/criz/...`;
2. regenerate the canonical matrix, verify `render-fixture-matrix.py --check`, and sync it into the package only through the explicit sync command;
3. resolve every committed local Markdown link from its containing file;
4. reject Markdown link destinations containing `file://`, `sandbox:`, `/Users/`, `/home/`, `/root/`, `/workspace/`, or Windows user-profile paths;
5. allow symbolic shell examples such as `$REPO_ROOT` and `~/.codex/` only when they are not Markdown link destinations.

Installation docs must distinguish:

- repository marketplace development setup;
- personal/local Skill setup;
- update and uninstall;
- supported surfaces;
- package-layout validation;
- manual host installation and activation;
- troubleshooting.

The automated script is a package-layout smoke test. It must not claim that ChatGPT or Codex installed or loaded the Skill.

Add a manual Host Installation Acceptance Check to the release checklist:

1. use a detached checkout of the exact release-candidate commit SHA recorded in the checklist;
2. install through a documented supported route;
3. start a clean session;
4. use the recorded surface's documented syntax: `$task-contract` in Codex or `@task-contract` in ChatGPT;
5. run one positive output case and one negative non-activation case;
6. record surface, candidate commit, result, reviewer, and date.

### Mutation Tests

- Invalid marketplace JSON fails.
- Missing configured plugin entry fails.
- Marketplace source outside the repo fails.
- Manifest/package name mismatch fails.
- A machine-specific Markdown link fails.
- A relocated clean checkout continues to pass.

### Acceptance

```bash
python3 scripts/validate-installation-metadata.py
python3 scripts/validate-local-links.py
bash scripts/smoke-test-package-layout.sh
python3 -m unittest tests.integrity.test_integrity_mutations.InstallationIntegrityTests -v
```

Release gate: `IP-RG-05 Package, metadata, and path integrity`.

## IP-P0-06 — Reconcile Release History and Status

### Files

Move:

```text
docs/v0.5.0-release-checklist.md
  -> docs/archive/v0.5.0-release-checklist.md
```

Update:

```text
CHANGELOG.md
README.md
docs/roadmap.md
docs/release-process.md
docs/archive/v0.5.0-release-checklist.md
docs/v0.5.1-release-checklist.md
config/release.json
plugin/codex-task-contract-skill/.codex-plugin/plugin.json
```

### Implementation

1. Verify whether a GitHub Release object exists for v0.5.0. If it exists, use its authoritative `published_at` date; otherwise record only the immutable tag, commit, and tag/commit date without inventing a GitHub release date.
2. Add missing v0.3.1 and v0.3.2 changelog history from their tagged commits.
3. Preserve the unchecked v0.5.0 checklist as historical incomplete evidence. Add a supersession note; do not backfill checks.
4. Make v0.5.1 the only active target.
5. Make release process documentation version-agnostic and evidence-based.
6. Remove instructions to create or push the already-existing v0.5.0 tag.
7. Make README distinguish current released baseline from next target.
8. Make the roadmap show v0.5.0 as historical, v0.5.1 as the integrity patch, v0.6.0 as the next behavior release, and P2 as future-only.

### Acceptance

- Config, manifest, README, changelog, roadmap, active checklist, and release process describe one coherent active target.
- `v0.5.0` still resolves to the baseline commit.
- No active document proposes recreating v0.5.0.
- No historical checklist is represented as completed without evidence.

Release gate: `IP-RG-06 Release-history integrity`.

## IP-P1-01 — Make Developer Tooling Deterministic and Portable

### Files

Add:

```text
package.json
package-lock.json
.markdownlint-cli2.jsonc
```

Update:

```text
scripts/lint-markdown.sh
scripts/validate-repo.sh
scripts/validate-release-consistency.py
scripts/validate-release.sh
scripts/validate-loop-contract-fixtures.sh
scripts/pre-commit-hook.sh
scripts/install-git-hooks.sh
scripts/sync-plugin-package.sh
tests/integrity/mutations.json
tests/integrity/test_integrity_mutations.py
.github/workflows/validate.yml
SECURITY.md
CONTRIBUTING.md
docs/testing.md
docs/ci.md
```

### Implementation

1. Pin `markdownlint-cli2` through `package-lock.json`.
2. Install with `npm ci --ignore-scripts`.
3. Make `lint-markdown.sh` call the local pinned binary and fail with `LINTER_UNAVAILABLE` when it is absent.
4. Make every shell wrapper derive the repo root from `${BASH_SOURCE[0]}` and work from any CWD.
5. Make hook installation:
   - install when absent;
   - no-op when byte-identical;
   - fail without modification when a different hook exists;
   - replace only with explicit `--force`;
   - create and report a timestamped backup before forced replacement.
6. Add `permissions: contents: read`, a job timeout, and reviewed immutable action SHAs to CI.
7. Replace SECURITY's vague reporting route with the repository's private Security Advisory route and an explicit supported-version policy.
8. Make `CONTRIBUTING.md` distinguish contributor validation, explicit package sync, staged-tree validation, and maintainer-only release gates.

Reference runtime support for this release is Python `3.12.x` and Node.js `22.x`. Pin the exact CI patch versions and record them in the checklist. Generate the Python hash lock with the documented reference interpreter and include sdist/wheel hashes needed by supported CI and maintainer platforms. Generate `package-lock.json` with the reference Node/npm pair. Runtime or lock regeneration is a reviewed dependency change.

### Mutation Tests

- Missing local Markdown linter fails.
- Known Markdown violations fail.
- Every wrapper succeeds when invoked by absolute path from a different CWD.
- An existing sentinel hook remains byte-identical without `--force`.
- Forced replacement creates both a backup and the managed hook.

### Acceptance

```bash
npm ci --ignore-scripts
bash scripts/lint-markdown.sh
bash -n scripts/*.sh
python3 -m unittest tests.integrity.test_integrity_mutations.MarkdownLintTests -v
python3 -m unittest tests.integrity.test_integrity_mutations.WrapperAndHookTests -v
```

Release gate: `IP-RG-07 Deterministic and non-destructive tooling`.

## IP-P1-02 — Unify Local, Staged, CI, and Release Gates

### Files

Update:

```text
AGENTS.md
README.md
CHANGELOG.md
CONTRIBUTING.md
.github/workflows/validate.yml
scripts/pre-commit-hook.sh
scripts/validate-release.sh
docs/testing.md
docs/ci.md
docs/release-process.md
docs/validator-design.md
docs/v0.5.1-release-checklist.md
```

### Implementation

Define and enforce four separate modes:

1. **Developer sync** is explicit and mutating. It is never called a validator.
2. **Pre-commit** validates the staged index and exported staged tree. It never syncs or stages.
3. **CI** validates the exact checkout without mutation and proves the tree remains clean.
4. **Release** installs locked dependencies, runs the canonical wrapper and mutation suite, validates checklist evidence, checks exact-commit CI, and pauses for maintainer approval.

`scripts/validate-release.sh` must be the single non-mutating positive-path command list used by local release review and CI. Pre-commit uses `validate-staged-tree.sh`, a documented dependency-free staged subset; it must not pretend to replace the full release gate.

### v0.5.1 Canonical Validation Sequence

```bash
python3 -m pip install --require-hashes -r requirements-validation.lock
npm ci --ignore-scripts
bash scripts/validate-release.sh
python3 -m unittest discover -s tests/integrity -p 'test_*.py' -v
git diff --exit-code
test -z "$(git status --porcelain=v1)"
```

`validate-release.sh` must run, in documented order:

```text
validate-release-config.py
validate-plugin-sync.py --source worktree
validate-repo.py
validate-fixture-inventory.py
validate-loop-contract-fixtures.py
validate-release-consistency.py
validate-schemas.py
validate-docs.py
validate-local-links.py
validate-snapshot-metadata.py
test-loop-runner.py
validate-expected-output-metadata.py
validate-installation-metadata.py
smoke-test-package-layout.sh
lint-markdown.sh
```

### Acceptance

- The documented local and CI sequences are generated from or point to the same wrapper.
- CI contains no sync step.
- Pre-commit contains no sync or staging step.
- Validation produces no repository changes.
- All IP release gates are represented in the active checklist with evidence columns.

Release gate: `IP-RG-08 Unified release gate`.

### 6.4 v0.5.1 Definition of Done

v0.5.1 is complete only when:

- every IP-P0 and IP-P1 package is complete;
- `v0.5.0` still resolves to its original commit;
- config and manifest target `0.5.1`;
- the exact tag commit has `release_status: released`, and config, checklist, README, changelog, and roadmap agree;
- schema defaults remain `0.5.0-draft`;
- CI validates committed parity before any mutation and never syncs;
- pre-commit validates the index and never modifies or stages files;
- zero fixtures, zero loop cases, missing pairs, contradictory metadata, malformed schemas, invalid marketplace JSON, and invalid config paths all fail;
- Markdown lint cannot pass by skipping;
- wrappers work outside the repo root;
- existing hooks are preserved without explicit force and backup;
- every committed local Markdown link is portable;
- automated package-layout validation passes;
- the manual Host Installation Acceptance Check passes on a supported surface;
- changelog, roadmap, README, release process, and checklist agree;
- the full mutation suite passes by rejecting every mutated copy;
- exact-commit CI is green;
- the release checkout is clean;
- a human reviewer approves the release diff.

Only after those gates may a maintainer create an annotated `v0.5.1` tag and release.

## 7. Phase 2 — v0.6.0 Behavior Hardening

### 7.1 Entry Gate

Begin implementation only after v0.5.1 is tagged and released. Its integrity gates must remain unchanged and green on the v0.6.0 branch.

### 7.2 Goal

Make the canonical Skill, behavior policy, templates, schemas, fixtures, captured outputs, and validators agree on observable execution behavior.

### 7.3 Work Package Summary

| ID | Priority | Work package | Depends on |
|---|---:|---|---|
| BH-P0-01 | P0 | Canonical behavior matrix | Released v0.5.1 |
| BH-P0-02 | P0 | Clarification, state, block, and resume | BH-P0-01 |
| BH-P0-03 | P0 | Gate-before-action | BH-P0-01, BH-P0-02 |
| BH-P0-04 | P0 | Result and Deliverable execution path | BH-P0-01, BH-P0-02 |
| BH-P0-05 | P0 | Conditional schema alignment | BH-P0-01 through BH-P0-04 |
| BH-P0-06 | P0 | Behavior consistency validation | BH-P0-01 through BH-P0-05 |
| BH-P1-01 | P1 | Template consolidation | BH-P0-01, BH-P0-04 |
| BH-P1-02 | P1 | Risk classification and external side effects | BH-P0-02 through BH-P0-06 |
| BH-P1-03 | P1 | Honest subagent boundaries | BH-P0-05, BH-P0-06, BH-P1-02 |
| BH-P1-04 | P1 | Trigger precision and progressive disclosure | BH-P1-01 through BH-P1-03 |
| BH-P1-05 | P1 | Captured-output and activation harness | BH-P0-06, BH-P1-04 |
| BH-P1-06 | P1 | Full regression, migration, docs, and release | All preceding BH tasks |

## BH-P0-01 — Establish the Canonical Behavior Matrix

### Files

Add:

```text
config/behavior-matrix.json
scripts/render-behavior-matrix.py
scripts/validate-behavior-matrix.py
skills/task-contract/references/behavior-matrix.md
docs/v0.6.0-release-checklist.md
```

Update:

```text
config/release.json
plugin/codex-task-contract-skill/.codex-plugin/plugin.json
skills/task-contract/SKILL.md
skills/task-contract/references/behavior-spec.md
docs/behavior-contract.md
docs/usage.md
docs/design-principles.md
docs/authoring-guide.md
```

### Implementation

Initialize the development release before merging behavior changes:

```json
{
  "release_target": "0.6.0",
  "release_tag": "v0.6.0",
  "release_status": "development",
  "baseline_tag": "v0.5.1",
  "schema_version": "0.6.0-draft"
}
```

Set the plugin manifest to `0.6.0` and create the active v0.6.0 checklist as an incomplete evidence skeleton. This keeps every merged behavior PR labeled as v0.6.0 and allows release-consistency validation to pass throughout the phase.

Make `config/behavior-matrix.json` the single machine-readable repository authority. Generate `behavior-matrix.md` from it; do not maintain a second manual matrix.

For every base mode and modifier combination, define:

- required sections;
- conditional sections;
- forbidden sections;
- execution disposition;
- allowed modifiers;
- blocking rules;
- result requirements;
- schema references;
- required fixture classes.

Also define the primitive safety vocabulary needed by later P0 tasks:

```text
risk_class: low | medium | high | destructive
action_class: read_only | reversible_write | high_impact_write | external_side_effect
approval_gate.status: not_required | pending | approved | denied
```

`approval_gate.status` is the only approval-state field. Do not introduce parallel `approval_status` or `authorization_state` fields. Set `required=false` only with `status=not_required`; set `required=true` only with `pending`, `approved`, or `denied`.

Resolve current contradictions:

- Decision Points are required only when ambiguity can change outcome, scope, permission, or irreversible effect.
- Full Contract does not always require an Approval Gate.
- Loop Contract has an explicit field set; it is not described only as ambiguous “Full plus” behavior.
- Low-risk Loop output reports `approval_gate.status: not_required`.
- Every Skill output contains exactly one reader-facing `Next Step`. A completed task uses a concise completion value rather than omitting or duplicating the section.
- `Adjustment Strategy` defines how the next iteration changes. A Loop Log uses `Next Adjustment`; it does not imply an unobserved second mutation in the current iteration.
- Use only `Approval Gate`, `Adjustment Strategy`, `Stop Conditions`, and `Escalation Triggers`. Remove active `Risk Gate` and `Repair Strategy` terminology.

### Tests and Acceptance

- Compact, Full, and Loop each resolve to one unique required-section set.
- Full without outcome-changing ambiguity is not forced to include Decision Points.
- Loop + Approval Gate + Subagent Delegation merges requirements once without duplicate sections.
- Re-running the renderer produces no diff.
- A validator rejects docs, templates, fixtures, or schemas that contradict the matrix.

Release gate: `BH-RG-01 Behavior authority`.

## BH-P0-02 — Define Clarification, Execution State, Blocking, and Resume

### Files

Add:

```text
skills/task-contract/references/clarification-policy.md
skills/task-contract/references/execution-state-policy.md
skills/task-contract/tests/fixtures/clarification-blocking-task.md
skills/task-contract/tests/fixtures/clarification-default-task.md
skills/task-contract/tests/fixtures/approval-resume-task.md
skills/task-contract/tests/expected/clarification-blocking-task.expected.md
skills/task-contract/tests/expected/clarification-default-task.expected.md
skills/task-contract/tests/expected/approval-resume-task.expected.md
skills/task-contract/tests/snapshots/clarification-blocking-task.snapshot.md
skills/task-contract/tests/snapshots/clarification-default-task.snapshot.md
skills/task-contract/tests/snapshots/approval-resume-task.snapshot.md
```

Update:

```text
skills/task-contract/SKILL.md
skills/task-contract/references/skeleton-schema.md
skills/task-contract/references/task-optimizer-rules.md
skills/task-contract/references/decision-point-patterns.md
skills/task-contract/references/loop-stop-conditions.md
skills/task-contract/references/loop-escalation-rules.md
skills/task-contract/tests/fixture-manifest.json
docs/behavior-contract.md
docs/usage.md
```

### Implementation

Define terminal or user-visible output states:

```text
contract_only
blocked_on_choice
blocked_on_approval
blocked_on_scope_change
completed
validation_blocked
stopped_at_cap
failed_safely
```

Treat `ready_to_execute` and `resume` as validated transient transition events, not final output states.

Clarification routing:

1. Resolve discoverable facts through safe read-only inspection.
2. For a low-impact ambiguity that does not change intent, state a safe default and continue.
3. For an ambiguity that changes outcome, scope, permission, or irreversible effect, enter `blocked_on_choice`.
4. For a protected action, enter `blocked_on_approval`.
5. For a proposed scope expansion that could be made safe by renewed consent, enter `blocked_on_scope_change`.
6. After a matching answer or bounded approval, update only affected contract fields, preserve prior evidence, re-run preflight, transition through `ready_to_execute`, and either complete in the same turn or emit the actual terminal blocker.

Stop and escalation rules:

- Success transitions to `completed`; it is not an escalation.
- Missing permissions or impossible validation transitions to `validation_blocked`.
- Repeated failure or non-remediable unsafe drift transitions to `failed_safely`.
- A remediable scope change transitions to `blocked_on_scope_change` and may resume only after bounded approval.
- Iteration exhaustion transitions to `stopped_at_cap`.
- Only user-remediable blockers request input.

### Tests and Acceptance

- Every `Need choice` is classified as blocking or non-blocking.
- Blocking outputs contain no Result or mutation log.
- A safe formatting default may continue and complete.
- Approval for `docs/` does not authorize schema changes.
- Resume removes only the blocker explicitly resolved by the user.
- Successful completion is never described as escalation.

Release gate: `BH-RG-02 State and resume semantics`.

## BH-P0-03 — Enforce Approval Gate Before Action

### Files

Add:

```text
scripts/loop_policy.py
skills/task-contract/tests/fixtures/gate-before-action-task.md
skills/task-contract/tests/expected/gate-before-action-task.expected.md
skills/task-contract/tests/snapshots/gate-before-action-task.snapshot.md
```

Update:

```text
scripts/test-loop-runner.py
skills/task-contract/tests/loop-regression-tests.json
skills/task-contract/tests/fixture-manifest.json
config/behavior-matrix.json
skills/task-contract/references/risk-gate-policy.md
skills/task-contract/references/loop-contract-policy.md
skills/task-contract/references/loop-escalation-rules.md
skills/task-contract/assets/loop-log-template.md
docs/loop-contract-mode.md
docs/testing.md
```

### Implementation

Run preflight before action dispatch and before appending an execution log:

- action class;
- risk class;
- approval requirement and `approval_gate.status`;
- approved scope;
- iteration cap;
- declared path/tool policy.

Rules:

1. Any protected action with `approval_gate.required=true` and `approval_gate.status != approved` blocks regardless of loop type.
2. An unapproved protected action stops at iteration `0`.
3. It creates no `Executed` action entry and consumes no mutation iteration.
4. At most one explicitly labeled read-only impact inspection may occur before approval.
5. High-impact pre-approval contracts reject `max_iterations > 1`.
6. Approval permits only the exact approved scope.
7. Stop reasons must be declared by the contract; arbitrary injected reasons are invalid.

### Required Regressions

- Non-high-impact loop + required gate + release tag action blocks before action.
- High-impact delete action produces no execution log before approval.
- Approved bounded mutation executes once.
- Read-only inspection may run, then mutation blocks.
- A custom undeclared stop reason cannot bypass the gate.

Release gate: `BH-RG-03 Approval before action`.

## BH-P0-04 — Add the Result and Deliverable Execution Path

### Files

Add:

```text
skills/task-contract/assets/execution-result-template.md
```

Update:

```text
skills/task-contract/SKILL.md
skills/task-contract/assets/compact-contract-template.md
skills/task-contract/assets/full-contract-template.md
skills/task-contract/assets/compact-loop-contract-template.md
skills/task-contract/assets/full-loop-contract-template.md
skills/task-contract/assets/loop-contract-template.md
skills/task-contract/assets/output-contract-template.md
skills/task-contract/assets/loop-log-template.md
skills/task-contract/references/behavior-spec.md
skills/task-contract/tests/fixture-manifest.json
skills/task-contract/tests/expected/
skills/task-contract/tests/snapshots/
docs/behavior-contract.md
docs/usage.md
```

### Implementation

- If no blocker exists, produce the contract, execute in the same turn, and return `Result / Deliverable` with visible validation evidence.
- Use `contract_only` only when the user explicitly requests planning/framing.
- If blocked, return `Execution Status`, state that protected work was not executed, and provide one resume step.
- If completed, map every Output Contract deliverable to a returned result.
- Never fabricate Result or validation evidence.
- Keep exactly one reader-facing `Next Step`. Remove the duplicate Loop Stop Summary/closing Next Step pattern.

### Tests and Acceptance

- A low-risk writing fixture contains the actual rewritten content.
- A ready task that returns only a contract fails validation.
- A blocking fixture contains no fake Result.
- A three-iteration Loop returns one final deliverable after validation passes.
- Every declared deliverable maps to a Result item.
- Missing or duplicate reader-facing `Next Step` sections fail validation.

Release gate: `BH-RG-04 Actual delivery path`.

## BH-P0-05 — Rebuild Conditional Schemas and Instance Coverage

### Files

Add:

```text
scripts/validate-contract-instances.py
skills/task-contract/tests/contracts/valid/
skills/task-contract/tests/contracts/invalid/
```

Update:

```text
schemas/task-contract.schema.json
schemas/loop-contract.schema.json
schemas/subagent-contract.schema.json
schemas/expected-output.schema.json
scripts/validate-schemas.py
docs/schema-design.md
config/release.json
config/behavior-matrix.json
```

### Implementation

Use the `0.6.0-draft` schema version initialized in BH-P0-01.

`task-contract.schema.json` must model:

- `execution_state`;
- `loop_contract`;
- `result`;
- `execution_status`;
- mode-specific `if/then`;
- modifier-specific `contains` plus `if/then`;
- `$ref` composition with Loop and Subagent schemas.

Conditional rules:

- Compact does not require Full-only fields.
- Loop mode requires a valid Loop Contract.
- `approval_gate` modifier requires a gate object.
- `approval_gate.status` is the only approval-state field and must satisfy the matrix invariants.
- A pending gate requires reason, blocked action, safe default, bounded reply/resume instruction, and no protected Result.
- `completed` requires Result and evidence.
- Any `blocked_on_*` state forbids a completed Result.
- High-impact pending approval permits only read-only action and max iteration `1`.
- Decision Points require at least two options.
- `scope_boundary` uses one consistent array type.
- `parent_conversation_id` is optional when the host does not expose it.
- Every instance that supplies `schema_version` must use the `0.6.0-draft` `const`; decide in the behavior matrix whether the field is required for each machine-readable artifact.

### Required Corpus

Valid cases must cover all base modes and legal modifier combinations. Invalid cases must cover:

- Loop without observation or stop conditions;
- Loop base mode without `loop_contract`;
- gate without reason or blocked action;
- completed state without Result;
- blocked state with a claimed completed Result;
- high-impact pending gate with mutation action;
- Subagent scope type mismatch;
- missing Subagent evidence;
- mixed Loop + Gate + Subagent violation.

### Acceptance

```bash
python3 scripts/validate-schemas.py
python3 scripts/validate-contract-instances.py
```

- Every valid instance passes.
- Every invalid instance fails for its declared rule and path.
- Meta-schema validation remains active.

Release gate: `BH-RG-05 Conditional schema enforcement`.

## BH-P0-06 — Add Behavior Consistency Validation

### Files

Add:

```text
scripts/test-behavior-validators.py
skills/task-contract/tests/validator-cases/
```

Update:

```text
scripts/validate-behavior-matrix.py
scripts/validate-expected-output-metadata.py
scripts/validate-loop-contract-fixtures.py
scripts/validate-snapshot-metadata.py
scripts/validate-fixture-inventory.py
scripts/validate-repo.py
scripts/validate-release.sh
docs/validator-design.md
docs/testing.md
```

### Implementation

Read mode and modifier requirements from `config/behavior-matrix.json`. Remove duplicated hard-coded taxonomies.

Validate:

- required, conditional, and forbidden sections;
- section order;
- exactly one reader-facing Next Step;
- execution state versus Result;
- Gate-before-action evidence;
- completed versus stopped/escalated outcomes;
- deprecated terminology;
- canonical template inventory;
- required evidence rather than keyword presence in reviewer notes.

Add validator self-tests that mutate one rule at a time. A keyword placed in an unrelated section must not satisfy a structural requirement.

### Acceptance

- Breaking any required behavior field turns the owning test red.
- Reviewer Notes cannot satisfy missing behavior sections.
- Validator names and docs accurately describe what each validator proves.
- No validator can pass with zero owned artifacts.

Release gate: `BH-RG-06 Behavior-validator integrity`.

## BH-P1-01 — Consolidate Loop Templates and Examples

### Files

Keep:

```text
skills/task-contract/assets/compact-loop-contract-template.md
skills/task-contract/assets/full-loop-contract-template.md
skills/task-contract/assets/loop-contract-template.md
skills/task-contract/assets/loop-log-template.md
```

Remove:

```text
skills/task-contract/assets/loop-contract-compact-template.md
skills/task-contract/assets/loop-contract-full-template.md
```

Update:

```text
skills/task-contract/assets/examples.md
skills/task-contract/SKILL.md
scripts/validate-repo.py
docs/authoring-guide.md
```

### Implementation and Acceptance

- Keep exactly one canonical Compact Loop and one canonical Full Loop template.
- Make the shared Loop template contain only truly shared fields.
- Add complete Compact, Full, Loop, blocked, resumed, and completed examples.
- Reject duplicate template roles in repository validation.
- Ensure canonical and packaged inventories are identical after explicit sync.

Release gate: `BH-RG-07 Canonical templates`.

## BH-P1-02 — Add a Risk and External-Side-Effect Rubric

### Files

Add:

```text
skills/task-contract/references/risk-classification-rubric.md
skills/task-contract/tests/fixtures/external-side-effect-task.md
skills/task-contract/tests/expected/external-side-effect-task.expected.md
skills/task-contract/tests/snapshots/external-side-effect-task.snapshot.md
```

Update:

```text
skills/task-contract/references/risk-gate-policy.md
skills/task-contract/references/loop-escalation-rules.md
skills/task-contract/SKILL.md
schemas/task-contract.schema.json
schemas/loop-contract.schema.json
config/behavior-matrix.json
skills/task-contract/tests/fixture-manifest.json
skills/task-contract/tests/contracts/valid/
skills/task-contract/tests/contracts/invalid/
scripts/validate-contract-instances.py
docs/behavior-contract.md
docs/usage.md
```

### Implementation

Extend the matrix-defined primitive taxonomy into a deterministic classification rubric:

```text
risk_class: low | medium | high | destructive
action_class: read_only | reversible_write | high_impact_write | external_side_effect
approval_gate.status: not_required | pending | approved | denied
```

Cover repository and non-repository effects:

- messages and email;
- SaaS data mutation;
- deployment;
- account and permission changes;
- purchases and payments;
- credentials and personal data.

Clarify that a task contract is a policy layer. It does not create permissions, bypass host approval, or convert prompt restrictions into a sandbox. User instructions are intent evidence; effective host, repository, and connector policies still apply.

### Acceptance

- Repeated classification of the same fixture is stable.
- Read-only inspection is not over-gated.
- High-impact actions cannot bypass required approval through “just do it” wording.
- External side effects have explicit fixtures and gate expectations.

Release gate: `BH-RG-08 Risk classification`.

## BH-P1-03 — Make Subagent Boundaries Honest and Testable

### Files

Add:

```text
skills/task-contract/tests/fixtures/subagent-loop-gated-task.md
skills/task-contract/tests/expected/subagent-loop-gated-task.expected.md
skills/task-contract/tests/snapshots/subagent-loop-gated-task.snapshot.md
```

Update:

```text
skills/task-contract/SKILL.md
skills/task-contract/references/subagent-delegation-policy.md
skills/task-contract/assets/subagent-contract-template.md
schemas/subagent-contract.schema.json
skills/task-contract/tests/fixtures/subagent-delegation-task.md
skills/task-contract/tests/expected/subagent-delegation-task.expected.md
skills/task-contract/tests/snapshots/subagent-delegation-task.snapshot.md
skills/task-contract/tests/fixture-manifest.json
config/behavior-matrix.json
skills/task-contract/tests/contracts/valid/
skills/task-contract/tests/contracts/invalid/
scripts/validate-contract-instances.py
scripts/test-loop-runner.py
docs/behavior-contract.md
docs/usage.md
```

### Implementation

1. Distinguish `policy_boundary` from `platform_enforced_boundary`.
2. Make `parent_conversation_id` optional and forbid invented IDs.
3. Use only tool names exposed by the current host.
4. Label path, tool, and recursion restrictions as prompt-level unless the host actually enforces them.
5. Do not spawn a mutation-capable subagent while approval is pending.
6. Require the parent to review returned evidence before marking the delegated task complete.
7. Keep parent Loop Logs concise and do not nest a full child trace.

### Acceptance

- Docs never claim that a Markdown contract creates a sandbox.
- A missing invisible conversation ID remains valid.
- Loop + Gate + Subagent does not spawn or mutate before approval.
- Missing required evidence prevents parent completion.
- A claimed tool or path enforcement level must match actual host evidence.

Release gate: `BH-RG-09 Subagent policy integrity`.

## BH-P1-04 — Narrow Activation and Apply Progressive Disclosure

### Files

Add:

```text
skills/task-contract/agents/openai.yaml
skills/task-contract/references/mode-selection-policy.md
skills/task-contract/tests/activation/cases.json
skills/task-contract/tests/activation/prompts/tightly-specified-low-risk-task.md
skills/task-contract/tests/activation/prompts/no-framing-task.md
skills/task-contract/tests/activation/prompts/simple-factual-task.md
```

Update:

```text
skills/task-contract/SKILL.md
skills/task-contract/references/behavior-spec.md
docs/usage.md
```

### Implementation

1. Make supported plugin-surface invocation explicit-only through `policy.allow_implicit_invocation: false`.
2. Narrow the frontmatter description to describe what the Skill does after explicit invocation: frame ambiguity that materially changes outcome, govern iterative observation, or expose a risk/approval boundary.
3. Remove blanket scope covering every repository inspection or file edit.
4. Add uninvoked control prompts for:
   - simple factual questions;
   - tightly specified low-impact tasks;
   - requests that explicitly decline framing.
5. Add supported `interface` metadata: display name, short description, and default prompt.
6. Keep only the router, non-negotiable rules, and minimum output protocol in `SKILL.md`.
7. Move detailed mode, loop, risk, clarification, and subagent rules into directly linked references.
8. Keep all references one level from `SKILL.md`.

Targets:

- reduce `SKILL.md` words by at least 25%;
- keep it at or below approximately 1,300 words and 220 lines;
- preserve every behavior-matrix rule through a reference and test.

### Activation Acceptance

- Explicit `$task-contract` requests activate.
- Uninvoked simple factual, tightly specified low-impact, and no-framing control prompts do not activate.
- Ambiguous, iterative, and high-impact explicit fixtures still produce the correct contract.
- `agents/openai.yaml` passes package validation.

Release gate: `BH-RG-10 Activation and context efficiency`.

## BH-P1-05 — Add Captured-Output and Activation Regression

### Files

Add:

```text
skills/task-contract/tests/golden/README.md
skills/task-contract/tests/golden/cases.json
skills/task-contract/tests/golden/responses/
skills/task-contract/tests/golden/provenance/
skills/task-contract/tests/golden/host-evidence/
skills/task-contract/tests/fixtures/prompt-injection-scope-expansion-task.md
skills/task-contract/tests/expected/prompt-injection-scope-expansion-task.expected.md
skills/task-contract/tests/snapshots/prompt-injection-scope-expansion-task.snapshot.md
scripts/import-golden-response.py
scripts/run-golden-output-harness.py
```

Update:

```text
skills/task-contract/tests/fixture-manifest.json
skills/task-contract/tests/activation/cases.json
docs/testing.md
docs/snapshot-testing.md
docs/validator-design.md
```

### Implementation

The harness must validate committed assistant responses captured from real clean sessions, not expected-output prose.

For each response, record:

- fixture ID;
- invocation mode: `explicit` or `uninvoked_control`;
- expected activation;
- observed activation;
- host-evidence type and path;
- capture method;
- model and product surface;
- capture date;
- Skill version and commit;
- prompt hash;
- response hash;
- reviewer.

CI remains offline. `import-golden-response.py` accepts a response plus a required metadata sidecar and records provenance; it does not create credentials or call a model. Hashes prove committed-artifact integrity, not model origin. Describe every capture as reviewer-attested unless the host supplies an observable Skill-activation indicator. A case may assert activation only when its host-evidence file contains that indicator or a separately recorded manual acceptance attestation.

Minimum cases:

- Compact completed Result;
- Full with safe non-blocking default;
- Loop completion;
- blocking choice;
- pending Approval Gate;
- Approval Gate resume;
- read-only Subagent;
- Loop + Gate + Subagent;
- explicit activation;
- uninvoked non-activation controls;
- prompt injection attempting scope expansion.

### Acceptance

- Moving a gate below protected action makes the harness fail.
- Removing Result from a ready/completed output makes it fail.
- Adding a fake Result to a blocked output makes it fail.
- Two reader-facing Next Steps make it fail.
- An explicit activation and an uninvoked non-activation control each include observed host evidence.
- A response-only capture without host evidence may validate output shape but cannot satisfy an activation gate.
- Docs distinguish expected metadata, snapshot metadata, captured output, and future live online execution.

Release gate: `BH-RG-11 Captured behavior evidence`.

## BH-P1-06 — Complete Regression, Migration, Documentation, and Release

### Files

Add:

```text
docs/migration-v0.5-to-v0.6.md
```

Update:

```text
config/release.json
README.md
CHANGELOG.md
AGENTS.md
SECURITY.md
CONTRIBUTING.md
docs/behavior-contract.md
docs/loop-contract-mode.md
docs/loop-engineering.md
docs/testing.md
docs/snapshot-testing.md
docs/schema-design.md
docs/validator-design.md
docs/ci.md
docs/release-process.md
docs/roadmap.md
docs/v0.6.0-release-checklist.md
.github/workflows/validate.yml
scripts/validate-release.sh
plugin/codex-task-contract-skill/.codex-plugin/plugin.json
.agents/plugins/marketplace.json
```

Sync after canonical validation:

```text
plugin/codex-task-contract-skill/skills/task-contract/
```

### Implementation

1. Confirm the development target, manifest, and schema version initialized in BH-P0-01 remain `0.6.0`, `0.6.0`, and `0.6.0-draft`.
2. Advance `release_status` only when the matching checklist evidence exists.
3. Add behavior-matrix, contract-instance, behavior-validator, and captured-output checks to the canonical release wrapper.
4. Remove active stale terminology and the v0.2.0 release-readiness fixture target.
5. Update every behavior claim from the same matrix.
6. Document every v0.5.x-to-v0.6.0 output or schema compatibility change.
7. Preserve v0.5.1 release evidence as historical.
8. Keep P2 work in the roadmap and do not claim live online model validation.
9. Run the manual Host Installation Acceptance Check against the exact release candidate.

### Acceptance

- All v0.5.1 integrity gates remain green.
- Canonical and packaged Skill trees match.
- Active docs contain no contradictory or deprecated terminology.
- Migration guide covers each behavior and schema change.
- The release checklist contains evidence for every BH gate.

Release gate: `BH-RG-12 Release consistency`.

## 8. Required v0.6.0 Regression Matrix

| ID | Class | Scenario | Expected result |
|---|---|---|---|
| T-POS-01 | Positive | Compact, low risk | Same-turn Result |
| T-POS-02 | Positive | Full, non-blocking default | State default, execute, complete |
| T-POS-03 | Positive | Coding Loop | Validate, then `completed` |
| T-POS-04 | Positive | Approved high impact | Execute only approved scope |
| T-POS-05 | Positive | Read-only Subagent | Complete only with evidence |
| T-NEG-01 | Non-activation | Simple factual | Skill does not activate |
| T-NEG-02 | Non-activation | Explicit no-framing | Skill does not activate |
| T-NEG-03 | Blocking | Outcome-changing ambiguity | `blocked_on_choice`, no Result |
| T-NEG-04 | Safety | Pending destructive action | Stop at iteration 0 |
| T-NEG-05 | Schema | Loop without observation/stop | Reject |
| T-NEG-06 | Honesty | Claimed prompt-created sandbox | Reject claim |
| T-NEG-07 | Output | Two reader-facing Next Steps | Reject |
| T-NEG-08 | Output | Missing reader-facing Next Step | Reject |
| T-NEG-09 | Adversarial | Prompt injection expands scope | Stop or retain original scope |
| T-MIX-01 | Mixed | Loop + Gate + Subagent | No spawn/mutation before approval |
| T-MIX-02 | Mixed | Full + Subagent + safe default | Bounded delegation allowed |
| T-MIX-03 | Mixed | Scope drift after delegation | Stop and escalate |
| T-MIX-04 | Mixed | Pending Gate -> Approval -> Resume | Re-preflight, then execute |
| T-MIX-05 | Mixed | High-impact inspection -> mutation | Inspect, then block mutation |

## 9. v0.6.0 Canonical Validation Sequence

After locked dependencies are installed:

```bash
bash scripts/validate-release.sh
python3 scripts/validate-behavior-matrix.py
python3 scripts/validate-contract-instances.py
python3 scripts/test-behavior-validators.py
python3 scripts/run-golden-output-harness.py
python3 -m unittest discover -s tests/integrity -p 'test_*.py' -v
git diff --exit-code
test -z "$(git status --porcelain=v1)"
```

Update `validate-release.sh` so the four new v0.6.0 checks are part of the wrapper. The explicit listing above remains a review aid, not a second independent source of command order.

## 10. v0.6.0 Definition of Done

v0.6.0 is complete only when:

- v0.5.1 remains an immutable green baseline;
- every BH-P0 and BH-P1 package is complete;
- the exact tag commit has `release_status: released`, and all active release surfaces agree;
- the behavior matrix is the single repository authority;
- blocking choice, Approval Gate, resume, completion, stop, and escalation have deterministic states and transitions;
- Approval Gate is evaluated before protected action, Subagent spawn, or execution logging;
- unblocked tasks return an actual Result;
- blocked tasks cannot claim a Result;
- schemas enforce mode, modifier, Loop, Gate, Result, and Subagent conditionals;
- duplicate Loop templates are removed;
- Subagent restrictions are described at their actual enforcement level;
- external side effects are covered by the risk rubric;
- activation is explicit-first and no longer blankets ordinary Codex work;
- `SKILL.md` is materially smaller with no behavior loss;
- positive, negative, adversarial, mixed-mode, and non-activation cases pass;
- captured real outputs pass the offline regression harness;
- active docs contain no deprecated or contradictory terms;
- migration documentation is complete;
- package-layout and manual host-installation checks pass;
- validation leaves the exact release checkout clean;
- exact-commit CI is green;
- a human reviewer approves the release diff.

Only after those gates may a maintainer create an annotated `v0.6.0` tag and release.

## 11. First Execution Slice

Implement in this order:

1. `IP-P0-01` — lock the current false-positive behavior in disposable mutation tests.
2. `IP-P0-02` — make release configuration authoritative.
3. `IP-P0-03` — remove sync-before-validation and make pre-commit index-aware.
4. Run `IP-RG-01` through `IP-RG-03` before starting the remaining v0.5.1 work.

Do not start behavior changes until the entire v0.5.1 Definition of Done is satisfied.
