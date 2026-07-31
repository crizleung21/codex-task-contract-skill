# Plugin Packaging

Canonical Skill source lives under:

```text
skills/task-contract/
```

The packaged plugin copy lives under:

```text
plugin/codex-task-contract-skill/skills/task-contract/
```

Update canonical source first. Then explicitly sync the package copy:

```bash
bash scripts/sync-plugin-package.sh
```

Synchronization is a mutating developer action, not a validator. CI,
pre-commit, and release validation must never run it implicitly.

## Local Package Invariants

| Item | Value |
|---|---|
| Plugin name | `codex-task-contract-skill` |
| Plugin version | Active `release_target` (`0.5.1` during development) |
| Skills path | `./skills/` |
| Canonical Skill | `skills/task-contract/` |
| Packaged Skill | `plugin/codex-task-contract-skill/skills/task-contract/` |
| Repo marketplace | `.agents/plugins/marketplace.json` |
| Marketplace source | `./plugin/codex-task-contract-skill` from the marketplace root |

## Package Validation

Run the canonical wrapper after explicit synchronization and staging:

```bash
bash scripts/validate-release.sh
```

For focused package checks:

```bash
python3 scripts/validate-installation-metadata.py
python3 scripts/validate-plugin-sync.py --source worktree
bash scripts/smoke-test-package-layout.sh
```

The layout smoke test validates a relocatable package. It does not install,
load, or activate the plugin in ChatGPT or Codex.

## Review Checklist

- [ ] Canonical Skill files are updated.
- [ ] Plugin package was explicitly synchronized.
- [ ] Manifest version matches the release target.
- [ ] Marketplace metadata resolves from the repository marketplace root.
- [ ] Canonical/package parity passes without mutation.
- [ ] Relocated package-layout validation passes.
- [ ] Manual host acceptance is recorded separately.
