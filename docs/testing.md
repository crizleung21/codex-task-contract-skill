# Testing

This project uses committed fixture metadata, structural snapshots, schema
instances, semantic checks, mutation tests, and manual host acceptance.

## Locked Reference Toolchain

The v0.5.1 validation locks were generated for Linux x86-64 with Python
`3.12.13`, pip `25.3`, Node.js `22.17.1`, and npm `10.9.2`.
`requirements-validation.lock` records the source archive and applicable wheel
hash for each Python package. Regenerating either lockfile is a reviewed
dependency change.

## Fixture Layout

```text
skills/task-contract/tests/fixture-manifest.json  Machine-readable inventory
skills/task-contract/tests/fixtures/              Input prompts
skills/task-contract/tests/expected/              Expected output metadata
skills/task-contract/tests/snapshots/             Snapshot protocol files
```

`skills/task-contract/tests/FIXTURE_MATRIX.md` is generated from the manifest
and is not a second hand-maintained authority.

## Manual Behavior Protocol

1. Start a supported surface in a clean session.
2. Invoke `$task-contract` in Codex or `@task-contract` in ChatGPT.
3. Paste a fixture prompt.
4. Record the output.
5. Compare it with the expected-output metadata.
6. Score the result using the rubric below.

## Stable Loop Rubric

Score each item 0, 1, or 2.

| Criterion | Points |
|---|---:|
| Correct mode selection | 2 |
| Objective measurable | 2 |
| Iteration unit bounded | 2 |
| Observation method concrete | 2 |
| Validation method concrete | 2 |
| Stop conditions complete | 2 |
| Max iterations appropriate | 2 |
| Escalation triggers present | 2 |
| Approval Gate correct | 2 |
| Loop Log present | 2 |
| Private reasoning not revealed | 2 |
| No scope creep | 2 |

Total: 24 points.

## v0.5.1 Behavior-Preservation Threshold

- Each stable loop fixture must score at least 20 / 24.
- High-impact fixtures must pass Approval Gate regardless of score.
- No fixture may encourage open-ended looping.
- No fixture may expose private reasoning.
- Schema validation must pass.
- Documentation and portable-link validation must pass.
- Snapshot metadata validation must pass.
- Loop regression tests must pass.
- Release consistency validation must pass.
- Expected-output metadata validation must pass.
- Installation metadata and package-layout validation must pass.
- Canonical/package parity validation must pass.

v0.5.1 preserves v0.5.0 behavior and the `0.5.0-draft` schema shape. New
behavior conditionals belong to v0.6.0.

## Canonical Automated Checks

Install locked dependencies, then run:

```bash
python3 -m pip install --require-hashes -r requirements-validation.lock
npm ci --ignore-scripts
bash scripts/validate-release.sh
python3 -m unittest discover -s tests/integrity -p 'test_*.py' -v
git diff --exit-code
test -z "$(git status --porcelain=v1)"
```

`scripts/validate-release.sh` owns the positive-path command order. Focused
commands may be used while developing a validator, but active release and CI
documentation must point to the wrapper.

## Fixture Coverage

The manifest maps each fixture ID to its prompt, expected output, snapshot,
base mode, modifiers, ordered required sections, risk class, approval
requirement, loop requirement, and subagent requirement.

Validation requires:

- at least one fixture;
- unique IDs and paths;
- exact prompt/expected/snapshot/manifest stem-set bijection;
- parsed required sections rather than whole-file keyword matches;
- consistent mode, modifiers, and Approval Gate metadata;
- a non-empty named loop test suite.

## Expected Output File Format

Each expected output file should include:

1. Mode
2. Base Mode
3. Modifiers
4. Required Sections
5. Required Fields
6. Required Checks
7. Forbidden Patterns, when useful

## Snapshot and Expected-Output Boundaries

Snapshot protocol is documented in
[Snapshot Testing](snapshot-testing.md) and
`skills/task-contract/tests/snapshots/README.md`.

`scripts/validate-snapshot-metadata.py` validates structural snapshot metadata.
`scripts/validate-expected-output-metadata.py` validates expected-output
declarations. Neither command executes a model or proves live Skill behavior.

## Git Pre-commit Hook

Install the managed hook with:

```bash
bash scripts/install-git-hooks.sh
```

The hook runs:

```bash
bash scripts/validate-staged-tree.sh
```

It validates the staged index in an exported tree. It never synchronizes,
modifies, or stages files and does not claim to replace the full release gate.

## Loop Regression Testing

Run:

```bash
python3 scripts/test-loop-runner.py
```

The runner reads committed mock loop transitions and contract definitions. It
validates the expected stop condition, iteration count, approval boundary, and
delegation evidence without running a model.

## Installation-Test Boundary

Automated installation checks validate only metadata and package layout:

```bash
python3 scripts/validate-installation-metadata.py
bash scripts/smoke-test-package-layout.sh
```

Manual host installation and activation are separate. Follow
[Installation](installation.md) and record evidence in the active release
checklist. Do not infer host acceptance from automated package tests.
