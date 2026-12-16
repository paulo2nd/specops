# Contract: command line

No command is added or removed. Exit codes stay `0`, `1`, `2`. Refusals here exit `1`.

## Commands

| Command | Result line |
|---|---|
| `specops init [--non-interactive]` | `specops init: created`, `updated` or `unchanged` |
| `specops extension install` | `extension install: created`, `updated` or `unchanged` |
| `specops extension update` | `extension update: updated` or `unchanged` |
| `specops extension disable` / `enable` | `… disabled` / `… enabled`, or `unchanged` |
| `specops extension remove [--purge]` | `… removed`, `purged` or `unchanged` |
| `specops extension migrate` | `… migrated` or `already on the package` |
| `specops extension status` | `installation: <state>`, `cli: …`, `speckit: <version> (requires >= 0.15.1)` |

- Before the result line, `init` and `install` list the integrations that received commands
  and those skipped.
- `init` = requirement check + offer of `git init` + `install`. Nothing else differs.
- `update` keeps a disabled installation disabled.
- `install` on a disabled installation enables it.
- `status` never fails because of a missing requirement.

## Requirement message

Printed to stderr, before any change, listing every unmet requirement:

```text
SpecOps 0.15.0 cannot be set up here:
  - Spec Kit 0.12.0 found; 0.15.1 or newer is needed.
Nothing was changed. You can:
  - update Spec Kit (recommended): uv tool install --force specify-cli
  - or go back to the last SpecOps for older Spec Kit versions:
      pip install "speckit-specops<0.15"
    (with pipx, uv or conda, use the same version limit)
```

| Situation | Difference |
|---|---|
| `specify` not found | First line: "Spec Kit's `specify` command was not found". Adds that projects created with `uvx` do not keep it installed. Keeps the downgrade option. |
| Package already installed | No downgrade option: SpecOps 0.14.x does not understand the package |
| Only the Spec Kit project or Git is missing | Only how to fix that. No downgrade option. |
| 0.14.x or marker project, requirements met | "This project uses an older SpecOps layout. Run 'specops extension migrate'." |

A requirement that becomes unmet after the first write is an ordinary failure: the project is
restored and Spec Kit's own error is shown.

## `specops doctor`

Read-only, offline, and works without `specify`. New findings use the existing domains. All
are `warning`, so the exit code of a working project does not change.

| Domain | Finding id | When | `next_action_code` |
|---|---|---|---|
| `environment` | `speckit-cli` | `specify` missing or below the floor | `upgrade_speckit` (new) |
| `cli_extension` | `not-registered` | `.specify/extensions/specops/` exists, but Spec Kit does not list it | `install_specops` |
| `cli_extension` | `setup-unfinished` | package present, `specops.json` or a workflow missing | `install_specops` |
| `cli_extension` | `version-mismatch` | package and CLI versions differ | `update_extension` (new) |
| `cli_extension` | `coverage-<id>` | an integration with command files has no SpecOps commands | `update_extension` (new) |
| `cli_extension` | `workflow-<id>` | Spec Kit rejects the installed workflow, or it cannot be confirmed valid | `update_extension`, or `migrate_legacy_install` on an old layout |
| `legacy_artifacts` | `legacy` | state contains `native` or `legacy` | `migrate_legacy_install` |

The two new codes are additions to a list that earlier features also extended.
`output_version` stays `1`.
