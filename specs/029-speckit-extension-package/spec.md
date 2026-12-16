# Feature Specification: Spec Kit Extension Package

**Feature Branch**: `029-speckit-extension-package`

**Created**: 2026-12-15

**Status**: Draft

**Input**: User description: "vamos implementar a feature 29 do nosso roadmap" — ROADMAP.md, Feature 029 brief: "Make SpecOps compatible with current Spec Kit releases and repackage it as a native Spec Kit extension, in one release. First (P1, independently testable): make both workflows pass Spec Kit's own `validate_workflow` (gate `on_reject` fixes, lite stop options that really abort) with a test that runs the real validator, make the workflow's review step dispatch a command that exists, skip integrations without command files such as `none`, write a valid TOML review command for Gemini, accept BOM and legacy `integration.json`, and make `doctor` report an invalid workflow instead of `ok`. Then: ship an `extension.yml` whose hooks call registered `speckit.specops.*` commands holding today's directive text, install and manage it through `specify extension` and `specify workflow` instead of hand-writing `.specify/extensions.yml`, rename the review command to `speckit.specops.review` with a deprecation window for `/specops-review`, and migrate 0.14.x installations losslessly — without changing the ledger, gates or review process." Refined 2026-12-15: also publish SpecOps in the Spec Kit community catalog, rename the review command with no `/specops-review` alias because nothing depends on it, amend the constitution, include the Spec Kit behaviors found while writing this spec, make `specops init` install the extension package instead of injecting prompt blocks, and tell users about the Spec Kit requirement, including the downgrade option for those who do not want to update Spec Kit.

## Overview

SpecOps registers itself with Spec Kit by hand. It writes its own hook manifest,
command files and workflow registry entries. Spec Kit has moved on, and that approach
now fails in two ways:

- **Defects on current releases.** Spec Kit rejects both SpecOps workflows as invalid.
  The workflow's review step calls a command that is never installed. Some integrations
  break the installation or receive an unusable review command. `specops doctor`
  reports `ok` throughout.
- **Hooks that may never run.** Spec Kit treats a lifecycle hook as a *command to
  invoke*. SpecOps hooks name no command and carry their directive as prompt text,
  which Spec Kit does not show for mandatory hooks. The directives only work if the
  agent happens to read the manifest file itself. SpecOps is also missing from Spec
  Kit's list of installed extensions.

This feature fixes the defects first. It then ships SpecOps as a real Spec Kit
extension package, installed and managed by Spec Kit's own commands, and makes it
discoverable in Spec Kit's community catalog.

`specops init` becomes the front door to that package. Today it injects five directive
blocks into Spec Kit's prompts and installs no workflow, so the most obvious command
gives the least complete installation.

**Explicitly unchanged**: the ledger schema, the gate commands, the finding model, the
review process, and the text of the directives, except for the command names they
mention and what they do where SpecOps is not set up.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - SpecOps works on current Spec Kit releases (Priority: P1)

A maintainer on a current Spec Kit release installs SpecOps and runs the full or the
lightweight workflow. Spec Kit accepts both. Choosing to skip an optional step skips
it. Choosing to stop actually stops the run. The review step reaches a review command
that exists. Installation succeeds whatever mix of integrations the project has, and
`specops doctor` tells the truth when something is wrong.

**Why this priority**: These defects affect every adopter on a current release, in any
packaging. The validation test written here also protects every later story.

**Independent Test**: With no packaging change, run Spec Kit's real validator over both
shipped workflows and expect zero errors. Install into fixture repositories with
Claude Code, Gemini and `none`, and check each review command file.

**Acceptance Scenarios**:

