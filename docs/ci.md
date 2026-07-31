# CI

Status: active v0.5.1 integrity-patch CI guide.

CI validates the exact committed checkout. It must not synchronize, rewrite, or
stage repository files.

## Workflow

```text
.github/workflows/validate.yml
```

The workflow runs on:

- push;
- pull request;
- workflow dispatch.

It must declare read-only repository permissions, a bounded job timeout, pinned
runtime versions, reviewed immutable action SHAs, and `fetch-depth: 0`.
Release-history validation needs the committed tag graph; a shallow checkout
cannot prove baseline-tag immutability or candidate/final ancestry.

## Canonical CI Sequence

CI installs locked dependencies, then calls the same canonical wrapper used by
local release review:

```bash
python3 -m pip install --require-hashes -r requirements-validation.lock
npm ci --ignore-scripts
bash scripts/validate-release.sh
python3 -m unittest discover -s tests/integrity -p 'test_*.py' -v
git diff --exit-code
test -z "$(git status --porcelain=v1)"
```

There is no CI package-sync step. Canonical/package drift must fail validation
against the committed checkout.

## Local Release Parity

Run the same sequence from a detached checkout of the exact release-candidate
commit. Local release review and CI both use `scripts/validate-release.sh`;
neither maintains a separate positive-path command list.

Contributor pre-commit validation is intentionally different:

```bash
bash scripts/validate-staged-tree.sh
```

It validates the staged index through an exported staged tree and does not
replace the full CI or release gate.

## Network Boundary

Dependency installation may use the configured package sources. After locked
Python and Node dependencies are installed, repository validation must use
committed files only and require no network access.

## Evidence Boundary

A green workflow is necessary but not sufficient for release. Record the CI
URL and exact commit in the active checklist. Manual host acceptance,
clean-tree evidence, final release-status consistency, and human approval are
separate gates and remain pending until independently recorded.
