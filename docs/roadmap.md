# Roadmap

## v0.1.0 — Task Contract MVP

Status: released.

- Canonical `task-contract` Skill.
- Auto-Skeleton.
- Task Optimizer.
- Compact Contract mode.
- Full Contract mode.
- Loop-aware Contract preview.
- Plugin package scaffold.
- Local marketplace metadata.
- Core docs.
- Manual fixtures.
- v0.1.0 release checklist.

## v0.2.0 — Stable Loop Contract Mode

Status: released.

- Stable loop state model.
- Expanded loop policy reference.
- Observation method reference.
- Stop condition reference.
- Escalation rule reference.
- Loop evaluation rubric.
- Compact, full, and shared loop templates.
- Stronger expected outputs.
- Loop fixture validator.
- Repository validator.
- Plugin package sync policy.
- v0.2.0 release checklist.

## v0.3.0 — Validation and Tooling

Status: released.

- GitHub Actions validation workflow.
- Draft task contract schema.
- Draft Loop Contract schema.
- Draft expected output schema.
- Draft local plugin invariant schema.
- Schema validator.
- Plugin package sync validator.
- Documentation validator.
- Snapshot protocol validator.
- Schema design documentation.
- Snapshot testing documentation.
- CI documentation.
- v0.3.0 release checklist.

## v0.4.0 — Core Subagent Delegation and Loop Validation

Status: released.

Release goal: integrate multi-agent subagent delegation support, incorporate loop regression testing in CI, centralize versioning, and complete snapshot test coverage.

- Centralized configuration file `config/release.json`.
- Upgraded task-contract Skill with multi-agent sub-contracting.
- Subagent contract markdown template and schema alignment.
- Behavior contract documentation `docs/behavior-contract.md`.
- Subagent delegation task fixture and expected output.
- Complete snapshot test coverage (12 files).
- Loop regression runner in CI.

## v0.5.0 — Behavior Validation, Mode Taxonomy, and Subagent Boundary Hardening

Status: tagged historical baseline.

Evidence:
[GitHub Release v0.5.0](https://github.com/crizleung21/codex-task-contract-skill/releases/tag/v0.5.0)
was published at `2026-06-28T06:47:02Z`. The immutable lightweight tag resolves
to `1f47e8bd676c56f7aeb07a8038a484e71587c71c`. The original checklist is
preserved as incomplete historical evidence.

Release goal: normalize contract mode taxonomy, implement semantic contract validation, centralize release target validation, verify installation with smoke testing, and harden subagent boundaries.

- Normalized contract mode taxonomy into `base_mode` and `modifiers`.
- Release consistency validator script to detect version target drift.
- Semantic contract validator to enforce behavior-level rules.
- Fixture coverage mapping with `FIXTURE_MATRIX.md`.
- Upgraded `subagent-contract.schema.json` with path, tool, evidence, merge, and failure boundaries.
- Hardened Subagent delegation policy and markdown templates.
- Installation smoke test script for packaging verification.

## v0.5.1 — Integrity Patch

Status: active release-candidate target.

Release goal: make validation, package parity, installation evidence,
portability, and release status trustworthy without changing public
task-contract behavior or the `0.5.0-draft` schema shape.

- Non-mutating CI and release validation.
- Staged-index pre-commit validation.
- Authoritative release configuration and evidence lifecycle.
- Non-vacuous fixture and schema validation.
- Portable documentation links and CWD-safe wrappers.
- Deterministic Markdown tooling.
- Package-layout truth separated from manual host acceptance.
- Historical release reconciliation.

## v0.6.0 — Behavior Hardening

Status: planned after v0.5.1 is released.

- Canonical machine-readable behavior matrix.
- Deterministic clarification, blocking, approval, resume, completion, stop,
  and escalation states.
- Gate-before-action enforcement.
- Actual Result and Deliverable execution path.
- Conditional schema alignment under `0.6.0-draft`.
- Template consolidation and honest subagent boundaries.
- Precise explicit-first activation and progressive disclosure.
- Reviewer-attested offline captured-output regression evidence.

## P2 — Future Only

P2 items do not block v0.5.1 or v0.6.0 unless separately approved:

- Live online model execution in CI and repeated statistical activation
  evaluation.
- Mutating-loop rollback, checkpoints, and idempotency framework.
- Time, token, and tool-call budgets.
- Contract IDs, revisions, and approval-provenance protocol.
- Nondeterministic-validation and flaky-test policy.
- Property-based contract testing.
- Contract Linter CLI and contract profile presets.
- Public marketplace publishing guide.
- Automated changelog generation.
- v1.0 behavior/schema freeze.
- General multi-skill orchestration.

## v1.0.0 — Stable Contract

Status: future.

- Freeze core output schema.
- Publish stable behavior spec.
- Provide migration notes.
- Add stable release examples.
