# codex-task-contract-skill

`codex-task-contract-skill` is an open-source Skill and installable plugin
package that makes ChatGPT and Codex clarify a task before acting.

The bundled `task-contract` Skill turns vague, multi-step, high-impact, or
iterative requests into explicit task contracts before execution.

## Status

| Track | Version | State |
|---|---|---|
| Released baseline | [`v0.5.0`](https://github.com/crizleung21/codex-task-contract-skill/releases/tag/v0.5.0) | Published `2026-06-28T06:47:02Z`; immutable lightweight tag at `1f47e8bd676c56f7aeb07a8038a484e71587c71c` |
| Active target | `v0.5.1` | Integrity patch at release candidate; not released |
| Behavior schema | `0.5.0-draft` | Unchanged by v0.5.1 |
| Next behavior release | `v0.6.0` | Planned after v0.5.1 |

The active v0.5.1 work repairs repository validation, package/install
evidence, portability, and release consistency without changing public
task-contract behavior or schema shape.

## What It Provides

- **Auto-Skeleton** for visible task framing.
- **Task Optimizer** for precise, bounded, outcome-first task rewriting.
- **Compact Contract** for simple low-impact tasks.
- **Full Contract** for complex, ambiguous, repository-level, public-facing,
  or high-impact tasks.
- **Stable Loop Contract Mode** for finite iterative work with observation,
  validation, stop conditions, escalation triggers, and a Loop Log.
- **Multi-Agent Sub-contracting** with scope-bounded subagent contracts.
- **Approval Gate** before high-impact execution.
- **Draft schemas** for task contracts, loops, expected outputs, subagent
  contracts, and local plugin invariants.
- **Plugin package** with `.codex-plugin/plugin.json`.

## Quick Usage

In Codex:

```text
Use $task-contract to clarify this request before editing files.
```

In ChatGPT:

```text
Use @task-contract to clarify this request before editing files.
```

See [Installation](docs/installation.md) for supported surfaces and setup
routes.

## Project Structure

```text
skills/task-contract/             Canonical Skill source
skills/task-contract/references/  Extended behavior rules
skills/task-contract/assets/      Output templates and examples
skills/task-contract/tests/       Fixtures, expected metadata, and snapshots
plugin/codex-task-contract-skill/ Installable plugin package
docs/                             User and maintainer documentation
schemas/                          0.5.0-draft repository schemas
scripts/                          Maintenance, sync, and validation scripts
.github/workflows/                CI validation workflow
```

## Canonical Source and Package Sync

Canonical Skill source lives under `skills/task-contract/`. The generated
package copy lives under
`plugin/codex-task-contract-skill/skills/task-contract/`.

After canonical changes, explicitly synchronize the generated package:

```bash
bash scripts/sync-plugin-package.sh
```

Synchronization mutates the worktree; it is not validation. Do not manually
edit the packaged Skill copy.

## Validation

Install locked validation dependencies, then run the canonical non-mutating
release wrapper and mutation suite:

```bash
python3 -m pip install --require-hashes -r requirements-validation.lock
npm ci --ignore-scripts
bash scripts/validate-release.sh
python3 -m unittest discover -s tests/integrity -p 'test_*.py' -v
git diff --exit-code
test -z "$(git status --porcelain=v1)"
```

Contributor, staged-index, CI, and maintainer release modes have different
responsibilities. See [Testing](docs/testing.md), [CI](docs/ci.md), and the
[Release Process](docs/release-process.md).

## Release Evidence

The active evidence skeleton is
[docs/v0.5.1-release-checklist.md](docs/v0.5.1-release-checklist.md). All
manual host, CI, clean-tree, and reviewer gates remain incomplete until the
checklist contains evidence for the exact candidate commit.

The original unchecked v0.5.0 checklist is preserved as historical evidence
under `docs/archive/`; it is not retroactively marked complete.

## Git Pre-commit Hook

Install the managed hook with:

```bash
bash scripts/install-git-hooks.sh
```

The hook validates the staged index without synchronizing or staging files.
Use the explicit package-sync command before staging canonical package changes.

## License

MIT License.
