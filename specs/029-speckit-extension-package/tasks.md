---
description: "Task list for Feature 029 — Spec Kit Extension Package"
---

# Tasks: Spec Kit Extension Package

**Input**: Design documents from `/specs/029-speckit-extension-package/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/extension-package.md](./contracts/extension-package.md), [contracts/cli.md](./contracts/cli.md), [quickstart.md](./quickstart.md)

**Tests**: Mandatory (Constitution, *Development Workflow & Quality Gates* §2). Write each story's tests first and see them fail. Tests that run the real `specify` carry the `speckit` marker. This repository is never self-applied (§3): every check runs in a temporary project.

**Organization**: Grouped by user story, one commit per story. US2, US3 and US4 must ship together: after US2, projects on an old layout are refused, and only US4 lets them migrate.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependency on an incomplete task)
- **[Story]**: US1 to US6, mapping to the user stories in spec.md
- `[SC-0NN]` tags record success-criteria coverage

## Path Conventions

Single Python package: `src/specops/`, `tests/unit/`, `tests/integration/`. All tooling runs under `conda run -n specops …`. "R3" and similar refer to sections of research.md.

---

## Phase 1: Setup

**Purpose**: A known-green baseline, and the real Spec Kit available to the tests.

- [X] T001 Run `conda run -n specops pytest -q`, `conda run -n specops mypy src/specops` and `conda run -n specops ruff check .`, and note the pass counts. Check the Python version of the `specops` environment: the `dev` extra only brings `specify` on 3.11+, so on 3.10 also run `uv tool install specify-cli`.
- [X] T002 In `pyproject.toml`, add `"specify-cli>=0.15.1; python_version >= '3.11'"` to the `dev` extra and register a `speckit` pytest marker ("runs the real `specify` executable"). Leave `dependencies` unchanged (FR-004). Reinstall with `pip install -e ".[dev]"`.
- [X] T003 In `.github/workflows/ci.yml`: install `specify` with `uv tool install specify-cli` on the Python 3.10 job, set `SPECOPS_REQUIRE_SPECKIT=1` on every test job, and add a `speckit-floor` job (Python 3.12) that installs the `dev` extra, then `specify-cli==0.15.1`, and runs `pytest -m speckit --no-cov` (R9).

**Checkpoint**: baseline recorded; `specify --version` works in the test environment.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The only module that runs `specify`, and the fixtures every story uses.

- [X] T004 [P] Create `tests/unit/test_specifycli.py` with tests for: executable not found; version parsed from `specify 1.5.1`; unreadable version counts as unmet; `0.15.0` fails and `0.15.1` passes; several unmet requirements returned together in the order `speckit-cli`, `speckit-version`, `speckit-project`, `git-repo`; the message matches every row of the table in contracts/cli.md, including no downgrade line when the package is installed [SC-013]
- [X] T005 Create `src/specops/specifycli.py` with `MIN_VERSION = "0.15.1"`, `find()` (`shutil.which`), `version()`, `run(root, *args)` (captured output, `stdin=DEVNULL`, UTF-8 with `errors="replace"`, raises a `SpecopsError` carrying Spec Kit's own output on a non-zero exit), `unmet(root)` returning the Requirement entries of data-model §2, and `refusal(unmet, on_package)` rendering the message of contracts/cli.md (FR-020, FR-038). No other module may call `specify`.
- [X] T006 In `tests/conftest.py`, add: a `specify_bin` fixture that skips when `specify` is missing, or fails when `SPECOPS_REQUIRE_SPECKIT=1`; a session header line with the `specify` version in use; a session-scoped base project (`git init`, `specify init --here --force --integration claude --script sh`, then `integration install gemini`, and `none` when the version supports it) that `speckit_repo` copies for each test; a `tree_digest(root)` helper returning path → (content hash, file mode), ignoring `.git/`; a `fake_specify` fixture that replaces `specifycli.run` and can fail at the n-th call. Never install the `hermes` integration (it writes to the home folder).

**Checkpoint**: full suite green; `pytest -m speckit` collects and can run `specify`.

---

## Phase 3: User Story 1 - SpecOps works on current Spec Kit releases (Priority: P1) 🎯 MVP

**Goal**: With the current installer, both workflows are valid, the review step reaches an installed command, `none` and Gemini work, and `doctor` tells the truth.

**Independent Test**: Run Spec Kit's real validator on both shipped workflows with zero errors, and install into a project with Claude Code, Gemini and `none`.

### Tests for User Story 1

- [X] T007 [P] [US1] Create `tests/integration/test_speckit_real.py` (marker `speckit`) with a test that runs `specify workflow add --dev` on each shipped workflow in a temporary folder holding an empty `.specify/`, and expects exit 0; and one that restores an invalid gate and expects exit 1, proving the validator really runs [SC-001]
- [X] T008 [P] [US1] In `tests/unit/test_workflow_definition.py` and `tests/unit/test_extension_lite.py`, assert the gate table of R5 for all eight gates; `requires.speckit_version == ">=0.15.1"` in both; `semantic-review` dispatches `speckit.specops.review`; no step of `specops-lite` depends on the choice `halt`. Update the existing assertions that name `specops.review` and the old options [SC-003]
- [X] T009 [P] [US1] In `tests/unit/test_speckit.py`, test `integration.json` with a UTF-8 BOM; in the legacy `{"integration": "claude"}` shape, with no settings, where the separator must come from the manifest; and an integration whose manifest has `"files": {}`, which is skipped. A missing or corrupt manifest still raises. Update `test_derive_review_path` to the new name.
- [X] T010 [P] [US1] In `tests/integration/test_extension_lifecycle.py`, test installs with: claude + `none` (succeeds, `none` named as skipped); `none` alone (fails, tree unchanged); Gemini (the review file parses as TOML and its `prompt` equals the rendered review). Parse with `tomllib`, skipping that assertion on Python 3.10 [SC-002]
- [X] T011 [P] [US1] In `tests/unit/test_doctor.py`, test the `workflow-<id>` finding: rejected by `specify` → `warning`; no usable `specify` and the file differs from the shipped one → "cannot be confirmed valid"; valid → no finding. `tests/integration/test_doctor_readonly_determinism.py` must pass unchanged [SC-007]

### Implementation for User Story 1

- [X] T012 [P] [US1] In `src/specops/templates/workflows/specops/workflow.yml`: `on_reject: skip` on the clarify, checklist, analyze and converge gates; `speckit_version: ">=0.15.1"`; `semantic-review` runs `speckit.specops.review`; update the comments that name the old command; version `1.1.0` (FR-001, FR-002, FR-005, FR-010)
- [X] T013 [P] [US1] In `src/specops/templates/workflows/specops-lite/workflow.yml`: eligibility options `[confirm, abort]`; halt-or-promote options `[abort, promote]`; `on_reject: skip` on both attestations; remove the unreachable `halt-branch`; adjust the messages; `speckit_version: ">=0.15.1"`; version `1.1.0`. Adjust the matching wording in `src/specops/templates/directives/lite.md` and in the lane section of `docs/commands.md`, saying that stopping leaves the lane record open (FR-003)
- [X] T014 [US1] In `src/specops/speckit.py`: read `integration.json` with `utf-8-sig`; normalize the legacy shape as Spec Kit does (`default_integration` or `integration` is added to `installed_integrations` when absent); take the separator from the manifest's `plan` entry when no setting gives it; skip integrations whose manifest lists no files and expose their ids; make `derive_review_path` return `speckit{sep}specops{sep}review` (FR-006, FR-008)
- [X] T015 [US1] In `src/specops/initializer.py` `install_review`, write a `.toml` target as `description = …` and `prompt = …`, using `json.dumps(text, ensure_ascii=False)` for the strings. In `src/specops/extension.py`, use the new review id, refresh `_WORKFLOW_ENTRY` versions, list skipped integrations, and fail when no usable one remains. Delete an existing old `specops-review` file that the manifest lists. This installer code is removed in US2 (R14) (FR-006, FR-007)
- [X] T016 [US1] In `src/specops/doctor.py`, add the `workflow-<id>` finding to `_domain_cli_extension`: validate each installed SpecOps workflow in a temporary folder through `specifycli`, with the file comparison as fallback (R8). Add the `update_extension` action code. Severity `warning` (FR-009)

**Checkpoint**: US1 complete. T007 to T011 pass at 0.15.1 and at the latest release. Commit.

---

## Phase 4: User Story 2 - SpecOps installs as a Spec Kit extension (Priority: P2)

**Goal**: `specops init` and `specops extension install` build the package and let Spec Kit install it, with every command available in every integration.

**Independent Test**: Install into a clean project; Spec Kit lists SpecOps, every hook names a command, and each command exists for Claude Code and Gemini with its directive.

### Tests for User Story 2

- [X] T017 [P] [US2] Create `tests/unit/test_package.py`: the files, hooks, optional flags and `requires` match contracts/extension-package.md exactly; hook points equal the ones 0.14.x registered; each command contains its template text, with the setup paragraph before it; no hook has a `prompt`; `description` has fewer than 200 characters; `__AGENT__` appears only once, in the review; two builds are identical
- [X] T018 [P] [US2] Create `tests/unit/test_snapshot.py`: `restore_all` brings back changed, deleted and newly created files, symlinks and file modes; `restore_foreign` reverts pre-existing files that SpecOps does not own and keeps SpecOps files and new files; a failed restore keeps the copy and reports its location; `.claude/worktrees` is never copied [SC-006]
- [X] T019 [P] [US2] In `tests/unit/test_nativereview.py`, rewrite the per-integration tests for the single text: the selection line; a `claude` paragraph with the Feature 028 wording; the "any other integration" paragraph; overrides from `native_review` become labelled paragraphs, including `null`; an invalid entry raises only for an installed integration [SC-010]
- [X] T020 [US2] In `tests/integration/test_speckit_real.py`, add: install gives 10 hooks with a `command` and 11 commands for Claude and Gemini, all regular files, and valid TOML; `specify extension list` shows SpecOps enabled and `specify integration status` is OK; the active integration is the same as before; `tree_digest` shows no change to any pre-existing file, modes included; a second install reports `unchanged` and changes nothing; after `specify integration use gemini`, each review names its own integration; the `git` extension's hooks and files are unchanged; workflow `source` is the relative path; all of it works with `HTTPS_PROXY=http://127.0.0.1:9` [SC-002, SC-004, SC-008, SC-010]
- [X] T021 [P] [US2] Rewrite `tests/integration/test_init.py`: `init` and `extension install` leave the same tree, except for timestamps; `init` offers `git init` only when Git is the only unmet requirement; declining, or `--non-interactive`, changes nothing; `specify` missing or too old gives the contract message, exit 1 and an unchanged tree; a 0.14.x or marker project is refused and pointed to `migrate`; user values in `specops.json` are kept [SC-013, SC-014]
- [X] T022 [P] [US2] In `tests/unit/test_extension.py`, replace the manifest-writing tests with the order of `specify` calls through `fake_specify`: add, one `use` per integration, the original default last (even with a single integration), then the workflows; a failure at each call restores the tree; only-`none` fails and restores. Keep the three tests about directive wording [SC-006]