1. **Given** the two shipped workflows, **When** Spec Kit's own validator checks them, **Then** it reports zero errors for both.
2. **Given** a run/skip gate, **When** the user chooses `skip`, **Then** the run continues and the decision is recorded as it is today.
3. **Given** a clear/flag attestation gate, **When** the user chooses `flag`, **Then** the run continues to the stop-and-ask step with the flagged answer recorded.
4. **Given** the lightweight workflow at its eligibility gate or its halt-or-promote gate, **When** the user chooses the stop option (`abort`), **Then** the run ends and no later step executes.
5. **Given** any installed integration that supports commands, **When** the full workflow reaches its semantic-review step, **Then** the command it dispatches is installed for that integration.
6. **Given** a project with Claude Code and `none`, **When** SpecOps installs, **Then** it succeeds, registers with Claude Code and skips `none`.
7. **Given** a project whose only integration is `none`, **When** SpecOps installs, **Then** it fails with a message saying no usable integration exists, and changes no file.
8. **Given** a project with Gemini, **When** SpecOps installs, **Then** the Gemini review command file is valid TOML containing the full review instruction.
9. **Given** an `integration.json` that starts with a UTF-8 byte-order mark, or uses the older single-`integration` shape, **When** SpecOps reads it, **Then** it resolves the same integrations Spec Kit does.
10. **Given** an installed SpecOps workflow that Spec Kit would reject, such as one left by 0.14.x, **When** the user runs `specops doctor`, **Then** it reports the problem and the action that fixes it, not `ok`.

---

### User Story 2 - SpecOps installs as a Spec Kit extension (Priority: P2)

A maintainer runs `specops init`. It checks the requirements, offers to create a Git
repository if there is none, and installs the package. `specops extension install` does
the same without asking questions, for scripts. SpecOps now appears in Spec Kit's list
of extensions. Every lifecycle hook names a registered command, and that command holds
the directive text. When an agent finishes a phase, Spec Kit's normal hook output tells
it exactly which SpecOps command to run.

**Why this priority**: It closes the design gap. Today whether a directive reaches the
agent depends on the agent reading a file nobody told it to read. It builds on the
Story 1 test.

**Independent Test**: Install into a clean fixture repository. Check that Spec Kit
lists SpecOps, that every SpecOps hook names a command, and that each command file
exists for every installed integration and contains its directive.

**Acceptance Scenarios**:

1. **Given** a clean Spec Kit project, **When** the user installs SpecOps, **Then** Spec Kit lists it as an enabled extension, its integration status stays OK, and both SpecOps workflows are registered.
2. **Given** an installed package, **When** Spec Kit renders any SpecOps hook, **Then** the hook names a `speckit.specops.<stage>` command, and that command contains the same directive text the hook carries in 0.14.x.
3. **Given** several usable integrations, **When** SpecOps installs, **Then** every SpecOps command exists for each of them, not only for Spec Kit's active one.
4. **Given** an installed package, **When** the user changes Spec Kit's active integration, **Then** every SpecOps command is still available and each integration's review command still gives the right native-review instruction.
5. **Given** an installation that is already current, **When** the user installs again, **Then** SpecOps reports `unchanged` and leaves the files untouched.
6. **Given** Spec Kit's command-line tool is missing, **When** the user runs `specops init` or `specops extension install`, **Then** it fails, says which version is needed and how to install it, and changes no file.
7. **Given** a Spec Kit older than the minimum, **When** the user runs either command, **Then** it fails, shows the version found and the version needed, and offers both ways out: update Spec Kit, or go back to SpecOps 0.14.x with the exact command. No file changes.
8. **Given** hooks or extensions from other owners, **When** SpecOps installs, **Then** their existing files, hooks and settings are unchanged. Spec Kit may also make their commands available in the project's other integrations, as it does whenever the user switches integration.
9. **Given** the same clean project, **When** it is set up with `specops init` or with `specops extension install`, **Then** the result is the same.
10. **Given** a project with no Git repository that meets the Spec Kit requirement, **When** the user runs `specops init`, **Then** it offers to create one and continues. Declining, or running non-interactively, stops with nothing changed.
11. **Given** a project with the 0.14.x manifest or marker-injected blocks, **When** the user runs `specops init`, **Then** nothing changes and the user is directed to `specops extension migrate`.

---

### User Story 3 - The review command has one name everywhere (Priority: P2)

The review command becomes `speckit.specops.review`, the name Spec Kit's workflow
engine and extension system both understand. `/specops-review` is removed, with no
alias: the workflow, directives and documents that refer to it change in the same
release. People who type the old command use the new name after they migrate.

**Why this priority**: An extension may only register commands in its own namespace, so
the package needs this name. Keeping a second name would mean hand-writing one more
file per integration, which is the machinery this feature removes.

