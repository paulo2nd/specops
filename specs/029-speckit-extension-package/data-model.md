# Data Model: Spec Kit Extension Package

**Plan**: [plan.md](./plan.md) · **Research**: [research.md](./research.md)

Nothing here changes the ledger or `specops.json`. SpecOps stores no new state: everything is
derived from Spec Kit's own files.

## 1. Extension package

Built on demand by `package.py`. See [contracts/extension-package.md](./contracts/extension-package.md).

| Field | Source |
|---|---|
| id | `specops` |
| version | the installed `speckit-specops` version |
| minimum Spec Kit | `specifycli.MIN_VERSION` (`0.15.1`) |
| commands | `review` and the internal `step` |
| rules | one file per hook, from the 11 directive templates |
| hooks | the 10 hook points of 0.14.x plus `before_implement`, all mandatory |
| workflows | `specops`, `specops-lite` |

**Rules**
- Each hook names one command of the package, and has no directive in its prompt.
- Each command text = setup paragraph (R13) + the existing template.
- Only the review text depends on the project, through `native_review`. An invalid entry for
  an installed integration is an error before any write, as in Feature 028. One for an
  integration that is not installed is ignored.

## 2. Requirement

In-memory result of the requirement check (R11).

| Field | Meaning |
|---|---|
| id | `speckit-cli`, `speckit-version`, `speckit-project`, `git-repo` |
| found | version or state found; empty when missing |
| needed | what is required |
| fix | how to meet it |

`speckit-version` is checked only when the executable exists. A version that cannot be read
counts as unmet.

## 3. Installation state

Layers present, joined with `+` in the order `package`, `native`, `legacy`; or `absent`
(R10).

| State | `init`, `install`, `update` | `migrate` | `disable`, `enable`, `remove` |
|---|---|---|---|
| `absent` | `init` and `install` install; `update` fails and points to `init` | fails, points to `init` | `unchanged` |
| `package` | install or refresh | `already on the package` | run |
| contains `native` or `legacy` | fail, change nothing, point to `migrate` | migrate | fail, point to `migrate` |

`enable` on `absent` fails and points to `init`. `remove` on a `native` or `legacy` project is
refused like the others, because the old removal code goes away.

Transitions: `absent → package` (install), any old state `→ package` (migrate),
`package → absent` (remove). Disabling does not change the state.

## 4. Snapshot

Temporary copy used for rollback and for restoring Spec Kit's files (R6).

| Field | Meaning |
|---|---|
| location | temporary folder outside the project |
| roots | `.specify/`, `specops.json`, command folders from the integration manifests |

- `restore_all()`: return every root to its original content, including removing new files.
- `restore_foreign()`: on success, return pre-existing files that SpecOps does not own to
  their original content and mode. New files are kept.
- Migration skips this step: there, Spec Kit's prompts are meant to change.
- SpecOps-owned: `.specify/extensions/specops/`, `.specify/extensions/.registry`,
  `.specify/extensions.yml`, `.specify/workflows/specops*/`,
  `.specify/workflows/workflow-registry.json`, `specops.json` and SpecOps command files.

## 5. Command coverage

Read from `.specify/extensions/.registry` → `extensions.specops.registered_commands`.

| Term | Meaning |
|---|---|
| covered | the integration has registered SpecOps commands |
| skipped | no commands registered after the switch loop, such as `none` |
| missing | the integration's manifest lists files, but it is not covered (reported by `doctor`) |
