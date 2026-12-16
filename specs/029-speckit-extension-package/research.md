# Research: Spec Kit Extension Package

**Date**: 2026-12-15 · **Plan**: [plan.md](./plan.md)

Every Spec Kit fact below was checked by running the real tool in throwaway projects, with
the network blocked, on both ends of the supported range: **0.15.1** (the floor, from PyPI)
and **1.5.1** (the latest). "Both" means the two behaved the same.

## R1. How to drive Spec Kit

**Decision**: Call the `specify` executable, found on `PATH`, through one small module
(`specifycli.py`). It finds the executable, reads `specify --version`, checks the floor and
runs commands with captured output and no stdin.

**Rationale**: `specify` normally lives in its own isolated environment, so SpecOps cannot
import it. This mirrors how `gitops.py` already wraps `git`. None of the commands used
prompts when stdin is closed.

**Alternatives considered**:
- *Import `specify_cli`.* Not importable in normal installs, and a heavy runtime dependency.
- *Keep writing Spec Kit's files by hand.* This is the cause of the defects being fixed.

## R2. Installing from the local package

**Decision**: Build the package in a temporary directory, then run
`specify extension add --dev <dir> --force`, then the switch loop of R3.

| Fact | Both |
|---|---|
| `--dev` is the only offline way to install a local package | yes |
| The package is copied into `.specify/extensions/specops/`, so the source may be temporary | yes |
| `--force` replaces an existing install, but drops the commands of non-active integrations | yes |
| `--force` **re-enables** a disabled extension | yes |
| All 11 real SpecOps texts arrive unmodified in Markdown skills and in TOML (0 differences) | yes |
| `extension update` looks only at catalogs | yes |

**Consequences**: every reinstall must be followed by R3. Updating a disabled installation
must disable it again.

`--dev` writes the active integration's commands as **symlinks**, which break when a
repository is cloned on Windows. Making that integration active again (the last step of R3)
replaces them with regular files, so R3 always ends that way, even with one integration.

## R3. Commands for every integration (FR-014)

**Decision**: After installing, run `specify integration use <id>` for each installed
integration, ending with the original default. Then read `registered_commands` in
`.specify/extensions/.registry` to learn which integrations received commands.

- Integrations that received none, such as `none`, are the skipped ones (FR-006).
- An integration in skills mode (`--skills`, or Copilot by default on 1.5.1) is recorded in the
  shared `registered_skills` list instead. That list names no integration, so it counts as
  covered when those skills exist next to its own.
- If no integration received any, installation fails and is rolled back.

**Rationale**: Spec Kit registers an extension only for the active integration. Switching is
its own supported way to register the others, and files of integrations left behind stay in
place. A sweep over every built-in integration found no failed switch among those that
could be installed (40 on 1.5.1, 34 on 0.15.1, not counting the integration used as the
starting point in each run).

The registry makes path rules unnecessary. Predicting the path from the `plan` command
worked for 37 integrations but failed for Forge, which uses its own naming, and cannot work
for Hermes, which installs into the user's home folder. The registry covers both.

**Side effects, and what SpecOps does about them**:

| Side effect | Version | Handling |
|---|---|---|
| Removes the executable bit from `.specify/scripts/bash/*.sh` | 0.15.1 only | Restore every pre-existing file SpecOps does not own, content and mode, from the R6 snapshot |
| Registers other enabled extensions in the same integrations | both | Accepted. Existing files, hooks and settings stay the same. It is what happens when a user switches. Documented in the spec. |
| User edits to templates, scripts and core commands | both | Preserved by Spec Kit (checked) |

**Alternatives considered**:
- *SpecOps writes the other integrations' files.* Needs a renderer for about 40 formats, and
  Spec Kit would not know those files exist.
- *Cover only the active integration.* Today every integration gets the review command, so
  this would be a regression.

## R4. Native-review text that survives a switch (FR-015)