**Independent Test**: Install and migrate fixtures, then check that each usable
integration has exactly one SpecOps review command, under the new name.

**Acceptance Scenarios**:

1. **Given** an installation, **When** the user invokes the new review command, **Then** it performs the same review as `/specops-review` does in 0.14.x, including the per-integration native-review step and `native_review` overrides.
2. **Given** a project that has `/specops-review`, **When** it migrates to the package, **Then** the old command is removed from every integration and the new one is present.
3. **Given** a 0.14.x project whose SpecOps was upgraded but which has not migrated yet, **When** the user invokes `/specops-review`, **Then** the installed file still works, because the commands it calls have not changed.
4. **Given** any SpecOps directive, workflow or document, **When** it mentions the review command, **Then** it uses the new name. Only the CHANGELOG and the migration notes mention the old one.

---

### User Story 4 - Existing installations migrate without loss (Priority: P2)

A project on 0.14.x upgrades SpecOps and runs `specops extension migrate`. It moves to
the extension package with its configuration, ledgers and other extensions' entries
intact. Until it migrates, SpecOps tells the user that a migration is available.

**Why this priority**: Every existing adopter has the hand-written manifest or the
blocks that `specops init` used to inject. The package cannot ship without a safe way to
reach it.

**Independent Test**: Build a fixture with the real 0.14.x layout, an in-progress ledger
and a foreign extension's entries. Migrate, then compare configuration, ledgers and
foreign entries with their originals.

**Acceptance Scenarios**:

1. **Given** a 0.14.x installation, **When** the user asks for the extension status or runs `specops doctor`, **Then** it is reported as a distinct state, with `specops extension migrate` as the next action.
2. **Given** that installation, **When** the user migrates, **Then** it becomes a package installation, no 0.14.x hook, command or workflow entry remains, and `specops.json`, every ledger and every foreign entry are unchanged.
3. **Given** a project on the older marker-injected layout, alone or mixed with the 0.14.x one, **When** the user migrates, **Then** it moves directly to the package.
4. **Given** a failure partway through, **When** the migration stops, **Then** the project returns to its state before the migration and the error is reported.
5. **Given** a project already on the package, **When** the user migrates, **Then** nothing changes.
6. **Given** a feature in the middle of implementation or review, **When** the project migrates, **Then** the feature continues from the same ledger state.
7. **Given** an unmigrated project whose Spec Kit is older than the minimum, **When** the user upgrades SpecOps, **Then** ledger and gate commands keep working, and `specops doctor` and `migrate` show both ways out: update Spec Kit, or go back to SpecOps 0.14.x.

---

### User Story 5 - One lifecycle, managed by Spec Kit (Priority: P3)

A maintainer updates, disables, enables or removes SpecOps with the same `specops
extension` commands as today. Those commands now use Spec Kit's own extension and
workflow management, so both tools always agree on the state. If they ever disagree,
`specops doctor` says so.

**Why this priority**: It removes duplicated machinery and prevents drift. Installing and
migrating deliver the value first.

**Independent Test**: Run each lifecycle command in turn on a package installation, and
compare what SpecOps and Spec Kit each report after every step.

**Acceptance Scenarios**:

1. **Given** a package installation and a newer SpecOps version, **When** the user updates, **Then** commands, hooks and workflows match the new version, with no network access.
2. **Given** a package installation, **When** the user disables SpecOps, **Then** Spec Kit lists it as disabled, its hooks no longer run, and configuration and ledgers remain. **When** the user enables it again, **Then** the earlier state returns.
3. **Given** a package installation, **When** the user removes SpecOps, **Then** Spec Kit no longer lists it, its commands and workflows are gone for every integration, and configuration and ledgers remain unless `--purge` is given.
4. **Given** SpecOps files are present but Spec Kit does not list the extension, **When** the user runs `specops doctor`, **Then** it reports the mismatch and how to repair it.

---

### User Story 6 - SpecOps can be found in Spec Kit's catalog (Priority: P3)

Someone who uses Spec Kit but has never heard of SpecOps searches the catalog and finds
it. They can install the package straight from its published release, and SpecOps tells
them how to finish the setup.