### Implementation for User Story 2

- [X] T023 [P] [US2] Create `src/specops/templates/extension-readme.md` (what it is, requirements, `specops init`, link to the docs) and `src/specops/templates/setup-check.md` (R13). Remove `src/specops/templates/extensions.yml`.
- [X] T024 [P] [US2] Create `src/specops/snapshot.py` with the Snapshot of data-model §4: `take(root)`, `restore_all()`, `restore_foreign()`, `discard()`. Roots: `.specify/`, `specops.json`, and the command folders derived from the files in each integration's manifest (R6).
- [X] T025 [P] [US2] In `src/specops/nativereview.py`, replace `render_review(root, integration)` and `step_3a` with `render_review(root | None)`, producing the single Step 3a of contracts/extension-package.md with `__AGENT__` (R4). Keep the built-in map, the validation messages and the paragraph wording. Include every valid `native_review` entry, and raise only for invalid entries of installed integrations (FR-015).
- [X] T026 [US2] Create `src/specops/package.py` with `build(dest, root=None)`: move `_HOOK_SPECS` here as the single list of commands and hooks, build the manifest as a dictionary written as YAML (no template file needed) and render the 11 commands (frontmatter + setup paragraph + template), and copy both workflows, the README and the LICENSE. Read LICENSE from the installed distribution's metadata. Depends on T023, T025 (FR-011, FR-012, FR-013, FR-029)
- [X] T027 [US2] Move `detect_state` from `src/specops/migration.py` to `src/specops/extension.py` (both need it, and `migration` imports `extension`) and rewrite it as the three layers of data-model §3 and R10, keeping `absent`, `native`, `legacy` and `native+legacy`, and adding `package`. `migrate` refuses with a clear message until US4 (FR-025)
- [X] T028 [US2] Rewrite `install` in `src/specops/extension.py`: refuse unmet requirements; refuse old layouts, pointing to `migrate`; build the package in a temporary folder; return `unchanged` under the conditions of R7; take the snapshot; `extension add --dev … --force`; `integration use` for each installed integration and finally the original default; read `registered_commands`, and fail if none; `workflow add --dev` with the relative paths; `config.create_or_merge`; `restore_foreign`; on any failure `restore_all`. Report covered and skipped integrations. Delete the hand-written manifest, command and registry code, including the US1 additions (FR-014, FR-018, FR-019, FR-021, FR-022)
- [X] T029 [US2] Rewrite `run` in `src/specops/initializer.py` as: requirement check, then the `git init` offer, then `extension.install`. Delete `inject_block` and `install_review`; keep `scan_markers` and `remove_block` (FR-035, FR-036). Trim `tests/unit/test_injection.py` to those two functions, writing the marker blocks in the tests themselves.
- [X] T030 [US2] In `src/specops/cli.py`, update `init`, `extension install` and `extension status` to the result lines of contracts/cli.md; `status` also prints the Spec Kit version and never fails over a requirement. In `src/specops/speckit.py`, delete what no longer has a caller; keep what block detection and migration use.
- [X] T031 [US2] Adapt the remaining tests that used the old installer: `tests/unit/test_extension_lite.py`, `tests/unit/test_taskstoissues_readonly.py`, `tests/unit/test_lite_directive.py`, `tests/unit/test_implement_directive.py`, `tests/unit/test_converge_directive.py`, `tests/unit/test_cli.py`, `tests/integration/test_git_availability.py`, `tests/integration/test_review_asset.py`, `tests/integration/test_workflow_orchestration.py` and `doctor_healthy_repo` in `tests/conftest.py`. Read command text from the built package. Remove from `tests/integration/test_extension_lifecycle.py` the install tests now covered by T020 and T022.

