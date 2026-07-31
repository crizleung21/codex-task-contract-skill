# Validator Design

This document records the local validation scope for the v0.5.1 integrity
patch.

Validators are deterministic repository checks. They are not a substitute for
host installation, exact-commit CI evidence, or human review.

## Configuration-Driven Validation

All validators read version targets, schema versions, status, and repository
paths through the shared loader for `config/release.json`. Hard-coded fallbacks
are prohibited.

`validate-release-config.py` validates the config schema, field types,
cross-field invariants, relative paths, path type, repository containment, and
target existence.

## Canonical Wrapper

`scripts/validate-release.sh` is the non-mutating positive-path authority for
local release review and CI. It calls focused validators in documented order.
CI and release docs must not duplicate an independent executable sequence.

The pre-commit hook uses `scripts/validate-staged-tree.sh`, an exported-index
subset. It does not synchronize, stage, or replace full release validation.

## Repository Validator

`validate-repo.py` should check:

- required file inventory;
- Skill metadata;
- plugin manifest local invariants;
- plugin version matches the configured release target;
- fixture inventory delegates to the machine-readable fixture manifest;
- template and schema inventory;
- active release checklist inventory;
- CI workflow and snapshot protocol inventory.

## Plugin Sync Validator

`validate-plugin-sync.py --source worktree` should check:

- canonical Skill directory exists;
- packaged Skill directory exists;
- file lists match;
- file contents match;
- drift paths are printed when mismatches exist.

It never synchronizes either tree.

## Fixture Inventory Validator

`validate-fixture-inventory.py` should:

- reject an empty fixture inventory;
- validate unique IDs and paths;
- require exact prompt/expected/snapshot/manifest bijection;
- validate required sections and metadata across sources;
- verify `FIXTURE_MATRIX.md` is generated from the manifest.

`validate-loop-contract-fixtures.py` and `test-loop-runner.py` validate the
non-empty named loop suite and its safety cases.

## Release Consistency Validator

`validate-release-consistency.py` should check:

- plugin manifest version matches release configuration;
- schema version defaults match release configuration;
- active release checklist exists;
- release status agrees with checklist evidence;
- active documentation does not contain stale target or command claims;
- CI calls the canonical wrapper without synchronization.

## Schema Validator

`validate-schemas.py` should check:

- required schema files exist;
- Draft 2020-12 meta-schema validity;
- committed valid and invalid instance cases;
- stable expected diagnostics;
- optional `schema_version` defaults match the configured schema version
  without changing v0.5.1 instance shape.

## Documentation Validators

`validate-docs.py` should check:

- required documentation files exist;
- each required document has one H1 heading;
- active checklist filename and content match the release target;
- historical checklists are not represented as current evidence.

`validate-local-links.py` resolves committed local Markdown links relative to
their containing file and rejects machine-specific destinations.

## Snapshot Metadata Validator

`validate-snapshot-metadata.py` should check:

- snapshot directory and policy README exist;
- snapshot testing documentation exists;
- every expected fixture has a corresponding snapshot;
- required headers and fields are present;
- placeholder content and empty required sections are absent.

It validates protocol metadata, not assistant output.

## Expected-Output Metadata Validator

`validate-expected-output-metadata.py` should parse expected-output sections and
validate required declarations, mode metadata, modifiers, and structural
checks. It does not execute a model.

## Installation Validators

`validate-installation-metadata.py` should parse the plugin manifest and local
marketplace, resolve local sources from the marketplace root, enforce supported
policy values, reject repository escape, and build the local-invariants
instance from actual values.

`smoke-test-package-layout.sh` should validate relocatable package structure.
It does not install or load the plugin in a host.

## Markdown Validator

`lint-markdown.sh` must use the locally locked `markdownlint-cli2` binary and
fail with `LINTER_UNAVAILABLE` when the dependency is absent. It must not skip
linting silently.

## Mutation-Test Contract

Each mutation test operates on one disposable copy, introduces one named
defect, calls the production validator, expects a stable diagnostic, and
leaves the source checkout unchanged.

## Boundary

Dependencies are locked and installed before the canonical wrapper. After
installation, validation is zero-network and operates on committed artifacts.
Validation must leave the checkout unchanged.