**Why this priority**: It is how Spec Kit users discover extensions. It depends on the
package from Story 2 and on a published release, and existing users do not need it.

**Independent Test**: Build the release archive, install it into a clean project with
Spec Kit's own install-from-URL command, and check the result. Run the same content
checks the catalog's submission form asks for.

**Acceptance Scenarios**:

1. **Given** a published SpecOps release, **When** a user installs its extension archive directly through Spec Kit, **Then** the installation succeeds and Spec Kit lists SpecOps at that release's version.
2. **Given** a project where the package was installed that way and SpecOps was never set up, **When** a lifecycle hook runs a SpecOps command, **Then** the command does not block the phase, records nothing, and says how to finish the setup.
3. **Given** that project, **When** the user runs `specops extension install`, **Then** the installation is completed in place: configuration, both workflows and every usable integration.
4. **Given** the catalog has accepted the submission, **When** a user searches Spec Kit's catalog for `specops`, **Then** it appears with its description, version and required tools.

---

### Edge Cases

- **Extension removed or disabled directly through Spec Kit.** SpecOps reports the real state and does not assume it is still installed. Running install or enable restores it.
- **Init, install or update on a 0.14.x project that has not migrated.** SpecOps changes nothing and points to `specops extension migrate`. It never creates a mix of both layouts.
- **Package version and installed SpecOps version differ**, for example after upgrading only one of them. `specops doctor` reports it, and updating aligns them.
- **Integration added after SpecOps was installed.** `specops doctor` reports that the integration lacks SpecOps commands. Updating adds them.
- **Unknown integration with no command files.** It is treated like `none`: skipped and named in the output, not an error.
- **Broken integration.** An integration that should have command files but whose manifest is missing or corrupt still fails the installation, as today. Only integrations that have no command files by design are skipped.
- **The user edited an installed SpecOps command.** Updating replaces it, as today. SpecOps-owned files are not a customization point.
- **Stopping the lightweight workflow at halt-or-promote.** The lane record stays open and can be resumed, closed or promoted later. Nothing is lost.
- **Workflow run in progress during an upgrade.** The new definition applies to new runs. SpecOps does not rewrite runs already in progress.
- **Project below the supported Spec Kit version.** Installing and migrating refuse, changing nothing, and show both ways out. An existing 0.14.x installation keeps working as it did.
- **Spec Kit downgraded after the project moved to the package.** SpecOps 0.14.x does not understand the package, so the message only recommends updating Spec Kit and does not offer the SpecOps downgrade.
- **Several requirements missing at once.** SpecOps lists all of them in one message, so the user does not find them one by one.
- **Projects set up by the old `specops init`.** Their injected blocks keep working and are never edited again by `init`. They receive new directive text only after migrating.

## Requirements *(mandatory)*

### Functional Requirements

**Compatibility (Story 1)**

- **FR-001**: Both shipped workflows MUST pass Spec Kit's own workflow validation with zero errors, at the declared minimum version and at the latest release.
- **FR-002**: In a run/skip or clear/flag gate, either answer MUST let the run continue, with the answer available to later steps and recorded as today.
- **FR-003**: In the lightweight workflow, the stop option of the eligibility and halt-or-promote gates MUST be named `abort` and MUST end the run before any later step executes.
- **FR-004**: An automated test in continuous integration MUST run Spec Kit's real validator, not a reimplementation, over every shipped workflow. Spec Kit MUST remain a development-only dependency of the SpecOps package.
- **FR-005**: The workflow's semantic-review step MUST dispatch a command that SpecOps installs for every usable integration.
- **FR-006**: Installation MUST skip integrations that have no command files by design and name them in its output. It MUST fail, changing nothing, only when no usable integration remains or a usable integration cannot be resolved.
- **FR-007**: Each installed command file MUST be valid in its integration's native format, including TOML for Gemini.
- **FR-008**: SpecOps MUST accept `.specify/integration.json` with a UTF-8 byte-order mark and in the legacy single-`integration` shape.
- **FR-009**: `specops doctor` MUST report an installed SpecOps workflow that Spec Kit would reject, with the action that fixes it. It MUST stay read-only and MUST work offline.
- **FR-010**: Both workflows and the extension package MUST declare the same minimum Spec Kit version, at least `0.15.1`, and SpecOps MUST be tested at that version.

