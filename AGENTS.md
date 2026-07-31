# AGENTS.md

This repository contains one canonical Codex Skill: `task-contract`.

## Core Rule

Clarify before action. Preserve user intent, bound scope, define output, and
state acceptance criteria before execution.

## Release State

- Released baseline: `v0.5.0`.
- Active development target: `v0.5.1`.
- Behavior schema version for v0.5.1: `0.5.0-draft`.

Read authoritative release values from `config/release.json`. Do not infer a
release state from a filename, checklist heading, or plugin manifest alone.

## Canonical Source

Canonical Skill source lives under:

```text
skills/task-contract/
```

The generated plugin package copy lives under:

```text
plugin/codex-task-contract-skill/skills/task-contract/
```

Update canonical source first. Package synchronization is an explicit,
mutating developer action:

```bash
bash scripts/sync-plugin-package.sh
```

Never call synchronization a validator. Do not edit the generated package copy
directly unless repairing sync tooling or validated drift.

## Validation Modes

Keep these modes separate:

1. Developer sync updates the generated package copy.
2. Pre-commit validates the staged index and exported staged tree without
   syncing or staging files.
3. CI validates the exact checkout without mutation and proves the tree stays
   clean.
4. Release review installs locked dependencies, runs the canonical wrapper and
   mutation suite, records evidence, verifies exact-commit CI, and pauses for
   maintainer approval.

Run the dependency-free staged subset with:

```bash
bash scripts/validate-staged-tree.sh
```

Run the canonical non-mutating positive-path checks with:

```bash
bash scripts/validate-release.sh
```

For a release candidate, follow `docs/release-process.md` and the active
release checklist. Do not claim CI, manual host acceptance, clean-tree review,
or human approval without recorded evidence.

## Schema Policy

Schemas under `schemas/` remain `0.5.0-draft` for v0.5.1. They are not frozen
v1.0.0 public contracts and are not official plugin-schema compliance claims.
The v0.5.1 integrity patch must not change accepted task-contract behavior or
schema shape.

## CI Policy

CI must call `scripts/validate-release.sh`, must not synchronize or rewrite
files, and must end with tracked-diff and clean-status assertions. Do not tag a
release until exact-commit CI evidence is green.

## Snapshot Policy

Snapshot protocol files live under:

```text
skills/task-contract/tests/snapshots/
```

Snapshots validate expected structure, not exact prose, unless exact prose is
intentionally part of the behavior contract. The v0.5.1 validator is
`scripts/validate-snapshot-metadata.py`; it does not claim to execute a model.

## Approval Boundary

Pause for approval before broad repository changes, public behavior changes,
release metadata changes, dependency changes, file deletion, security posture
changes, large refactors, commits, pushes, tags, releases, pull requests, or
high-impact loop execution.

## Loop Boundary

Loop Contract Mode must use a finite max iteration count, visible observation
evidence, a validation method, stop conditions, escalation triggers, and a
concise Loop Log.

## Documentation Policy

Keep repository documentation and Skill instructions English-only. Keep local
Markdown links portable and relative to the document that contains them.

## Style

- Prefer precise, bounded edits.
- Update fixtures when behavior changes.
- Keep P2 expansion work in the roadmap.
- Preserve historical evidence without retroactively checking incomplete
  release gates.