**Checkpoint**: a clean project installs at both versions. Commit, but do not release before US4.

---

## Phase 5: User Story 3 - The review command has one name everywhere (Priority: P2)

**Goal**: Only `speckit.specops.review` is mentioned, outside the CHANGELOG and migration notes.

**Independent Test**: Search the shipped files for the old name, and check that each integration has exactly one SpecOps review command.

### Tests for User Story 3

- [X] T032 [P] [US3] In `tests/unit/test_package.py`, assert that the built package contains neither `specops-review` outside `speckit-specops-review` nor the command `specops.review` outside `speckit.specops.review`; and the same for `README.md`, `README.pt-br.md` and `docs/`, except in passages about migration. In `tests/integration/test_speckit_real.py`, assert exactly one review command per integration [SC-011]

### Implementation for User Story 3

- [X] T033 [US3] Replace the old name in `src/specops/templates/review.md`, `src/specops/templates/directives/implement.md`, and the docstrings of `src/specops/nativereview.py` and `src/specops/speckit.py`. In text an agent reads, say "the SpecOps review command (`speckit.specops.review`)", since each integration writes the separator differently. Remove the "legacy marker-block path" wording from `directives/implement.md` and `src/specops/templates/directives/tasks.md`: the command now always runs with the manifest present (FR-016)
- [X] T034 [US3] Replace the old name in `docs/commands.md`, `README.md` and `README.pt-br.md`, keeping both READMEs in step

