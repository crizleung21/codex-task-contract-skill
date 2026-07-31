# Schema Design

Status: `0.5.0-draft` schema documentation retained by the active v0.5.1
integrity patch.

The schemas in `schemas/` describe the structural expectations for task contracts, Loop Contract Mode, subagent delegation contracts, expected fixture outputs, and local plugin package invariants.

These schemas are draft artifacts. They are not v1.0.0 frozen public contracts and should not be represented as official Codex or plugin marketplace schemas.

## Schema Files

| File | Purpose |
|---|---|
| `schemas/task-contract.schema.json` | Draft structure for Compact, Full, and Loop task contract outputs. |
| `schemas/loop-contract.schema.json` | Draft structure for Loop Contract Mode fields, Loop Log, stop conditions, escalation triggers, and approval gates. |
| `schemas/subagent-contract.schema.json` | Draft structure for multi-agent subagent delegation contract metadata. |
| `schemas/expected-output.schema.json` | Draft structure for expected fixture and snapshot expectation metadata. |
| `schemas/plugin-local-invariants.schema.json` | Draft local-only plugin package invariant schema. |

## Design Principles

1. Preserve and strengthen the core behavior contract.
2. Validate structural invariants, not stylistic prose.
3. Keep schemas strict enough for maintainers and flexible enough for practical output variation.
4. Avoid official plugin schema compliance claims until an authoritative schema source is verified.
5. Centralize schema versioning through `config/release.json`.

## Mode Taxonomy

v0.5.0 normalizes the representation of task-contract modes from long arbitrary strings to a structured model:

- `base_mode` (enum): `"Compact Contract"`, `"Full Contract"`, `"Loop Contract Mode"`
- `modifiers` (array of enums): `"approval_gate"`, `"subagent_delegation"`

## Required Top-Level Schema Fields

Each schema should include:

- `$schema`
- `$id` (repository-local URI or file-relative identifier)
- `title`
- `description`
- `type`
- `required`
- `properties`

## Validation

Run:

```bash
python3 scripts/validate-schemas.py
```

The validator checks required schema files, JSON parsing, required top-level fields, object type, non-empty required fields, version consistency with `config/release.json`, and draft-status wording.

## Release Boundary

v0.5.0 refined draft schemas by normalizing mode taxonomy into `base_mode` and
`modifiers`, and by hardening subagent contract boundaries. v0.5.1 validates
the existing optional `schema_version` default without making it required or
changing accepted instance shape. Behavior conditionals and
`0.6.0-draft` belong to v0.6.0; v1.0.0 remains the appropriate target for a
stable external schema freeze.
