# Implementation Plan: Spec Kit Extension Package

**Branch**: `029-speckit-extension-package` | **Date**: 2026-12-15 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/029-speckit-extension-package/spec.md`

## Summary

SpecOps stops writing Spec Kit's files by hand. It builds a Spec Kit extension package and
asks the `specify` executable to install it.

1. **Story 1** fixes the current installer and both workflows, and adds tests that run the
   real Spec Kit.
2. **Story 2** replaces the installer: build the package → `specify extension add` → make each
   integration active once so that all of them get the commands → register both workflows.
   `specops init` becomes the requirement check plus that same installation.
3. **Stories 3 to 6** finish the review rename, migration, lifecycle commands, `doctor`, and
   the release archive.

Planning tested the whole approach on Spec Kit 0.15.1 and 1.5.1 with a prototype package
holding the 11 real SpecOps texts. Both versions installed it offline and delivered the texts
unmodified ([research.md](./research.md)).

Three findings shaped the design:

- Spec Kit's own registry says which integrations received commands, so SpecOps needs no
  per-integration path or format rules.
- Spec Kit replaces `__AGENT__` with the integration id, so one review command stays right for
  every integration, even after a switch.
- Switching integration has side effects at the 0.15.1 floor, so SpecOps takes a snapshot
  before changing anything. The same snapshot provides rollback.

## Technical Context

**Language/Version**: Python 3.10+ (`requires-python`, `target-version = py310`)

**Primary Dependencies**: Typer, PyYAML, `packaging`. **No new runtime dependency.**
`specify-cli` joins the `dev` extra for Python 3.11+. The `specify` executable (>= 0.15.1) is
required by `init` and the `extension` commands only.

**Storage**: none new. The ledger stays at `schema_version: 9`. State is read from Spec Kit's
files.

**Testing**: pytest, ruff and mypy under `conda run -n specops`. Tests marked `speckit` run the
real executable, at the floor and at the latest release.

**Target Platform**: any Spec Kit project (macOS, Linux, Windows)

**Project Type**: single Python CLI package (`src/specops/`)

**Performance Goals**: `doctor` adds under 1 s (about 0.2 s per workflow measured). Install time
is dominated by Spec Kit: one call per integration, plus four or five.

**Constraints**:
- Offline after installation.
- A refused or failed command leaves the project as it was.
- Ledger and gate commands never call `specify`.
- The `specops` command set, exit codes and `output_version` do not change.
- Never applied to this repository.

**Scale/Scope**: three new modules, seven reworked, two workflows, about fifteen test files changed.
Most of `extension.py` and `initializer.py` is deleted.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against version 1.16.0, amended with this feature.

| Principle | Assessment |
|---|---|
| I. Speckit Extension, Never Replacement | ✅ This is the principle's new delivery path. Installation goes through `specify extension` and `specify workflow`. The only direct edit of `extensions.yml` is `migrate` removing SpecOps' own old entries, which the principle names as an exception. Spec Kit files touched by the switch are restored. |
| II. Physical State Ledger | ✅ Not touched. Migration compares ledgers before and after. |
| III. Automated Evidence Collection | ✅ Not affected. |
| IV. Surgical Agent Behavior | ✅ Directives become registered commands sourced from the same templates. The template changes land in the same pull request as the amendment. |
| V. Domain Agnosticism | ✅ Nothing here depends on the client's stack. |
| VI. Exit Codes as Gates | ✅ Refusals exit 1, as today. New `doctor` findings are warnings, so they do not change exit codes. |
| Technical Constraints | ✅ `specify` is needed by the extension lifecycle and `init` only, and the failure message names the requirement and the downgrade. |
| Development workflow | ✅ Fixtures and throwaway projects only. |

No violations, so Complexity Tracking is not needed.

**Post-design re-check (after Phase 1)**: still passing.
- The exception for `migrate` was added to Principle I during planning, because Spec Kit has no
  command that removes those entries.
- The spec now says that other extensions' commands may become available in more integrations,
  a Spec Kit behavior SpecOps cannot avoid (research R3).
- Every path marked `(modify)` or `(remove)` exists in the worktree, and every `(create)` path
  does not.
- Every success criterion maps to a quickstart scenario; SC-009 is covered by section 1.

## Project Structure

### Documentation (this feature)

```text
specs/029-speckit-extension-package/
├── plan.md              # This file
├── research.md          # Phase 0: Spec Kit behavior at both versions, decisions
├── data-model.md        # Phase 1: package, states, requirement, snapshot
├── quickstart.md        # Phase 1: validation scenarios
├── contracts/
│   ├── extension-package.md   # package layout, commands, hooks, text
│   └── cli.md                 # commands, requirement message, doctor findings
└── tasks.md             # Phase 2 (/speckit-tasks)
```

### Source Code (repository root)

```text
src/specops/
├── specifycli.py              (create)  find, check and run `specify`; requirement list and message
├── package.py                 (create)  build the package and the release archive (`python -m specops.package`)
├── snapshot.py                (create)  copy, rollback, restore of files SpecOps does not own
├── extension.py               (modify)  lifecycle through `specify`; hand-written manifest and registry code deleted
├── migration.py               (modify)  state layers, migrate on the snapshot; BackupSet deleted
├── initializer.py             (modify)  init = requirements + git + install; injection deleted, block removal kept
├── nativereview.py            (modify)  one Step 3a for all integrations, with `__AGENT__`
├── speckit.py                 (modify)  integration.json with BOM and legacy shape
├── doctor.py                  (modify)  new findings
├── cli.py                     (modify)  help texts, result lines, status
└── templates/
    ├── extension.yml          (create)  package manifest template
    ├── extension-readme.md    (create)  README shipped in the package
    ├── setup-check.md         (create)  shared "not set up" paragraph
    ├── extensions.yml         (remove)  skeleton of the old manifest
    ├── review.md              (modify)  new command name
    ├── directives/lite.md       (modify)  stop option wording
    ├── directives/implement.md  (modify)  new command name; legacy-path wording
    ├── directives/tasks.md      (modify)  legacy-path wording
    ├── workflows/specops/workflow.yml       (modify)  gates, review command, version floor
    └── workflows/specops-lite/workflow.yml  (modify)  gates, version floor