**Checkpoint**: one name everywhere. Commit.

---

## Phase 6: User Story 4 - Existing installations migrate without loss (Priority: P2)

**Goal**: `specops extension migrate` moves any old layout to the package, or changes nothing.

**Independent Test**: Migrate a real 0.14.x layout with an in-progress ledger and another extension, then compare everything that must be kept.

### Tests for User Story 4

- [X] T035 [US4] In `tests/conftest.py`, add fixtures for the old layouts: `native_014` (the manifest, review files and workflow registry entries that 0.14.1 writes, captured once from the published version into `tests/fixtures/layout-0.14/`) and `marker_014` (the five injected blocks plus the old review files), each with `specops.json`, an in-progress `status.yaml` and the `git` extension installed
- [X] T036 [US4] Create `tests/integration/test_speckit_migration.py` (marker `speckit`): `native`, `legacy` and `native+legacy` become `package`; ledger and `specops.json` are byte-identical; the `git` extension's hooks and files are unchanged; no old review file, block, or top-level `commands:`/`specops:` key remains; prompts return to their content without blocks; a second run says `already on the package`; a migrated project can continue its IMPLEMENT and REVIEW phases; works with the network blocked [SC-005, SC-008, SC-011]
- [X] T037 [P] [US4] In `tests/unit/test_migration.py`, with `fake_specify` failing at each call, and with a corrupt block and a corrupt manifest, assert that the tree equals the one before. Unmet requirements refuse before any change, with the downgrade option. Replace the `BackupSet` tests [SC-006, SC-013]

