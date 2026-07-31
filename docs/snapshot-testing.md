# Snapshot Testing

Status: `0.5.0-draft` snapshot protocol retained by v0.5.1.

Snapshot testing in this repository validates stable expected output structure, not exact natural-language prose.

The goal is to make release review easier by recording which sections, fields, checks, and forbidden patterns are expected for each fixture.

## Snapshot Scope

Snapshots may capture:

- expected base mode;
- expected modifiers;
- required sections;
- required Loop Contract fields;
- required Loop Log columns;
- approval requirements;
- forbidden open-ended loop patterns;
- reviewer notes.

Snapshots should not overfit exact wording unless a phrase is itself part of the behavior contract.

`fixture-manifest.json` owns each fixture's ordered `required_sections` list.
The expected-output and snapshot declarations must match that list exactly.

## Directory

```text
skills/task-contract/tests/snapshots/
```

Each expected fixture file must have a corresponding snapshot file.

Recommended naming:

```text
<fixture-name>.snapshot.md
```

Example:

```text
loop-debug-task.snapshot.md
```

## Review Rules

Snapshot changes require reviewer attention when they:

1. add or remove required sections;
2. change expected base mode or modifiers;
3. weaken approval gate requirements;
4. remove stop conditions;
5. remove escalation triggers;
6. change iteration cap expectations;
7. change forbidden open-ended loop patterns.

## Validation

Run:

```bash
python3 scripts/validate-snapshot-metadata.py
```

The validator checks that the snapshot policy exists, every manifest fixture
has a corresponding snapshot, required sections are present, and placeholder
content is absent. It validates metadata, not assistant output.

## Boundary

Snapshot metadata in v0.5.1 is a release-integrity aid. It is not a model
runner, live activation test, or manual host-installation result.

A reviewer-attested offline captured-output harness is planned for v0.6.0.
Live online execution and repeated statistical evaluation remain P2
future-only.