**Decision**: Ship one review command whose Step 3a starts with
"Your integration is `__AGENT__`" and then lists one labelled paragraph per integration that
has a native reviewer, plus one for all the others. The paragraphs come from the built-in
map and from `native_review` in `specops.json`, read when the package is built.

**Rationale**: Spec Kit replaces `__AGENT__` with the integration id in every command it
writes, including after a switch (both versions). The text is therefore always right
without editing installed files, which a switch would overwrite.

**Trade-off**: a Gemini copy now also contains the paragraph labelled for Claude Code.
Feature 028 rendered one paragraph per copy, to avoid naming a command the integration does
not have. The explicit id and the label keep the choice unambiguous. One body that differs
per integration is not possible in an extension package.

**Alternatives considered**:
- *Rewrite the file after installing.* Lost on the next switch.
- *Have the agent read `specops.json` and choose.* Brings back the conditional wording that
  Feature 028 removed.

## R5. Workflows

**Decision**: Ship both workflows inside the package and register each with
`specify workflow add --dev .specify/extensions/specops/workflows/<id>`, using that relative
path.

- Spec Kit records the source path in a file that projects commit. The relative path avoids
  publishing the user's home folder (both versions). Spec Kit writes it with the platform's
  separator, so it differs between Windows and the others.
- `workflow add` runs the real validation, refuses invalid files with exit 1, and replaces an
  existing entry, including one written by SpecOps 0.14.x.

**Gate fixes**, accepted by both validators:

| Gate | Options | `on_reject` |
|---|---|---|
| clarify, checklist, analyze, converge | `run`, `skip` | `skip` |
| attest-root-cause, attest-public-contract | `clear`, `flag` | `skip` |
| eligibility-gate | `confirm`, `abort` | `abort` |
| halt-or-promote | `abort`, `promote` | `abort` |

Only `reject` and `abort` count as rejections, so `skip` and `flag` still reach later steps
as normal answers. The `halt-branch` step in `specops-lite` can never run any more and is
removed.

The review step changes from `specops.review` to `speckit.specops.review`. Spec Kit already
turned the old name into `/speckit.specops.review`, a command that was never installed.

## R6. All-or-nothing changes (FR-021, FR-027)

**Decision**: Before the first write, copy `.specify/`, `specops.json` and the integrations'
command folders to a temporary directory outside the project. On any failure, restore from
it. If restoring fails, keep the copy and print its location.

- The command folders are the parents of the files in each integration's manifest, such as
  `.claude/skills`. The whole `.claude/` is not copied, because it can hold large worktrees.
- The same copy provides the restore step of R3.
- It replaces `BackupSet` and `_rollback_native` in `migration.py`.

**Known limit**: files an integration keeps in the user's home folder (Hermes) are not
covered.

**Alternatives considered**: *`git stash` or checkout.* Would touch the user's uncommitted
work, and ignored files would be missed.

## R7. "Unchanged" (FR-022)