### Implementation for User Story 4

- [X] T038 [US4] In `src/specops/migration.py`, implement `migrate` in the order of R10: requirements, snapshot, remove blocks, remove old review files (from the manifest, or from the `plan` path on marker projects), remove the SpecOps entries from `extensions.yml`, `extension.install`; `restore_all` on any failure. Delete `BackupSet` and `_rollback_native`. `absent` fails and points to `init` (FR-017, FR-026, FR-027)
- [X] T039 [US4] In `src/specops/cli.py`, update the `extension migrate` help and result lines. In `src/specops/doctor.py`, make `_domain_legacy` cover `native` as well, naming the state found (FR-025). Remove the old migration tests from `tests/integration/test_extension_lifecycle.py`.

**Checkpoint**: US2 to US4 can ship. Commit.

---

## Phase 7: User Story 5 - One lifecycle, managed by Spec Kit (Priority: P3)

**Goal**: Update, disable, enable and remove go through Spec Kit, and `doctor` reports any disagreement.

**Independent Test**: Run each command in turn and compare what SpecOps and Spec Kit report.

### Tests for User Story 5

- [X] T040 [P] [US5] Rewrite `tests/integration/test_extension_lifecycle.py` (marker `speckit`): `update` applies a changed package and says `unchanged` otherwise; `update` on a disabled installation keeps it disabled; disable and enable are reflected in `specify extension list` and in the hooks; `remove` leaves no SpecOps command or workflow in any integration, and keeps `specops.json` and ledgers unless `--purge`; every row of the state table in data-model §3; removing the extension directly with `specify` is seen as `absent` [SC-008]
- [X] T041 [P] [US5] In `tests/unit/test_doctor.py` and `tests/integration/test_doctor_cli.py`, seed each remaining row of the `doctor` table in contracts/cli.md and assert domain, id, severity and action code; all findings are `warning`; `doctor` and the ledger and gate commands work with no `specify` on `PATH` [SC-007, SC-009]