**Extension package (Stories 2 and 3)**

- **FR-011**: The SpecOps distribution MUST include a Spec Kit extension package with the id `specops`, so that installing needs no network access.
- **FR-012**: Every SpecOps lifecycle hook MUST name the registered command `speckit.specops.step`, which points the agent to the rules of that hook. The package MUST NOT add any other command besides the review, every hook MUST run without the user, and no hook may depend on its prompt text to deliver a directive. *(Changed in 0.15.1: 0.15.0 had one command per stage.)*
- **FR-013**: The package MUST carry one rule file per hook, with the directive text that the matching 0.14.x hook delivers, from the same single source, changed only for command names and FR-029. Hook points MUST stay the same, with one exception: the implementation directives MUST run before `/speckit.implement`, because they govern how every task is done, and a separate command MUST open the review cycle after it.
- **FR-014**: After install or update, every SpecOps command MUST exist for each installed usable integration, including those that are not Spec Kit's active one.
- **FR-015**: Each integration's review command MUST give that integration's native-review instruction (Feature 028), including `native_review` overrides, and this MUST remain true after the user changes the active integration through Spec Kit.
- **FR-016**: The review command MUST be `speckit.specops.review` on every installation path. No `/specops-review` alias is shipped.
- **FR-017**: Migrating MUST remove the old `/specops-review` command file from every integration. The CHANGELOG MUST list the rename as a breaking change, with the action to take.

**Lifecycle (Stories 2 and 5)**

- **FR-018**: `specops extension install`, `update`, `disable`, `enable` and `remove` MUST use Spec Kit's own extension and workflow management, and MUST NOT write Spec Kit's extension or workflow registries directly.
- **FR-019**: SpecOps MUST itself manage only what Spec Kit does not provide: `specops.json`, the ledgers, the review instruction per integration, and command coverage of non-active integrations.
- **FR-020**: When Spec Kit's command-line tool is missing or below the minimum version, every command that needs it MUST fail before changing anything, with the message FR-038 describes.
- **FR-021**: If a step fails during install, update or migrate, SpecOps MUST report it, exit non-zero, and leave no partial installation. `init`, `install` and `update` on a 0.14.x or marker-injected installation MUST change nothing and direct the user to `migrate`.
- **FR-022**: The existing guarantees MUST hold: repeating an operation reports `unchanged`, foreign entries are preserved, configuration and ledgers are kept on disable and remove, and `--purge` deletes them.
- **FR-023**: `specops doctor` MUST report when SpecOps files are present but Spec Kit does not list the extension, when an installed usable integration lacks SpecOps commands, when the package was installed directly through Spec Kit and its setup was never finished, and when the package and the installed SpecOps versions differ.
- **FR-024**: `specops extension update` MUST apply the package shipped with the installed SpecOps, and MUST NOT depend on Spec Kit's catalog-based update.

**Migration (Story 4)**

- **FR-025**: State detection MUST distinguish the package installation from the 0.14.x hand-written manifest, in both human and machine output, while keeping the existing states.
- **FR-026**: `specops extension migrate` MUST move a 0.14.x, marker-injected or mixed installation to the package, preserving `specops.json`, every ledger and every foreign entry, and leaving no superseded SpecOps hook, command or workflow entry.
- **FR-027**: A failed migration MUST restore the project to its earlier state.

**Catalog (Story 6)**

- **FR-028**: Each SpecOps release MUST publish an extension archive that Spec Kit can install directly from its URL. Its declared version MUST equal the release version, and the release MUST fail if they differ.
- **FR-029**: In a project where SpecOps is not set up, every SpecOps command MUST leave the lifecycle phase unblocked, record nothing, and say how to finish the setup.
- **FR-030**: `specops extension install` MUST complete a package that was installed directly through Spec Kit.
- **FR-031**: The package MUST meet the community catalog's published submission requirements, and the submission content MUST be prepared in the repository. The maintainer files the submission after `0.15.0` is published.

**Documentation and boundaries**

