# Release Process

This process is version-agnostic. Read the active target, tag, baseline, status,
schema version, and repository paths from `config/release.json`.

The active release checklist is `docs/<release-tag>-release-checklist.md`.
Historical checklists under `docs/archive/` are evidence records and must not be
retroactively completed.

## Current Release Instantiation

The current config instantiates this process with active target `v0.5.1`,
released baseline `v0.5.0`, and schema version `0.5.0-draft`. These values are
release data, not hard-coded process rules; later releases must read their own
values from `config/release.json`.

## Release Status Lifecycle

```text
development -> release-candidate -> released
```

- `development` permits incomplete implementation and checklist gates.
- `release-candidate` marks commit C, the immutable behavior candidate used for
  CI, manual host acceptance, and gate review.
- `released` first marks commit F, the final pre-tag commit after candidate
  gates pass. The annotated tag targets F. A later commit E retains `released`
  status and adds post-publication evidence.

The candidate cannot contain its own SHA because changing a tracked file would
change that SHA. Likewise, final commit F cannot contain its own SHA or a
GitHub Release URL and publication time that do not exist yet. Commit C
therefore uses `Derived from release-candidate HEAD` for its candidate SHA.
Commit F records C literally and uses `Derived from released HEAD` for its own
tag-target SHA. After publication, commit E replaces the final derived marker
with F's literal SHA and records the release evidence. The annotated tag
remains on F and is never moved to E.

Active surfaces use these target-scoped declarations:

| Config status | README active-target state | Roadmap status | Changelog status token |
|---|---|---|---|
| `development` | `<summary> in development; no release claim` | `active development target.` | `development` |
| `release-candidate` | `<summary> at release candidate; not released` | `active release-candidate target.` | `release-candidate` |
| `released` | `<summary> released` | `released.` | `released` |

The validator reads the `v0.5.1` row or section directly. A `released` word in
historical content cannot satisfy a mismatched active-target declaration.

Validators must reject skipped or reversed transitions and contradictions among
release config, manifest, checklist, README, changelog, and roadmap.

## Validation Modes

| Mode | Purpose | Mutation allowed |
|---|---|---|
| Developer sync | Update generated package from canonical Skill | Yes, explicit only |
| Pre-commit | Validate the staged index and exported staged tree | No |
| CI | Validate the exact checkout and prove it remains clean | No |
| Release | Run locked validation, mutation tests, evidence review, and approval gates | No |

Developer sync:

```bash
bash scripts/sync-plugin-package.sh
```

Staged-tree validation:

```bash
bash scripts/validate-staged-tree.sh
```

Neither CI nor `scripts/validate-release.sh` may synchronize, stage, or rewrite
files.

## Release-Candidate Procedure

1. Confirm every implementation task assigned to the release is complete.
2. Explicitly synchronize canonical Skill changes and stage the intended
   canonical and generated files.
3. Validate the staged tree without mutation.
4. Update `release_status` to `release-candidate`, update every active release
   surface, set `Candidate commit` to
   `Derived from release-candidate HEAD`, and leave `Final tag commit`
   unrecorded. Leave evidence that requires the commit SHA, CI, host testing,
   tag, or publication pending.
5. Commit this state once. Do not amend it after recording its SHA. This commit
   is candidate C.
6. Record `git rev-parse HEAD` outside the candidate commit as the exact
   candidate SHA.
7. From a detached checkout of that commit, install locked dependencies:

   ```bash
   python3 -m pip install --require-hashes -r requirements-validation.lock
   npm ci --ignore-scripts
   ```

8. Run the canonical positive-path wrapper and mutation suite:

   ```bash
   bash scripts/validate-release.sh
   python3 -m unittest discover -s tests/integrity -p 'test_*.py' -v
   git diff --exit-code
   test -z "$(git status --porcelain=v1)"
   ```

9. Run the manual Host Installation Acceptance Check in
   [Installation](installation.md) against the same candidate commit.
10. Verify exact-commit CI and retain its URL with the external release
    evidence.
11. Obtain human approval for the candidate diff and all release gates.
12. Prepare final commit F:
    - set `release_status` to `released` on every active release surface;
    - replace the candidate marker with C's literal SHA;
    - set `Final tag commit` and `Exact final release commit` to
      `Derived from released HEAD`;
    - record every candidate gate, exact-candidate CI result, manual host
      evidence, and reviewer against C; and
    - leave only final-commit CI, tag, GitHub Release URL, and publication time
      evidence pending.
13. Commit F once. Do not amend it after recording its SHA. Run the full
    sequence and exact-commit CI on F, then obtain explicit tag approval.
14. Create the annotated semantic-version tag on F. Resolve it with
    `git rev-parse <release-tag>^{commit}` and confirm that it equals F, not C.
15. Publish the GitHub Release from that immutable tag.
16. Create post-publication evidence commit E on the release branch:
    - keep `release_status` as `released`;
    - replace both final derived markers with F's literal SHA;
    - record exact-F CI, the GitHub Release URL, and authoritative
      `published_at` timestamp; and
    - complete the remaining checklist boxes.
17. Run the full validation sequence and CI on E. Validation must resolve the
    annotated tag to F, prove C is an ancestor of F, and prove F is an ancestor
    of E.

Passing commands alone does not complete manual host, CI, clean-tree, reviewer,
tag, or release gates. Do not mark those rows complete without evidence for
the exact candidate commit. The post-publication evidence commit is not the tag
target and does not retroactively change the released artifact at F.

## Canonical Wrapper

`scripts/validate-release.sh` is the only active positive-path command list
used by local release review and CI. It runs, in documented order:

```text
validate-release-config.py
validate-plugin-sync.py --source worktree
validate-repo.py
validate-fixture-inventory.py
render-fixture-matrix.py --check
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

The explicit list is a review aid; the wrapper remains the executable
authority.

## Release Evidence

Every gate records:

| Gate | Result | Evidence | Commit | Reviewer | Date |
|---|---|---|---|---|---|
| `<gate-id>` | Pass / Fail / Blocked / Pending | Command output, CI URL, diff, or manual record | Full SHA | Name | YYYY-MM-DD |

A checked box without evidence is incomplete. Historical evidence is never
backfilled.

## Tag Immutability

Published tags are immutable evidence. Do not delete, move, recreate, or
force-update an existing tag. Start a later release with the prior immutable
tag as its baseline. The annotated release tag resolves to final commit F,
whose config already records `release_status: released`. Later evidence commit
E must record F exactly, verify that it is an ancestor, and never retarget the
tag to E.

The existing `v0.5.0` lightweight tag resolves to
`1f47e8bd676c56f7aeb07a8038a484e71587c71c`. Its archived unchecked checklist
is preserved as historical incomplete evidence; no active document should
instruct maintainers to recreate that tag.

## Schema and Marketplace Claims

Repository schemas are draft contracts, not official OpenAI or public
marketplace schemas. Package-layout and local-invariant validation do not prove
host installation or public marketplace compliance.
