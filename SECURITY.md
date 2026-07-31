# Security Policy

## Supported Versions

This project is pre-1.0. Security-sensitive behavior should be reviewed before
public use.

| Version | Supported |
|---|---|
| Active `main` / v0.5.1 development target | Supported |
| Tagged v0.5.0 baseline | Security fixes assessed case by case |
| Earlier pre-1.0 tags | Not supported |

## Reporting a Vulnerability

Report vulnerabilities through the repository's private
[GitHub Security Advisory form](https://github.com/crizleung21/codex-task-contract-skill/security/advisories/new).
Do not disclose an unpatched vulnerability in a public issue, discussion,
pull request, or fixture.

Include the affected version or commit, reproduction steps, impact, and any
known workaround. Do not include credentials, tokens, private user data, or
unnecessary exploit data.

## Security Design Rules

The Skill must not encourage unsafe autonomy. It must pause at an Approval Gate before:

- destructive file changes;
- broad repository changes;
- large refactors;
- dependency installation or dependency updates;
- public behavior changes;
- release metadata changes;
- security posture or security boundary changes;
- commits, pushes, tags, releases, or pull requests;
- any high-impact loop execution;
- any loop scope expansion beyond the approved task contract.

## Safe Defaults

When security impact is unclear, the Skill should default to inspection-only
work and ask for bounded approval before execution.

The Skill must not:

- imply background execution;
- continue indefinitely;
- bypass approval for high-impact actions;
- hide uncertainty or failed validation;
- request or expose hidden reasoning.