**Decision**: Build the package first and compare it with `.specify/extensions/specops/`
(ignoring Spec Kit's `.specify-dev/` folder). The result is `unchanged`, with nothing run or
written, when all of these hold: the package is identical, the registry lists SpecOps as
enabled, every integration with command files is in `registered_commands`, both workflows are
identical and registered, and `specops.json` exists.

A command file deleted by hand is not noticed. `specops extension update` after removing the
extension, or any package change, rewrites it.

## R8. How `doctor` detects an invalid workflow (FR-009)

**Decision**: Copy nothing into the project. Create a temporary folder with an empty
`.specify/`, and run `specify workflow add --dev <installed workflow>` there. Exit 1 means
Spec Kit rejects it. Without a usable `specify`, compare the file with the shipped one and
report a difference as "cannot be confirmed valid".

**Rationale**: It asks the Spec Kit the user really has, stays offline, leaves the project
untouched, and takes about 0.2 s per workflow. `specify workflow info` and `list` both report
success for an invalid workflow, so they cannot be used.

**Alternatives considered**: *Only compare with the shipped file.* If a future Spec Kit gets
stricter, it would say `ok` again, which is the defect being fixed.

## R9. Testing against the real Spec Kit (FR-004, FR-010)

**Decision**: Tests call the `specify` executable, marked `speckit`. `specify-cli` joins the
`dev` extra for Python 3.11+, since that is what it needs.

- Locally, the tests are skipped when `specify` is missing. In CI,
  `SPECOPS_REQUIRE_SPECKIT=1` turns a missing `specify` into a failure, so they can never be
  skipped silently.
- The Python 3.10 job installs `specify` with `uv tool install`, in its own environment.
  Because the tests never import it, they run on that job too. The spec allowed a skip there,
  and it is not needed.
- A new CI job pins `specify-cli==0.15.1` and runs the `speckit` tests at the floor. The
  normal jobs use the latest release.
- Failure paths use a fake runner in place of `specifycli.run`.
- Tests never use integrations that write outside the project.

`specify-cli` on PyPI is published by Spec Kit's own repository, which also recommends
`uv tool install specify-cli`.

## R10. Installation states and migration

**Decision**: Detect three independent layers and join those present with `+`:

| Layer | Signal |
|---|---|
| `package` | Spec Kit's registry lists `specops` |
| `native` | `extensions.yml` has a SpecOps hook with no `command`, or a SpecOps entry in the top-level `commands` or `specops` keys |
| `legacy` | A Spec Kit prompt contains a `SPECOPS:BEGIN` block |

`absent`, `native`, `legacy` and `native+legacy` keep their names and meaning.

Installing the package over a 0.14.x manifest replaces the hooks but leaves the top-level
`commands:` and `specops:` keys and the old review files. `migrate` therefore, in order:
checks the requirements, takes the snapshot, removes the blocks, removes the old review
files listed in the manifest, removes the SpecOps entries from `extensions.yml`, and installs.
Marker-only projects have no manifest, so their old review files are found from the `plan`
prompt path, with the existing function.

This is the only place that edits `extensions.yml` directly. Spec Kit has no command to
remove those entries, and the constitution names this exception.

## R11. Requirement check and downgrade (FR-020, FR-035 to FR-039)

**Decision**: One function returns every unmet requirement, and `init`, the `extension`
commands and `doctor` all print its result. Order: Spec Kit executable, Spec Kit version,
Spec Kit project, Git repository.

- `init` offers `git init` only when Git is the one thing missing.
- The downgrade line is omitted when the `package` layer is present.
- The message for a missing executable mentions projects created with `uvx`, which leaves no
  `specify` behind.
- Refusals keep exit code 1, as documented today.
- `extension status` and `doctor` never refuse.

## R12. Release archive and catalog (FR-028, FR-031)

**Decision**: `python -m specops.package <file.zip>` builds the archive with no project
configuration. The release job runs it from the installed wheel and attaches the file to the
release. It is not a `specops` command.

- Installing such an archive from a URL worked on both versions.
- The version comes from the installed distribution, and the release job already checks that
  against the tag.
- The catalog form's content goes in `docs/catalog-submission.md`.

## R13. Commands in a project that is not set up (FR-029)

**Decision**: One shared paragraph, placed at the top of every command by the package
builder: if `specops.json` is missing, do nothing else, say once that SpecOps is not set up
and that `pip install speckit-specops` and `specops init` finish the setup, and continue the
phase normally.

When `specops.json` exists but the CLI is missing, the directives' existing rules apply, some
of which stop on purpose.

## R14. Order of work for Story 1

**Decision**: Story 1 keeps the current installer and makes three small changes to it: the
new review file name, two lines that write valid TOML, and skipping integrations whose
manifest lists no files. Story 2 then deletes that installer code.

**Rationale**: The spec requires Story 1 to be testable on its own. The throwaway part is
about ten lines, and it leaves something releasable if Story 2 takes longer.
