# Installation

This repository supports two different local setup routes:

1. install the packaged plugin from the repository marketplace for development
   testing; or
2. copy the standalone Skill into a Codex local-skill directory.

These routes are not interchangeable. Repository metadata and automated layout
checks do not prove that a host installed, loaded, or activated the Skill.

## Supported Surfaces

| Package form | Supported surfaces |
|---|---|
| Standalone local Skill | ChatGPT desktop app, Codex CLI, and Codex IDE extension |
| Skill bundled in this plugin | ChatGPT Work on the web, ChatGPT Work or Codex in the desktop app, and Codex CLI |

Plugins are not available in the Codex IDE extension or mobile. Surface and
workspace policy can limit local marketplaces or plugin installation.

The official background for these boundaries is
[Build skills](https://developers.openai.com/plugins/build/skills) and
[Package your plugin](https://developers.openai.com/plugins/build/plugins).

## Repository Marketplace Development Setup

The repository marketplace file is:

```text
.agents/plugins/marketplace.json
```

Its local plugin source is resolved from the repository marketplace root:

```text
plugin/codex-task-contract-skill/
```

For a development checkout:

1. Check out the intended commit or release candidate.
2. Run the package-layout checks described below.
3. Start the host from the repository or open the repository in the ChatGPT
   desktop app.
4. Restart or refresh the host so it discovers the repo marketplace.
5. Open **Plugins**. In Codex CLI, run `/plugins`.
6. Select the repository marketplace, inspect
   `codex-task-contract-skill`, and install it.
7. Start a new conversation or CLI session before testing.

The marketplace JSON only advertises a local package. It does not install or
enable the plugin by itself.

## Personal or Local Skill Setup

Codex discovers user-scoped standalone skills under:

```text
$HOME/.agents/skills/
```

From the repository root, install a fresh copy with:

```bash
mkdir -p "$HOME/.agents/skills"
cp -R skills/task-contract "$HOME/.agents/skills/task-contract"
```

If `task-contract` already exists, use the update procedure below instead of
merging a fresh copy over unknown files. Restart Codex if the new Skill does
not appear automatically.

For a repository-scoped standalone copy, place the Skill under
`$REPO_ROOT/.agents/skills/task-contract/`. That copy is local discovery
metadata; the canonical source in this repository remains
`skills/task-contract/`.

## Update

### Repository marketplace plugin

1. Check out the new reviewed commit or release tag.
2. Run the package-layout checks.
3. Refresh or restart the host.
4. Use the plugin browser to upgrade or reinstall the local plugin.
5. Start a new session and repeat manual activation testing.

### Personal standalone Skill

Close active Codex sessions, preserve the previous copy, then install a fresh
directory:

```bash
mkdir -p "$HOME/.agents/skill-backups"
mv "$HOME/.agents/skills/task-contract" "$HOME/.agents/skill-backups/task-contract"
cp -R skills/task-contract "$HOME/.agents/skills/task-contract"
```

After verification, retain or remove the backup according to your local data
retention policy.

## Uninstall

For the plugin package, open the supported plugin browser and choose
**Uninstall plugin**. Workspace-managed plugins may require an administrator.

For a personal standalone Skill, use a recoverable disable operation:

```bash
mkdir -p "$HOME/.agents/disabled-skills"
mv "$HOME/.agents/skills/task-contract" "$HOME/.agents/disabled-skills/task-contract"
```

Restart Codex. Move the directory back under
`$HOME/.agents/skills/task-contract` to re-enable the Skill.

## Automated Package-Layout Validation

Run:

```bash
python3 scripts/validate-installation-metadata.py
python3 scripts/validate-local-links.py
bash scripts/smoke-test-package-layout.sh
```

These commands validate repository metadata, portable paths, manifest/package
layout, relocation safety, and canonical/package parity. They do not launch
ChatGPT or Codex and must not be reported as host-installation evidence.

## Manual Host Installation Acceptance

Release acceptance must use a detached checkout of the exact
release-candidate commit recorded in the active checklist:

1. Install through one documented route above.
2. Start a clean host session.
3. Record the product surface and candidate commit.
4. Invoke `$task-contract` in Codex or `@task-contract` in ChatGPT.
5. Run one positive case that should produce a task contract.
6. Run one negative case that should not activate the Skill.
7. Record the result, reviewer, and date in
   [the active release checklist](v0.5.1-release-checklist.md).

This manual gate is pending until that evidence is recorded. Package-layout
validation alone cannot satisfy it.

## Troubleshooting

- If the plugin is absent, confirm the host supports plugins and that workspace
  policy allows the repo marketplace.
- If a repo marketplace entry is missing, start from the repository root and
  restart or refresh the host.
- If a standalone Skill is absent, confirm `SKILL.md` is directly under the
  expected `task-contract` directory and restart Codex.
- If activation fails, start a clean session and use the explicit syntax for
  the recorded surface.
- If package metadata fails validation, do not edit the generated package copy
  directly. Fix canonical or marketplace data, explicitly synchronize, and
  rerun the package-layout checks.