- **FR-032**: The README Quick Start MUST use `specops init`, with `specops extension install` described as the form for scripts. Both language versions of the README, the command reference, the stability document and the CHANGELOG MUST reflect this feature.
- **FR-033**: The project constitution MUST describe the extension package as the primary delivery path, `speckit.specops.review` as the review command, and Spec Kit's command-line tool as a requirement of the extension lifecycle (amended to 1.16.0 with this spec).
- **FR-034**: The ledger schema, gate commands, exit codes, finding model, review process and approval gates MUST NOT change, with one exception: the drift gate MUST treat the agent command files SpecOps installs, and the old review command, as SpecOps-managed, so that updating or migrating in the middle of a feature does not reject it. The `specops init` command and its `--non-interactive` option MUST remain.

**Entry point and requirements (Stories 2 and 4)**

- **FR-035**: `specops init` MUST check the requirements, offer to create a Git repository when there is none, and then perform the same installation as `specops extension install`. It MUST check the Spec Kit requirement before offering to create the repository.
- **FR-036**: SpecOps MUST NOT inject directive blocks into Spec Kit's prompts any more. It MUST keep recognizing and removing existing blocks so that projects can migrate.
- **FR-037**: The Spec Kit requirement MUST be visible before installing: in the requirements section at the top of the README, which is also the package's PyPI page, and in the CHANGELOG entry for `0.15.0`, both with the downgrade option.
- **FR-038**: A requirement message MUST list every unmet requirement at once, with the version found, the version needed and how to fix it. For a project not yet on the package, it MUST also give the command to go back to the last compatible SpecOps, `pip install "speckit-specops<0.15"`, and say that the version limit also applies to other installers. For a project already on the package, it MUST recommend only updating Spec Kit.
- **FR-039**: `specops doctor` MUST report the Spec Kit version found against the minimum, with the same guidance as FR-038, and MUST keep working when Spec Kit's command-line tool is missing. Ledger and gate commands MUST NOT require Spec Kit's command-line tool.

### Key Entities

- **Extension package**: What Spec Kit installs. It has an identity (`specops`), a version, a minimum Spec Kit version, the SpecOps commands and the lifecycle hooks.
- **SpecOps command**: One per lifecycle stage plus the review. It has a name in the `speckit.specops` namespace and a directive body, and is rendered for each integration.
- **Usable integration**: An installed Spec Kit integration that has command files. `none` is not one.
- **Installation state**: How SpecOps is present in a project: absent, marker-injected, 0.14.x manifest, package, or a mix.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Spec Kit's own validator reports 0 errors across both shipped workflows, down from 8 today, at both the minimum and the latest supported version, checked on every change.
- **SC-002**: 100% of SpecOps lifecycle hooks name a command, and 100% of those commands exist for every usable integration in a fixture with at least three integrations, one of them TOML-based and one `none`.
- **SC-003**: Choosing the stop option in the lightweight workflow ends the run with 0 later steps executed.
- **SC-004**: After a clean install, Spec Kit lists SpecOps as an enabled extension and reports its integration status as OK.
- **SC-005**: A 0.14.x project migrates with one command. Its configuration, ledgers and foreign extensions' entries keep their content, and no superseded SpecOps entry remains.
- **SC-006**: A migration interrupted by a failure at any step leaves the project as it was before.
- **SC-007**: `specops doctor` reports 100% of the seeded faults: an invalid workflow, an extension Spec Kit does not list, an integration without SpecOps commands, an unfinished setup, mismatched versions, and an installation that needs migrating.
- **SC-008**: Install, update and migrate complete with no network access.
- **SC-009**: The existing ledger, gate, finding and approval tests pass without changes to what they expect.
- **SC-010**: After the user changes the active integration, every usable integration's review command still names its own native reviewer, or states that it has none.
- **SC-011**: After install or migration, every usable integration has exactly 1 SpecOps review command, and 0 files named for `/specops-review` remain.
- **SC-012**: The published release archive installs into a clean project with one Spec Kit command, and the submission content covers 100% of the catalog form's required fields.
- **SC-013**: With Spec Kit missing or too old, the first SpecOps setup command names the requirement and how to fix it, gives the downgrade option to every project not yet on the package, and changes 0 files.
- **SC-014**: `specops init` and `specops extension install` leave identical installed files in identical projects, and no Spec Kit prompt file is changed by either.