### Implementation for User Story 5

- [X] T042 [US5] In `src/specops/extension.py`, implement `update` (install path, then disable again if it was disabled), `disable`, `enable`, and `remove` (`workflow remove` for each, `extension remove --force`, then `--purge`), following the state table and using the snapshot for rollback. In `src/specops/cli.py`, update their help and result lines (FR-018, FR-022, FR-024)
- [X] T043 [US5] In `src/specops/doctor.py`, add the `speckit-cli`, `not-registered`, `setup-unfinished`, `version-mismatch` and `coverage-<id>` findings and the `upgrade_speckit` code, reusing the messages of `specifycli` (FR-023, FR-039)

**Checkpoint**: whole lifecycle through Spec Kit. Commit.

---

## Phase 8: User Story 6 - SpecOps can be found in Spec Kit's catalog (Priority: P3)

**Goal**: Each release carries an installable archive, and the catalog submission is ready.

**Independent Test**: Install the archive from a local URL, then complete the setup with `specops init`.

### Tests for User Story 6

- [X] T044 [P] [US6] In `tests/unit/test_package.py`, test the archive: `extension.yml` at the top level; version equal to the installed distribution; no absolute path or project data; `docs/catalog-submission.md` has every required field of the catalog form [SC-012]
- [X] T045 [P] [US6] In `tests/integration/test_speckit_real.py`, serve the archive on `127.0.0.1` and install it with `specify extension add specops --from <url>`, answering the confirmation; state is `package`, `doctor` reports `setup-unfinished`, and `specops init` completes it, after which `doctor` no longer does [SC-012]

### Implementation for User Story 6

- [X] T046 [US6] In `src/specops/package.py`, add the archive builder and `python -m specops.package <file.zip>`, with fixed timestamps and sorted entries (FR-028, FR-030)
- [X] T047 [US6] In `.github/workflows/release.yml`, add a job with `contents: write` that installs the built wheel, builds `specops-extension-<version>.zip`, and attaches it to the published release. In `.github/actions/package-smoke/action.yml`, build the archive from the installed wheel, so that a template missing from the wheel fails before release.
- [X] T048 [P] [US6] Create `docs/catalog-submission.md` with the content for each field of Spec Kit's extension submission form, the proposed catalog entry, and the steps to file it after the release and to update it later (FR-031)

**Checkpoint**: archive installable at both versions. Commit.

---

## Phase 9: Polish & Cross-Cutting Concerns

