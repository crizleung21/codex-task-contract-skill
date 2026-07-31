# Contributing

Thank you for contributing to `codex-task-contract-skill`.

## Contribution Principles

1. Preserve the core purpose: clarify before action.
2. Keep the Skill focused on task contracts, scope control, and bounded loop governance.
3. Avoid scope creep into a general autonomous agent framework.
4. Add or update fixtures when behavior changes.
5. Keep high-impact actions behind an Approval Gate.
6. Do not request or expose hidden reasoning.
7. Do not imply background execution or unlimited iteration.

## Canonical Source Rule

Canonical Skill source lives under:

```text
skills/task-contract/
```

The plugin package copy lives under:

```text
plugin/codex-task-contract-skill/skills/task-contract/
```

Update canonical source first. Package synchronization is a separate,
explicitly mutating developer action:

```bash
bash scripts/sync-plugin-package.sh
```

Do not manually edit the packaged Skill copy unless you are maintaining sync
tooling.

## Development Workflow

1. Create a feature branch.
2. Update canonical files under `skills/task-contract/`.
3. Update docs and fixtures when behavior changes.
4. Run focused checks for the changed files.
5. Explicitly sync the plugin package when canonical Skill files changed.
6. Stage the intended canonical and generated files.
7. Validate the staged index.
8. Review the final diff.

## Contributor Validation

```bash
bash scripts/validate-release.sh
```

The release wrapper is non-mutating. It must not synchronize or stage files.

## Staged-Tree Validation

The managed pre-commit hook runs the dependency-free staged subset:

```bash
bash scripts/validate-staged-tree.sh
```

This validates an exported staged tree. It does not replace the full release
gate and must not change the index or worktree.

Install the managed hook with:

```bash
bash scripts/install-git-hooks.sh
```

If a different hook already exists, installation stops without modifying it.
Only use the documented `--force` route after reviewing the existing hook and
the timestamped backup that the installer creates.

## Maintainer Release Gate

Maintainers install locked dependencies and run:

```bash
python3 -m pip install --require-hashes -r requirements-validation.lock
npm ci --ignore-scripts
bash scripts/validate-release.sh
python3 -m unittest discover -s tests/integrity -p 'test_*.py' -v
git diff --exit-code
test -z "$(git status --porcelain=v1)"
```

This command sequence does not complete the release by itself. The active
checklist also requires exact-commit CI, manual host acceptance, clean-tree
evidence, and human approval. Commit, push, tag, release, and pull-request
actions remain maintainer-controlled.

## Pull Request Checklist

- [ ] Behavior change is documented.
- [ ] `SKILL.md` remains focused and practical.
- [ ] Relevant references or assets are updated.
- [ ] Fixtures are added or updated.
- [ ] Approval Gate behavior is preserved.
- [ ] Loop behavior is bounded by max iterations and stop conditions.
- [ ] Plugin package is synchronized after canonical Skill changes.
- [ ] Staged-tree validation passes without modifying or staging files.
- [ ] The release wrapper passes without modifying the worktree.
- [ ] No hidden reasoning is requested or exposed.
- [ ] No background or open-ended execution is encouraged.