## Assumptions

- **Scope and release.** All stories ship together as `0.15.0`, per the roadmap's 2026-12-15 build sequence. Story 1 is implemented first and stays independently testable.
- **Observed Spec Kit behavior.** These facts were checked in throwaway projects, against Spec Kit 1.5.1 while writing this spec and against the `0.15.1` minimum during planning:
  - The validator reports four gate errors in each shipped workflow, and Spec Kit refuses to register a workflow that fails validation.
  - Installing an extension registers its commands only for the active integration. FR-014 therefore goes beyond what Spec Kit does alone.
  - Changing the active integration rewrites that integration's extension commands from the package, discarding edits to the installed files. FR-015 therefore cannot rely on editing files after installation.
  - Spec Kit has no way to register one extension's commands for a non-active integration. Making an integration active, then restoring the original, registers every enabled extension there, not only SpecOps.
  - Spec Kit's extension update only considers extensions from its catalog, so updating a locally installed package means reinstalling it.
  - Installing the package over a 0.14.x manifest leaves old SpecOps command entries behind, so migration has to remove them.
  - Spec Kit's built-in community catalog is discovery only. Users can find SpecOps there but install it from its release URL, not by name.
  - An extension archive must have its manifest at the top level, so GitHub's automatic source archive of this repository will not work. The release needs its own archive.
  - The id `specops` was free in the community catalog on 2026-12-15.
- **Spec Kit is available.** Requiring its command-line tool for `specops init` and the `specops extension` commands is acceptable, because a Spec Kit project was created with it. Gate and ledger commands still do not need it.
- **Two ways in.** `specops init` is the recommended path, because it works offline and sets everything up. The catalog adds discovery and a second entry point.
- **Dropping prompt injection now.** The roadmap kept the old `init` behavior until the next major release. That changed because SpecOps is at `0.x`, this feature already brings a migration, and two installers would double the tests and documentation. The cost is that new setups need Spec Kit `0.15.1` or newer.
- **When the warning can appear.** Python installers do not show a package's own messages during installation, so SpecOps warns in the README, the CHANGELOG and its first setup command.
- **Going back to 0.14.x is safe only before migrating.** The refused commands change nothing, so a project that has not migrated can return to SpecOps 0.14.x as it was.
- **The listing is not a merge condition.** Spec Kit's maintainers decide whether and when to accept the submission, and it needs a published release. This feature is done when the archive and the submission content are ready. Each later release needs an update submission to keep the listing current.
- **No alias.** The published stability policy asks for one on renames, but it applies from `1.0.0-rc`, and slash commands are not among its frozen surfaces. SpecOps is at `0.x`.
- **Validation in `doctor`.** Spec Kit may not be importable from SpecOps, so how `doctor` detects an invalid workflow is a planning decision. FR-009 fixes the outcome only.
- **Test environment.** Spec Kit 1.5.1 needs a newer Python than the oldest one SpecOps supports. The validator test may skip that one version, but must run on at least one required continuous-integration job.
- **Out of scope**, per the roadmap: ledger, gate, finding and review changes, new orchestration and Spec Kit agent `events`.
- **Changed in 0.15.1.** The maintainer pointed out that SpecOps must act inside Spec Kit's commands, not add commands for the user. The scenarios of User Story 2 that mention `speckit.specops.<stage>` commands describe 0.15.0. A prototype and a full run with Claude Code (specify, plan, tasks, implement and review) showed that the agent reads the right file at each hook.
- **Found in code review.** Two exceptions were added to FR-013 and FR-034 after the code review, and approved by the maintainer. In 0.14.x the hook manifest delivered the implementation directives in `after_implement`, after the work was done; `specops init` had them in the prompt, so moving it to the package would have been a regression.
- **Injected blocks and the drift gate.** Migrating a project that has injected blocks also changes Spec Kit's own prompts. The drift gate still asks for those to be acknowledged, because they are not SpecOps files.
- **Dependencies.** Features 005 (native extension), 007 (workflows), 022 (lifecycle recording hooks) and 028 (per-integration review).
- **No self-application.** Everything is verified through test fixtures, never by installing SpecOps in this repository.