tests/
├── conftest.py                              (modify)  `specify` fixtures, cached base project, 0.14.x project
├── unit/test_specifycli.py                  (create)
├── unit/test_package.py                     (create)
├── unit/test_snapshot.py                    (create)
├── unit/test_extension.py                   (modify)
├── unit/test_extension_lite.py              (modify)
├── unit/test_migration.py                   (modify)
├── unit/test_injection.py                   (modify)  keeps only block detection and removal
├── unit/test_nativereview.py                (modify)
├── unit/test_speckit.py                     (modify)
├── unit/test_doctor.py                      (modify)
├── unit/test_workflow_definition.py         (modify)
├── unit/test_taskstoissues_readonly.py      (modify)
├── unit/test_lite_directive.py              (modify)
├── unit/test_implement_directive.py         (modify)
├── unit/test_converge_directive.py          (modify)
├── unit/test_cli.py                         (modify)
├── fixtures/layout-0.14/                    (create)  files written by 0.14.1
├── integration/test_doctor_cli.py           (modify)
├── integration/test_git_availability.py     (modify)
├── integration/test_speckit_real.py         (create)  install, switch, lifecycle, workflows, archive
├── integration/test_speckit_migration.py    (create)  0.14.x and marker projects, failure at each step
├── integration/test_extension_lifecycle.py  (modify)
├── integration/test_init.py                 (modify)
├── integration/test_review_asset.py         (modify)
└── integration/test_workflow_orchestration.py  (modify)

.github/workflows/ci.yml       (modify)  `specify` on every job, floor job
.github/workflows/release.yml  (modify)  build and attach the archive
.github/actions/package-smoke/action.yml  (modify)  build the archive from the wheel
pyproject.toml                 (modify)  dev extra, `speckit` marker, version
README.md, README.pt-br.md     (modify)  requirements at the top, Quick Start with `specops init`
docs/commands.md               (modify)
docs/stability.md              (modify)
docs/catalog-submission.md     (create)
CHANGELOG.md                   (modify)  breaking changes, downgrade option
```

**Structure Decision**: keep the flat `src/specops/` layout. The three new modules have one job
each. `specifycli.py` is the only place that runs `specify`, as `gitops.py` is for `git`.

## Delivery order

| Step | Story | Ends with |
|---|---|---|
| 1 | US1 | Current installer works on current Spec Kit; real validator in CI at both versions |
| 2 | US2 | `init` and `install` use the package; old installer deleted |
| 3 | US3 | Review name settled in every text, workflow and document |
| 4 | US4 | Migration with rollback |
| 5 | US5 | Remaining lifecycle commands and `doctor` findings |
| 6 | US6 | Release archive and submission content |
| 7 | — | READMEs, docs and CHANGELOG |

Until step 4, old layouts are refused but cannot migrate, so steps 2 to 4 must ship together.

## Risks

| Risk | Mitigation |
|---|---|
| A future Spec Kit changes the switch, the registry file or `__AGENT__` | CI runs the real tool at its latest release, and `doctor` asks the user's own version |
| The switch changes the user's project | Snapshot; tests compare the whole tree, with file modes, at both versions |
| A version between the two tested misbehaves | Accepted: both ends are tested, and a failed install rolls back |
| Tests become slow from running `specify` | One prepared project per session, copied for each test |
