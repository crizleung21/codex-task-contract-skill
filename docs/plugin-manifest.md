# Plugin Manifest

This document records repository-local manifest expectations for the active
v0.5.1 plugin package.

## Manifest Path

```text
plugin/codex-task-contract-skill/.codex-plugin/plugin.json
```

## Local Invariants

| Field | Expected Value |
|---|---|
| `name` | `codex-task-contract-skill` |
| `version` | Active `release_target` from `config/release.json` (`0.5.1` during development) |
| `skills` | `./skills/` |

The repository marketplace entry is
`../.agents/plugins/marketplace.json`. Its `source.path` is resolved from the
repository marketplace root and must identify
`plugin/codex-task-contract-skill/`.

## Validation Boundary

Repository validators check local manifest and marketplace invariants,
relocation safety, and package layout:

```bash
python3 scripts/validate-installation-metadata.py
bash scripts/smoke-test-package-layout.sh
```

These checks do not claim that a host installed the plugin and do not by
themselves establish official public marketplace compliance.