- [X] T049 [P] Update `README.md` and `README.pt-br.md` together: a requirements section at the top (Git, `specify` >= 0.15.1 kept installed, both ways out when Spec Kit is older), Quick Start with `specops init`, the two installable pieces (CLI and extension), and migration from 0.14.x (FR-032, FR-037)
- [X] T050 [P] Update `docs/commands.md` (`init`, `extension`, workflows, `doctor`) and `docs/stability.md` (minimum Spec Kit version, and the review rename before 1.0). Keep `tests/unit/test_stability_doc.py` passing.
- [X] T051 Under `## [Unreleased]` in `CHANGELOG.md`, describe the feature, starting with the breaking changes and what to do: Spec Kit >= 0.15.1, with the downgrade option; `specops extension migrate`; the review command's new name, with no alias; the `specops-lite` stop option is `abort`; `init` no longer changes prompts (FR-017, FR-037)
- [X] T052 Search `src/specops/` for code without callers after the rewrite, and for the words "marker", "inject" and "native extension manifest" in comments, docstrings and help texts, and remove or correct them. Run `ruff`, `mypy` and the full suite with coverage.
- [X] T053 Confirm that the ledger, gate, finding and approval tests have no diff against `main`, with `git diff --stat main -- tests/`, and that `.specify/memory/constitution.md` 1.16.0 and `src/specops/templates/` agree (FR-033, FR-034) [SC-009]
- [X] T054 (scenarios 1 to 14 done on 2026-12-15, 7 through a pseudo-terminal; section 3 done on 2026-12-15 with Claude Code 2.1.348, on the 0.15.1 design) Run every scenario of [quickstart.md](./quickstart.md) at 0.15.1 and at the latest release, in temporary projects, and record the results in the pull request. Scenario 7 and section 3 need a person at the terminal.
- [X] T055 In `ROADMAP.md`, mark Feature 029 as `MERGED`, as a commit in this feature's own pull request

---

## Phase 10: Code Review Findings

- [X] T056 Fix the seven findings of the 2026-12-15 code review that needed no spec change, each with a regression test: `src/specops/snapshot.py`, `src/specops/extension.py`, `src/specops/migration.py`, `src/specops/speckit.py` and `src/specops/nativereview.py`
- [X] T057 Deliver `src/specops/templates/directives/implement.md` in `before_implement`, and open the review cycle from the new `src/specops/templates/directives/implement-done.md` in `after_implement` (FR-013)
- [X] T058 Treat the agent command files SpecOps installs as managed paths in `src/specops/trace.py`, with a test that migrates and updates in the middle of a feature (FR-034)
- [X] T059 (0.15.1) Replace the per-stage commands with one internal command and rule files, in `src/specops/package.py` and `src/specops/templates/step.md`, and make every hook mandatory (FR-012)

---

## Dependencies & Execution Order

```text
Setup (T001-T003) → Foundational (T004-T006) → US1 → US2 → US3
                                                        └→ US4 → Polish
                                                        └→ US5 ↗
                                                        └→ US6 ↗
```

- **US1** needs only the foundation, and could be released alone.
- **US2** replaces the installer that US1 fixed, so it comes after it.
- **US3, US4, US5 and US6** need US2 and not each other. US4 and US5 both change `cli.py` and `doctor.py`, so do them in order.
- **Release rule**: US2, US3 and US4 ship together.
- **After the release, by the maintainer**: file the catalog submission (T048).

Within a story: tests first, then templates and modules, then the code that joins them, then the CLI.

## Parallel Opportunities

- Phase 2: T004 alongside T006. T005 follows T004.
- US1: T007 to T011 together; then T012 and T013 together.
- US2: T017, T018, T019, T021 and T022 together; then T023, T024 and T025 together.
- US5: T040 and T041 together. US6: T044, T045 and T048 together.
- Polish: T049 and T050 together.

### Parallel Example: User Story 2

```text
Task: "Create src/specops/templates/extension.yml, extension-readme.md and setup-check.md"   (T023)
Task: "Create src/specops/snapshot.py"                                                       (T024)
Task: "Single Step 3a with __AGENT__ in src/specops/nativereview.py"                         (T025)
```

## Implementation Strategy

1. **MVP = US1**: fixes what is broken today for every adopter. Stop and check it at both Spec Kit versions.
2. **US2 + US3 + US4**: the new packaging, usable by new and existing projects.
3. **US5 and US6**: full lifecycle and discovery.
4. **Polish**, then release `0.15.0` in its own pull request, following the project's release flow.

## Notes

- One commit per story; do not commit a story with failing tests.
- Run `pytest -m speckit` at the floor before closing each story, not only at the end.
- If a task shows that a Spec Kit fact in research.md is wrong, correct research.md first.
