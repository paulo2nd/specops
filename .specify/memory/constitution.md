<!--
Sync Impact Report
==================
Version change: 1.16.0 → 1.17.0
Rationale (1.17.0, 2026-12-15): MINOR amendment landed with SpecOps 0.15.1. SpecOps 0.15.0
delivered each directive as its own command, which put 12 entries in the user's menu and
left two of them waiting for the user. TWO principles are touched:
- Principle I gains the rule that SpecOps acts inside Spec Kit's commands: the review is
  the only command meant for people.
- Principle IV: directives are files the agent reads. One internal command, named by every
  lifecycle hook, points the agent to the file of that hook, and every hook is mandatory.
Directive CONTENT is unchanged. MINOR bump: a rule is added and none is removed.
Templates updated in the same change set: src/specops/templates/step.md (new),
directives/implement.md and directives/implement-done.md (wording).

Previous entry (1.15.0 → 1.16.0):
Rationale (1.16.0, 2026-12-15): MINOR amendment landed with
specs/029-speckit-extension-package (Spec Kit Extension Package), at the specify
stage. TWO principles and the Technical Constraints are touched:
- Principle I: the primary delivery path is now a Spec Kit extension package managed by
  `specify extension` / `specify workflow`, not a hand-written
  `.specify/extensions.yml`. Spec Kit treats a hook as a command to invoke and does not
  render a mandatory hook's prompt, so directives carried as prompt text reached the
  agent only by chance. Marker-delimited injection is RETIRED as an install path:
  `specops init` installs the package. Existing blocks keep working until the project
  migrates, and SpecOps only recognizes and removes them.
- Principle IV: directives are delivered as registered `speckit.specops.*` commands that
  the hooks name. The review command is `speckit.specops.review`; `/specops-review` is
  removed with no alias. Directive CONTENT is unchanged apart from command names and the
  not-set-up behavior, which a direct install from Spec Kit's catalog makes reachable.
  The implementation directives run before `/speckit.implement`, since they govern every
  task, and a separate command opens the review cycle when it ends. The drift gate also
  excludes the agent command files SpecOps installs, which change when SpecOps is updated
  or migrated in the middle of a feature.
- Technical Constraints: the `specify` executable is required by the extension lifecycle
  only (never by ledger or gate commands), the requirement must be stated up front with
  a downgrade option, and `specify-cli` is a development-only
  dependency for validating shipped workflows with the real engine.
No principle is removed or redefined: Principle I's additive, never-destructive intent is
strengthened, since SpecOps stops editing Spec Kit's prompts. MINOR bump: a delivery
vehicle is replaced, the same class of change as 1.4.0.
Propagation: .specify/templates/ needs no change. The templates under
src/specops/templates/ (review.md, directives, workflows, extensions.yml) change in the
implementation of the same feature branch and MUST land in the same pull request.

Previous entry (1.14.0 → 1.15.0):
Rationale (1.15.0, 2026-09-29): MINOR amendment landed with
specs/028-native-code-review (Native Code Review in /specops-review). ONE principle is
touched:
- Principle IV (Token-Optimized Review) is BROADENED. The review directive mentioned a
  native code reviewer only as a conditional example ("if your environment provides…,
  e.g. /code-review"). In an adopter run the review executed in a subagent without
  Claude Code's Skill tool: /code-review never ran, the reviewer fell back to a manual
  pass without saying so, and three rounds of verdicts carried no trace of it. The
  directive is now rendered per installed integration from a built-in map (today only
  Claude Code's `/code-review` via the Skill tool) plus optional `specops.json` →
  `native_review` overrides; invoking the native reviewer is mandatory where one
  exists, a delegated subagent must have the invocation mechanism, and a native review
  that did not run is recorded as an advisory `native-review-not-run` finding.
No principle is removed or redefined. Nothing is persisted: ledger stays v9, and the
CLI command set, finding model and approval gates are unchanged. SpecOps does not
verify that the native reviewer ran — the clause records, it does not validate.
MINOR bump: materially expanded guidance on a non-removed principle. Templates updated
in the same change set: src/specops/templates/review.md (Step 3a becomes the
`{{native_review}}` placeholder, rendered by src/specops/nativereview.py). Verified by
the feature's own fixtures, never against this repository (No Self-Application).

Previous entry (1.13.0 → 1.14.0):
Rationale (1.14.0, 2026-09-02): MINOR amendment landed during /speckit-implement of
specs/027-cross-round-review-coverage, User Story 3. TWO principles are touched:
- Principle II is NARROWED (a documented narrowing of the Feature 025 carve-out, not
  a removal). That carve-out said the review coverage guard "never blocks on a benign
  history rewrite". Since Feature 027 the guard credits a round only with what it can
  still verify: a `reviewed_range` whose endpoints no longer resolve contributes no
  coverage, so approval fails closed naming the product paths left unaccounted for.
  Silently crediting a range nothing can verify was the silent-credit half of issue
  #76. The narrowing is bounded and the bound is structural: a rewrite orphans a chain
  SUFFIX, so `derive_range` always falls back to a full re-anchor, and the guard raises
  before `finalize` so the round is still open on disk — recovery is one
  `specops handoff record-scope` on that round, consuming no review round. A rewrite
  costs a re-scope, never a re-review. `reconcile` still does NOT verify these
  endpoints; that half of the carve-out is untouched.
- Principle IV (Token-Optimized Review) is BROADENED: approval's coverage test is now
  stated per path — it fails closed while any product path changed since the baseline
  has never been reached by a recorded round, and names them (bounded at ten, with the
  total always stated). This test is ADDITIVE to Feature 025's chain checks, which
  remain: a set difference cannot see a path reached by an earlier round and re-touched
  after the last one, so the anchor / frontier-resolvable / unreviewed-tail checks stay
  exactly as they were, with their messages unchanged.
No principle is removed or redefined. Ledger schema stays v9, no migration; nothing
new is persisted (coverage is derived at evaluation time). `specops preflight` stays
byte-for-byte read-only, and the round cap, finding lifecycle and gate suite are
untouched. MINOR bump: one principle narrowed, one broadened, neither removed. No
Principle IV directive or template asset changes in this amendment (the directive
change landed in 1.13.0 with its template edit, as Governance requires). Verified by
the feature's own fixtures, never against this repository (No Self-Application).

Previous entry (1.12.0 → 1.13.0):
Rationale (1.13.0, 2026-09-02): MINOR amendment landed during /speckit-implement of
specs/027-cross-round-review-coverage (Cross-Round Review Coverage), User Story 1.
ONE principle is touched, and only its emission clause:
- Principle IV (Token-Optimized Review) is BROADENED. The clause read that a
  corrective round covers "prev_to..HEAD plus open findings' files"; that is no
  longer all `specops handoff record-scope` emits. It stays the round's stated
  **priority**, and the command now also prints the full `baseline..HEAD` product
  set with the remainder labelled **not yet re-verified this round**. The narrowing
  becomes a recommendation the reviewer can see past instead of a boundary the tool
  enforces invisibly: a defect an earlier round missed was structurally invisible to
  every round that followed (issue #76 — an adopter's out-of-band full-baseline review
  found two blocking defects in one feature inside that blind spot, and a cross-tenant
  data leak in another after four rounds, one of which ended APPROVED). Declining to
  read part of the baseline for context-budget reasons stays legitimate; the directive
  now requires the reviewer to record that decision rather than letting the tool make
  it silently.
No principle is removed or redefined; nothing is persisted and no gate behavior
changes in this amendment (the coverage guard is untouched here — it is narrowed
separately in User Story 3). Ledger schema stays v9, no migration. The `record-scope`
JSON gains two optional keys (`baseline_paths`, `not_reverified_paths`) — additive
under the Feature 021 stability policy, so `handoff.OUTPUT_VERSION` stays 1.
MINOR bump: materially expanded guidance on a non-removed principle; the additive/
never-destructive intent is preserved. Templates updated in the same change set:
src/specops/templates/review.md (Step 3 corrective-round scoping). Verified by the
feature's own fixtures, never against this repository (No Self-Application).

Previous entry (1.11.0 → 1.12.0):
Rationale (1.12.0, 2026-08-02): MINOR amendment landed during /speckit-implement of
specs/025-review-round-integrity (Review Round Integrity). Feature 025 hardens the
multi-round semantic review; TWO principles are touched, both additively:
- Principle IV (Token-Optimized Review) is BROADENED: the review agent records each
  Step-3 round's git-derived reviewed scope (`specops handoff record-scope`; anchor =
  baseline..HEAD, corrective = prev_to..HEAD), approval fails closed unless the union
  of recorded scopes covers baseline..HEAD (the coverage guard — record, do not
  validate; it never judges a finding's merit), and a configurable round cap
  (`review_round_cap`, default 10) turns an over-long loop into a Stop-and-Ask halt.
- Principle II is NARROWED (a documented carve-out, not a removal): the "every
  registered commit MUST exist / reconcile blocks on divergence" invariant is scoped
  to work/task commits and the baseline; the review-round `reviewed_range` endpoints
  are deliberately exempt (like the `(human)` sentinel) because an ordinary rebase can
  orphan a historical review HEAD and SpecOps must not block on that benign rewrite.
Ledger v7→v8 (additive optional `reviewed_range`/`review_role` on a review cycle and
`review_halt` on the document; pure version bump, no backfill). `specops preflight`
stays byte-for-byte read-only (the new writes are `handoff`/`status` mutations). MINOR
bump: additive guidance plus a narrowed-but-not-removed invariant; the additive/
never-destructive intent is preserved. Templates updated in the same change set:
src/specops/templates/review.md (Step 3 anchor/corrective scoping + round-cap note).
Verified by the feature's own fixtures, never against this repository (No Self-Application).

Previous entry (1.10.0 → 1.11.0):
Rationale (1.11.0, 2026-08-01): MINOR amendment landed during /speckit-implement of
specs/024-proportional-test-evidence (Test Execution Only at the Review Gate). Test
execution moves out of the development phase to the review gate: `complete-task --auto`
now records mechanical commit + `CODE_DIFF` evidence and runs **no** test (on the happy
path the removed per-story test was purely confirmatory — the story's code is already
written and committed before it would run — and the review gate remains the single,
complete correctness check nothing bypasses). Principle III (Automated Evidence
Collection) is broadened accordingly: `--auto` no longer runs the client's `test_command`
at close. No principle is removed or redefined; the tooling-collected (never
agent-narrated) evidence intent is preserved. Principle IV is untouched — the terminal
gate reuses the soft gate's result via an ephemeral gate-run cache stored inside the git
directory, so `specops preflight` stays byte-for-byte read-only on the committed repo.
Templates updated in the same change set: `src/specops/templates/directives/implement.md`
(Ledger Loop wording). No other Principle IV directive or scaffold asset changes.

Previous entry (1.9.3 → 1.10.0):
Rationale (1.10.0, 2026-07-31): MINOR amendment landed during /speckit-implement of
specs/022-lifecycle-recording-coverage (Lifecycle Recording Coverage). Feature 022
gives every Spec Kit lifecycle command a defined SpecOps story, and one existing
Principle IV directive — **Ledger & Phase Wiring** — is broadened (no principle
removed or redefined): directive coverage extends beyond the phase-bearing stages
to the auxiliary and optional lifecycle commands. Converge's task-list append now
enters the ledger through a deterministic CLI seam (`specops status sync-tasks`,
additive), failing closed BEFORE mutation via `sync-tasks --check` (stop-and-ask,
never silent ledger divergence), with SC coverage tags imposed by the directive and
coverage reported — never gated — by `specops consistency` (record, do not
validate). Optional-step run/skip decisions (clarify, checklist, analyze, and the
workflow's converge gate) are recorded in BOTH entry modes: run decisions via new
after_clarify/after_checklist/after_analyze hooks, skips derived at the next seam
with the additive `record-step --if-absent`, and pre-ledger decisions buffered in
the feature-scoped pending-steps file drained at `status init-spec` (the ledger is
still created at the tasks stage — the buffer is transient bookkeeping, not ledger
state). `/speckit.taskstoissues` is verified read-only for ledger state (no hook,
no directive — contract by absence, pinned by a regression test). Recording is
mandatory; the step never is: no optional step is forced and a recorded skip never
blocks. Every new directive degrades to a no-op where SpecOps is not initialized.
MINOR bump: materially expanded guidance on a non-removed principle; the
additive/never-destructive intent is preserved; ledger schema stays v7 (no
migration) and all CLI/manifest changes are additive under the Feature 021 freeze.
Templates updated in the same change set: src/specops/templates/directives/
converge-pre.md (new), converge.md (new), clarify.md (new), checklist.md (new),
analyze.md (new), tasks.md (skip derivation), implement.md (analyze skip
derivation), and src/specops/templates/workflows/specops/workflow.yml (gate-adjacent
record steps, corrective-round converge gate, --if-needed contract comment).
Verified by the feature's own fixture tests, never against this repository (No
Self-Application).

Previous report (1.9.3):
Version change: 1.9.2 → 1.9.3
Rationale (1.9.3, 2026-07-28): PATCH amendment landed with Feature 021 (Contract Freeze
for 1.0), the final feature of the 1.0 Readiness cycle. Principle VI (Exit Codes as
Gates) previously named only exit `0` (success) and `1` (blocking failure); the delivered
CLI has emitted a third code — `2` for an infrastructure / data / usage error (e.g. a
corrupt ledger, `LedgerParseError`) — since Feature 006/007. The freeze locks the
three-value exit contract (`0`/`1`/`2`) with a contract test, so Principle VI is amended
to document exit `2` and keep the governing principle aligned with the frozen contract.
PATCH bump: this documents already-shipped behavior (a clarification); no principle is
added, removed, or redefined, and Principle VI's intent — exit codes as composable gates —
is unchanged. No template or Principle IV directive changes. Verified by the feature's own
contract tests, never against this repository (No Self-Application).

Previous report (1.9.2):
Version change: 1.9.1 → 1.9.2
Rationale (1.9.2, 2026-07-28): PATCH amendment landed with Feature 020 (GitPython
Removal), part of the 1.0 Readiness cycle. GitPython (in maintenance mode) is replaced
by direct `git` plumbing invocations behind the owned `gitops` seam, removing three
runtime dependencies (gitpython, gitdb, smmap). The Technical Constraints dependency
list drops GitPython accordingly; git access still happens (evidence collection, diffs,
ancestry), now via the `git` executable already required today rather than an importable
library. PATCH bump: the dependency-list enumeration is updated and the rule itself
("new runtime dependencies require justification") is unchanged — this is a removal, not
an addition; no principle is removed, redefined, or added, and no delivered CLI behavior
changes (byte-identical, verified against the Feature 018 golden-capture harness). The
sole additive surface deltas are a `specops doctor` git-availability finding and a clean
`specops init` fail-closed diagnostic when git is absent. No template or Principle IV
directive changes. Verified by the feature's own tests, never against this repository
(No Self-Application).

Previous report (1.9.1):
Version change: 1.9.0 → 1.9.1
Rationale (1.9.1, 2026-07-25): PATCH amendment landed with the #24 fix PR (Wave 1
of the 1.0 Readiness cycle), not a feature — defect fixes are never roadmap features.
The CLI-compatibility gate's hand-rolled version parser truncated pre-release suffixes,
so `0.3.0rc1` wrongly satisfied a `>= 0.3.0` floor (PEP 440 says `0.3.0rc1 < 0.3.0`);
because the floor can come from the user's `specops.json` `min_cli_version`, the gate
could pass when it should block. The fix adopts `packaging` (`Version(a) >= Version(b)`),
so the Technical Constraints dependency list adds `packaging` with its justification.
PATCH bump: the dependency-list enumeration is updated and the rule itself ("new runtime
dependencies require justification") is unchanged; no principle is removed, redefined, or
added, and the delivered gate behavior is corrected, not reshaped. `packaging` is pure
Python with zero transitive deps and ships type stubs (no mypy override needed). No
template changes: this touches no Principle IV directive or scaffold asset. The corrected
gate is covered by the fix's own tests, never run against this repository (No Self-Application).

Previous report (1.9.0):
Version change: 1.8.1 → 1.9.0
Rationale (1.9.0, 2026-07-24): Amended during /speckit-implement of
specs/013-lightweight-workflow-lane (Lightweight Workflow Lane). Feature 013 adds a
proportional lightweight lane for small reversible changes, delivered as a second
SpecOps-owned Spec Kit workflow (`specops-lite`, installed additively alongside `specops`)
plus a NEW Principle IV injected directive — **Lightweight Lane Recognition** — that makes
the agent recognize a small/reversible change and PROPOSE the lane (a human-confirmed
gate, never auto-classifying), then drive the `specops lane *` CLI so the human never
conducts SpecOps (FR-022/FR-023). Principle IV's directive list gains this one bullet; no
principle is removed or redefined. The lane keeps its own dedicated `lane.yaml` record
(its own schema, never `status.yaml`); the safety core is hybrid — four diff-detectable
categories (migration/secret/dependency/destructive) plus two always-on human attestations
(root-cause, public-contract, which are not generically diff-detectable); closure runs the
deterministic gate-profile suite and records structured evidence; promotion synthesizes a
full ledger at PLAN with zero commit loss. MINOR bump: a new directive added under an
existing principle; the additive/never-destructive intent is preserved. Templates updated in
the same change set: src/specops/templates/directives/lite.md (new directive),
src/specops/templates/workflows/specops-lite/workflow.yml (new workflow), and
src/specops/templates/lane.yaml (lane-record scaffold). The delivered CLI (`specops lane
start|status|check|attest|close|promote`) and the additive second-workflow install are
covered by the feature's own tests, never run against this repository (No Self-Application).

Previous report (1.8.1):
Version change: 1.8.0 → 1.8.1
Rationale (1.8.1, 2026-07-24): Amended during /speckit-implement of
specs/017-gate-rename-vocabulary (Gate Rename & Vocabulary Pass). The deterministic
gate command is renamed `specops review → specops preflight` so the primitive is
named for what it is — a mechanical pre-flight gate, not a code review — preventing
miscomposed workflows that invoke "review" believing the review happens there and
omit the actual review step (the Feature 016 gap). "review" is now reserved for the
REVIEW phase, the `/specops-review` directive, and the review-cycle verdict
(`APPROVED`/`REJECTED`). `specops review` is retained as a behavior-identical
DEPRECATED ALIAS emitting one stderr notice, removed no earlier than the next MINOR.
PATCH bump: naming/wording only — no principle removed, redefined, or added; gate
behavior is byte-for-byte unchanged. Living body references updated to `preflight`;
prior Sync Impact entries retain the historical name (frozen amendment log).
Templates updated in the same change set: src/specops/templates/review.md (gate
invocation) and src/specops/templates/workflows/specops/workflow.yml (`review-soft` +
`terminal-gate` steps) — the semantic `command: specops.review` step is deliberately
untouched. The deprecated alias is covered by the feature's own tests, never run
against this repository (No Self-Application).

Previous report (1.8.0):
Version change: 1.7.0 → 1.8.0
Rationale (1.8.0, 2026-07-23): Amended during /speckit-implement of
specs/012-gate-profiles-evidence (Gate Profiles and Structured Evidence). Feature
012 replaces the single global lint/test commands with an ordered, context-aware
gate-profile suite executed inside `specops review` (reconcile → [suite] →
working-tree → drift), and the flat `<CLASS>:<summary>` evidence string with
versioned, id-addressable structured evidence records (Ledger v5→v6). Two existing
Principle III/IV directives are broadened (no principle removed or redefined):
Automated Evidence Collection now also records a structured evidence record (a
cache-key-derived id + producer/command/exit-code/timestamp/commit-range/paths/
summary/optional-local-digest) alongside the retained `<CLASS>:<summary>` string;
Token-Optimized Review now runs the selected gate-profile suite (in place of the
fixed lint/test gates), each gate carrying an outcome-taxonomy disposition
(required|optional|skipped|cached|failed|unavailable) and — in `--json` — its
disposition, reason, covered inputs, and supporting evidence id, with the read-only
`specops gate list/validate/report` inspection surface. `specops review` stays
byte-for-byte read-only. MINOR bump: additive guidance on non-removed principles;
the additive/never-destructive intent is preserved. Templates updated in the same
change set: src/specops/templates/directives/implement.md (structured evidence on
complete-task / finding fix), src/specops/templates/review.md (profile suite +
verdict provenance). The delivered CLI (`gate list/validate/report`, `review`
profile suite + `--sarif`) and the Ledger v5→v6 evidence migration are covered by
the feature's own tests, never run against this repository (No Self-Application).

Previous report (1.7.0):
Version change: 1.6.0 → 1.7.0
Rationale (1.7.0, 2026-07-23): Amended during /speckit-implement of
specs/011-structured-corrective-handoff (Structured Corrective Handoff). Feature
011 promotes review findings and correction authorization from free-form
`revisions/revision-X.md` prose to first-class, versioned ledger state (Ledger
v4→v5): structured findings with stable `R<round>-F<NN>` ids, blocking/advisory
severity, per-finding expected evidence + closure criteria, and an
`OPEN→FIXED→VERIFIED` lifecycle, plus a feature-global blocking-approval invariant
(approval is impossible while any blocking finding is unverified). Two existing
Principle IV directives are broadened (no principle removed or redefined):
Token-Optimized Review now authors structured findings via `specops handoff
finding add`, verifies/closes them (`handoff finding verify`/`handoff close`), and
`revisions/revision-X.md` becomes a rendered projection (`handoff render`) in the
compatible `[File]:[Line] - [action]` format; Ledger & Phase Wiring notes that a
corrective round marks a finding `FIXED` via `specops handoff finding fix`. The
delivered CLI (`handoff finding add/fix/verify`, `authorize`, `close`, `validate`,
`report`, `import`, `render`) and the Ledger v4→v5 migration are covered by the
feature's own tests, never run against this repository (No Self-Application). MINOR
bump: additive guidance on non-removed principles; the additive/never-destructive
intent is preserved. Templates updated in the same change set:
src/specops/templates/review.md (structured findings + verify/close/render),
src/specops/templates/directives/implement.md (mark a resolved finding FIXED). The
generic plan/spec/tasks templates under .specify/templates/ remain compatible and
need no change.

Previous report (1.6.0):
Version change: 1.5.0 → 1.6.0
Rationale (1.6.0, 2026-07-21): Amended during /speckit-implement of
specs/010-end-to-end-traceability (End-to-End Traceability). Feature 010 makes
review block **unexplained** effective-diff drift and lets implementation
acknowledge genuine discoveries, both governed by the Principle IV injected
directives. Two existing directives are broadened (no principle removed or
redefined): Token-Optimized Review now also runs a deterministic `drift` gate
inside `specops review` (the review agent rejects when any effective-diff path is
neither planned nor `discovered-and-acknowledged`; SpecOps/Speckit-managed
artifacts under `specs/**`, `.specify/**`, `specops.json` are excluded as
methodology state); Stop-and-Ask / Ledger & Phase Wiring now notes that a genuine
discovered path is cleared once with `specops trace acknowledge <path> --task …
--reason …`. Map-*digest* drift stays a non-blocking warning (010 enforces *path*
drift only). The delivered CLI (`trace classify`/`validate`/`report`/`acknowledge`)
and the Ledger v3→v4 acknowledgement migration are covered by the feature's own
tests, never run against this repository (No Self-Application). MINOR bump:
additive guidance on non-removed principles; the additive/never-destructive intent
is preserved. Templates updated in the same change set:
src/specops/templates/directives/implement.md (discovered-path acknowledgement),
src/specops/templates/review.md (drift gate in the deterministic gates). The
generic plan/spec/tasks templates under .specify/templates/ remain compatible and
need no change.

Previous report (1.5.0):
Version change: 1.4.0 → 1.5.0
Rationale (1.5.0, 2026-07-21): Amended during /speckit-implement of
specs/009-context-aware-planning (Context-Aware Planning and Impact). Feature 009
consumes the Feature 008 context map inside the planning, implementation, and
review phases, which are governed by the Principle IV injected directives. Two
existing directives are broadened (no principle removed or redefined): Empirical
Verification now also has agents declare the contexts the work touches and
validate the declared topology with `specops context plan-check` (resolving and
displaying the minimal phase read set); Ledger & Phase Wiring now also snapshots
context provenance (resolved context ids + map digest, or an explicit
`{map: none}`/`{map: invalid}` marker) into task/review ledger records, scopes
review by `specops context impact`, and surfaces a non-blocking map-digest drift
warning. The delivered CLI (`context plan-check`/`impact`/`stale`) and the Ledger
v2→v3 provenance migration are covered by the feature's own tests, never run
against this repository (No Self-Application). MINOR bump: materially expanded
guidance added to a non-removed principle; the additive/never-destructive intent
is preserved. Templates updated in the same change set:
src/specops/templates/directives/plan.md (context declaration + plan-check),
implement.md (automatic provenance note), src/specops/templates/review.md
(impact-scoped review + drift warning). The generic plan/spec/tasks templates
under .specify/templates/ remain compatible and need no change.

Previous report (1.4.0):
Version change: 1.3.0 → 1.4.0
Rationale (1.4.0, 2026-07-19): Amended during /speckit-specify → plan of
specs/005-native-speckit-extension (Native Spec Kit Extension). Feature 005
introduces Spec Kit's native extension mechanism (a SpecOps-owned
.specify/extensions.yml hook manifest + native command registration) as the
PRIMARY integration path, delivering the Principle IV directives with zero
modification of integration-owned files. Principle I's "Integration happens
exclusively by detection and injection … through marker-delimited blocks"
sentence and Principle IV's opening/closing sentences are broadened to name the
native mechanism as primary and marker-delimited injection as the retained
legacy path. Directive CONTENT is unchanged — only the delivery vehicle — so
the injected templates under src/specops/templates/directives/ need no content
change (delivery-mechanism only). The five Principle IV directive bullets are
untouched. Also normalized the review-command spelling to /specops-review (the
integration-separator form). MINOR bump: no principle removed or redefined; the
additive/never-destructive intent is strengthened, and materially expanded
guidance was added to a non-removed principle. Templates requiring updates:
none (plan/spec/tasks templates are generic and remain compatible; directive
content unchanged).

Previous report (1.3.0):
Version change: 1.2.1 → 1.3.0
Rationale (1.3.0, 2026-07-06): Development practice reversal decided by the
maintainer after the 004-review-gates-cli implementation had to remove
self-applied artifacts (commit ca2244b): SpecOps is NO LONGER self-applied
(dogfooded) inside this repository while the tool is being defined. The
Development Workflow & Quality Gates section is rewritten — no specops.json,
ledger, injected directives, or installed review command in this repo;
development state is tracked by plain Speckit artifacts, and specops gate
behavior is validated exclusively through the automated test-suite fixtures.
The plan/review gates no longer require running `specops consistency` /
`specops reconcile` against this repository. Product principles I–VI are
untouched (the injected directives remain product assets for client repos).
MINOR bump per this file's own policy: no principle removed or redefined;
materially rewritten guidance in a non-principle section. Templates updated:
.specify/templates/tasks-template.md (task gate note no longer mentions
ledger-recorded evidence).

Previous report (1.2.1):
Version change: 1.2.0 → 1.2.1
Rationale (1.2.1, 2026-07-05): Factual correction — the PyPI distribution name
`specops-cli` was already taken by an unrelated project, so the package is
published as `speckit-specops` (the `specops` command and `specops` import
package are unchanged). Updated the two package-name references. PATCH bump:
wording/fact only, no principle change. Templates: none.

Version change: 1.1.3 → 1.2.0
Rationale (1.2.0, 2026-07-05): Principle IV expanded with a new directive
category — **Ledger & Phase Wiring**. SpecOps now injects directives into every
phase-bearing Speckit stage (specify, plan, tasks, implement), not only plan and
implement, so the execution ledger is created and the phase state machine is
advanced through the SpecOps CLI at each stage seam (closing the gaps where the
human had to run `status init-spec` and `transition-phase` manually). The review
cycle is opened at implement completion so `/specops-review` has an open cycle to
record into. Injected directives degrade to no-ops where SpecOps is not
initialized. MINOR bump: new directive added under an existing principle; no
principle removed or redefined. Templates requiring updates (delivered by
feature 003-stage-directive-wiring): src/specops/templates/directives/specify.md
(new), tasks.md (new), plan.md (SC-tag rule → pointer), implement.md (phase
transitions added).

Version change: 1.1.2 → 1.1.3
Rationale (1.1.3, 2026-07-05): Commit granularity clarified: the preferred
unit is the user story, not the task. Principle III updated to reflect that
`complete-task --auto` is used for the final task of a user story after a
single US-level commit; intermediate tasks within a user story are closed with
`--evidence` (no commit required). Ledger invariant L1 relaxed: evidence is
required for DONE tasks; non-empty commits[] is no longer required (commits
are validated only when present). PATCH bump: clarification of existing intent.
Templates requiring updates: implement.md directive (updated).

Version change: 1.1.1 → 1.1.2
Rationale (1.1.2, 2026-07-05): Task transition line generalized from the
legacy `task-XX` scheme to Speckit's own task identifiers
(`<task-id> done (<commit-sha7>), starting <next-task-id>`), resolving the
CHK012 conflict found by the pre-plan checklist. PATCH bump: clarification.

Rationale (1.1.1, 2026-07-05): Provenance rewording — reference scripts and
methodology are now vendored locally under .specs/reference/; all mentions
of the originating external project were removed (the projects are distinct
and must have no link). PATCH bump: wording only.

Rationale (1.1.0, 2026-07-05): Amended during /speckit-specify of
specs/001-specops-cli. (a) English established as the canonical language for
all product artifacts; Portuguese strings translated — `(criar)`/`(alterar)`
→ `(create)`/`(modify)`, task transition line now ends with
`starting task-(XX+1)`. (b) Principle I expanded: `specops init` runs after
Speckit's own init, may offer to initialize Git when absent, installs the
`/specops.review` agent command (renamed from `/speckit.review`), and adjusts
Speckit's existing agent prompts via marker-delimited directive blocks —
additive marked injection is permitted; destructive replacement remains
forbidden. MINOR bump: materially expanded guidance, no principle removed.
Templates: no template changes required by this amendment.

Previous report (1.0.0):
Version change: 1.0.0 (initial draft) → 1.0.0 (re-ratified same day)
Rationale: The initial draft framed the principles as generic agent conduct
rules. It was superseded on the same day, before any dependent artifact
(plan, spec, tasks) consumed it, to center the constitution on the product
identity: SpecOps is a complement installed ON TOP of GitHub Speckit that
brings Speckit the advantages defined in .specs/objective.md. Because no
downstream artifact ever referenced the draft, the version is re-issued as
1.0.0 instead of bumping to 2.0.0.

Modified principles (draft → final):
  - I. Repo-as-State → I. Speckit Extension, Never Replacement (new anchor)
  - II. Atomic, Evidence-Backed Task Completion → III. Automated Evidence
    Collection (product capability framing; dev-side testing discipline
    moved to Development Workflow & Quality Gates)
  - III. Operational Silence, IV. Empirical Verification, V. Stop-and-Ask
    Gates, VI. Token-Optimized Review → merged into IV. Surgical Agent
    Behavior via Injected Prompts (they are advantages SpecOps injects into
    the client's Speckit, not standalone repo rules)
  - VII. Domain Agnosticism → V. Domain Agnosticism
  - (new) VI. Exit Codes as Gates — promoted from Technical Constraints
Added sections: none beyond the above
Removed sections: none

Templates requiring updates:
  - ✅ .specify/templates/tasks-template.md — principle reference updated
    (was "Principle II", now points to Development Workflow & Quality Gates)
  - ✅ .specify/templates/plan-template.md — Constitution Check gate is
    generic; compatible as-is
  - ✅ .specify/templates/spec-template.md — no change needed
  - ✅ .specify/templates/checklist-template.md — no change needed

Follow-up TODOs: none.
-->

# SpecOps Constitution

SpecOps (`speckit-specops`) is a complement installed on top of GitHub Speckit.
Its sole mission is to bring to any Speckit repository the advantages of the
agent-guided atomic development methodology defined in `.specs/objective.md`:
Repo-as-State, physical status control, atomic commits with evidence,
operational silence, and token-optimized review. Every principle below
exists to protect that mission.

## Core Principles

### I. Speckit Extension, Never Replacement (NON-NEGOTIABLE)

Every SpecOps capability MUST be delivered as an additive layer over the
Speckit lifecycle (specify → plan → tasks → implement → review). SpecOps
MUST NOT fork, replace, or destructively modify Speckit's files, commands,
or workflow. Integration happens exclusively by detection and registration
through Spec Kit's own extension surfaces — never by forking or destructively
editing Speckit's files. In a single run, SpecOps: runs after Speckit's own
initialization, validates that a Git repository exists (offering to initialize
one when absent), detects the client's Speckit folder, generates
`specops.json`, and registers the `speckit.specops.review` command, its lifecycle
directives, and the `status.yaml` ledger scaffold. The primary delivery path
is a Spec Kit **extension package**, installed and managed through Spec Kit's
own `specify extension` and `specify workflow` commands. SpecOps acts inside
Spec Kit's commands: its lifecycle hooks make the agent follow the SpecOps rules
of each stage, and the user MUST NOT have to call anything extra. The review is
the only command meant for people. SpecOps MUST NOT
write Spec Kit's extension or workflow registries directly — except for
`specops extension migrate` removing entries that SpecOps itself wrote before the
package existed — manages itself only what Spec Kit does not provide, and
modifies no integration-owned file.
`specops init` and `specops extension install` perform the same installation and
MUST leave the environment fully prepared in a single run. SpecOps MUST NOT
inject directive blocks into Speckit's prompts. Blocks left by earlier versions
keep working until the project migrates; SpecOps only recognizes and removes
them, never touching content outside the markers. A feature that requires the
client to abandon or patch Speckit itself — beyond SpecOps-owned registration
surfaces — is out of scope by definition.

**Rationale**: the product's entire value proposition is extending Speckit;
anything that competes with it destroys that proposition.

### II. Physical State Ledger (Repo-as-State)

SpecOps MUST control the physical state of execution inside the repository
through the structured ledger `status.yaml`, manipulated exclusively by CLI
commands (`specops status init-spec | start-task | complete-task |
transition-phase`) — never by hand-editing and never held in agent memory or
chat context. Every **work** commit hash registered in the ledger — task
commits and the feature baseline — MUST exist in the Git tree of the active
branch; `specops reconcile` verifies this and MUST block execution (exit code 1)
on any divergence. A single narrow, documented exception (Feature 025): a review
round's `reviewed_range` endpoints are historical review HEADs that an ordinary
rebase or squash can orphan, so — like the `(human)` sentinel — they are
deliberately NOT verified by `reconcile`, which therefore never blocks on a benign
history rewrite. Since Feature 027 the review **coverage guard** is narrower than
`reconcile` here: it credits a round only with what it can still verify, so an
unresolvable endpoint contributes no coverage and approval fails closed naming the
product paths left unaccounted for. Crediting a range nothing can verify was a
silent coverage claim, which is precisely what this ledger exists to prevent. The
narrowing is bounded by construction — a rewrite orphans a chain *suffix*, so scope
derivation always falls back to a full re-anchor, and the guard raises before the
ledger write so the round is still open: recovery is one `specops handoff
record-scope` on that round, consuming no review round. A rewrite costs a re-scope,
never a re-review.

**Rationale**: agents hallucinate state; a Git-verifiable ledger is what
makes progress auditable and recovery deterministic — the core advantage
SpecOps adds to Speckit's file-based artifacts.

### III. Automated Evidence Collection

Closing a task MUST NOT depend on agent narration. `specops status
complete-task --auto` MUST orchestrate the collection of technical evidence
mechanically: harvest commit hashes and the `CODE_DIFF` via Git and record the
evidence string in `status.yaml` in the `<CLASS>:<summary>` format. Since
Feature 024, `--auto` runs **no** test at close — test verification lives entirely
at the review gate (`specops preflight`), the single complete correctness check;
closing a user story records only mechanical diff/commit provenance. Since Feature 012
(Ledger v6) SpecOps ALSO records a **structured evidence record** alongside that
string — a cache-key-derived id plus producer, command, exit code, timezone-aware
timestamp, commit range, affected paths, summary, and an optional local-artifact
digest — so evidence is machine-checkable and id-addressable; the legacy string is
retained for compatibility. Evidence is machine-collected at close time so that
review can consume it without re-deriving context. The preferred commit granularity is one commit per user
story (not per task); intermediate tasks within a user story are closed with
`--evidence` (without a commit), and the user story's final task is closed
with `--auto` after a single user-story-level commit.

**Rationale**: evidence gathered by tooling is trustworthy and cheap;
evidence claimed by an agent is neither.

### IV. Surgical Agent Behavior via Injected Prompts

The behavioral advantages SpecOps brings to Speckit MUST be imposed on
agents through the commands and lifecycle directives SpecOps registers via
Spec Kit's native extension mechanism, starting with `speckit.specops.review`, not
left to convention. The directives are delivered as files, one per lifecycle hook,
sourced from the SpecOps templates. Every hook is mandatory and names one internal
command, which points the agent to the file of that hook; no directive may depend on
a hook's prompt text to reach the agent. The directives are:

- **Operational Silence (§6)**: during `/speckit.implement`, agents act 100%
  silently in chat; on task transition they print exclusively
  `<task-id> done (<commit-sha7>), starting <next-task-id>` (Speckit task
  identifiers, e.g., `T001 done (a1b2c3d), starting T002`) and continue.
- **Empirical Verification (§17.4)**: agents MUST NOT declare paths or code
  conventions in `plan.md` from memory; declared paths carry action suffixes
  (`(create)`, `(modify)`, etc.) and are validated against the worktree by
  `specops consistency`, which also checks that every success criterion of
  the spec is covered by at least one task. When a context map is present,
  agents also declare the contexts the work touches (`**SpecOps-Contexts**: …`)
  and validate the declared topology with `specops context plan-check` (a
  supported no-op when no map exists); the minimal phase-specific read set is
  resolved and displayed rather than read wholesale.
- **Token-Optimized Review (§18)**: the review agent loads the Spec's
  required Skills from the client's skills directory, runs `specops
  reconcile` and aborts immediately on failure, rejects changes outside
  `plan.md` via `git status --porcelain` without reading any code, and emits
  non-conformities as **structured findings** in the ledger via `specops handoff
  finding add` (Feature 011) — each carrying a stable `R<round>-F<NN>` id,
  `blocking`/`advisory` severity, the rule, the `file[:line]` location, a concise
  action, and per-finding expected evidence + closure criteria; `revisions/
  revision-X.md` is then a **rendered projection** of that authoritative state
  (`specops handoff render`), in the compatible `[File]:[Line] - [action]` format,
  never hand-authored. The review agent verifies a corrected finding with `specops
  handoff finding verify` and closes the round with `specops handoff close`;
  approval (`status transition-phase DONE`) is impossible while any **blocking**
  finding is unverified. `specops preflight` also runs a deterministic **drift gate**
  (Feature 010): it rejects when any effective-diff path is `unexplained` — neither
  declared in `plan.md` nor recorded via `specops trace acknowledge` — while
  planned and `discovered-and-acknowledged` paths pass, and SpecOps/Speckit-managed
  artifacts (`specs/**`, `.specify/**`, `specops.json`, and the agent command files
  SpecOps installs) are excluded as
  methodology state. Map-*digest* drift remains a non-blocking warning. Since
  Feature 012 the mechanical verification step of `specops preflight` runs the selected
  **gate-profile suite** (`.specify/specops/gate-profiles.yaml`, or the synthesized
  default `lint`/`test` profile) in place of the fixed lint/test gates — each gate
  carrying an outcome-taxonomy disposition (`required`|`optional`|`skipped`|`cached`|
  `failed`|`unavailable`) and, in `--json`, its disposition, reason, covered inputs,
  and supporting evidence id; a required failure/unavailability blocks, an optional
  one does not. `specops preflight` stays byte-for-byte read-only; the read-only
  `specops gate list`/`validate`/`report` surfaces inspect the profiles, selection,
  and evidence. Since Feature 025 the review agent also records each round's
  git-derived **reviewed scope** (`specops handoff record-scope` — an *anchor* round
  covers `baseline..HEAD`, a *corrective* round `prev_to..HEAD` plus open findings'
  files), and approval (`status transition-phase DONE`) fails closed unless the union
  of recorded scopes covers `baseline..HEAD`. Since Feature 027 the corrective
  narrowing is the round's stated **priority, not a boundary**: `record-scope` also
  emits the full `baseline..HEAD` product set with the remainder marked **not yet
  re-verified this round**, so a defect an earlier round missed cannot be hidden from
  later rounds by the tool. Declining to read part of that remainder for
  context-budget reasons is the reviewer's decision **to record**, never the tool's
  to make silently. The approval test is also stated **per path**: it fails closed
  while any product path changed since the baseline has never been reached by a
  recorded round, and names them. That test is additive to the chain checks above,
  which still catch what a set difference cannot — a path reached by an earlier round
  and re-touched after the last one. The coverage guard **records and checks
  scope only — it never judges a finding's merit** (record, do not validate). A
  configurable `review_round_cap` (default 10) bounds the loop: exceeding it is a
  Stop-and-Ask halt recorded as a `review_halt` marker, never a fabricated verdict.
  Since Feature 028 the review directive is rendered **per installed integration**:
  where the integration has a native code reviewer the agent can invoke itself against
  the round's range (a built-in map — today Claude Code's `/code-review` via the Skill
  tool — overridable per integration in `specops.json` → `native_review`), invoking it
  is **mandatory** and its confirmed findings become structured findings. It
  complements the agent's own pass and never replaces it. A delegated subagent must
  have the invocation mechanism; a native review that did not run is recorded as an
  advisory `native-review-not-run` finding, never a silent fallback. SpecOps does not
  verify that the native reviewer ran (record, do not validate).
- **Stop-and-Ask Gates (§8.2)**: agents halt and ask the human on persisted
  schema changes (migrations), secrets, public contract breaks, technical
  ambiguities, or when the review round cap is reached (Feature 025 — the loop
  hands control back to a human rather than cycling unbounded).
- **Lightweight Lane Recognition (Feature 013)**: at the lifecycle entry the agent
  assesses whether a request is a small, reversible change and, if so, **proposes** the
  lightweight lane (`specops-lite`) through a human-confirmed gate — never auto-classifying
  or auto-entering. On confirmation the agent drives the deterministic `specops lane`
  lifecycle (`start` → work-as-commits → `check`/`attest` → `close`, or lossless `promote`
  at PLAN when risk/scope grows) so the human never conducts the `specops` CLI and meets
  only native gates (eligibility, the two attestations, halt/promote). The lane keeps a
  dedicated `lane.yaml` record (never `status.yaml`); its non-pierceable core is the four
  diff-detectable safety categories plus the two always-on attestations (root-cause,
  public-contract). The directive degrades to a no-op where SpecOps is not initialized.
- **Ledger & Phase Wiring**: during a corrective round the implement agent marks a
  resolved finding `FIXED` with `specops handoff finding fix <id> --task … --commit
  … (--evidence … | --auto)` (Feature 011), linking the correction to its task,
  commit(s), and evidence before review re-verifies it. SpecOps delivers directives
  for every phase-bearing
  Speckit stage (specify, plan, tasks, implement) — not only plan and implement —
  so the execution ledger is created and the phase state machine
  (SPECIFY → PLAN → TASKS → IMPLEMENT → REVIEW → DONE) is advanced exclusively
  through the SpecOps CLI (`status init-spec`, `status transition-phase`) at each
  stage seam, never left to the human to trigger manually. The ledger is created
  at the tasks stage (after `tasks.md` exists), and the review cycle is opened at
  implement completion so `speckit.specops.review` has an open cycle to record into.
  Since Feature 022 this wiring also covers the auxiliary and optional lifecycle
  commands: a converge run's task-list append enters the ledger through the
  deterministic `specops status sync-tasks` seam — failing closed **before**
  mutation via `sync-tasks --check` (stop-and-ask; an unrecorded task-list
  mutation is never silent) — with SC coverage tags imposed by the directive and
  coverage **reported, never gated**, by `specops consistency`; optional-step
  run/skip decisions (clarify, checklist, analyze, and the workflow's converge
  gate) are recorded in both entry modes via `status record-step` — run
  decisions by the after-command hooks, skips derived at the next seam with
  `--if-absent` (never overwriting an explicit choice), and pre-ledger decisions
  buffered in the feature-scoped pending-steps file that `init-spec` drains and
  deletes. Recording is mandatory; the step never is — no optional step is
  forced and a recorded skip never blocks. `/speckit.taskstoissues` is verified
  read-only with respect to ledger state and deliberately receives no directive.
  When a context map is present, closing a task or opening a review cycle also
  snapshots the resolved context ids and the context-map digest into the ledger
  record (or an explicit `{map: none}`/`{map: invalid}` marker), the review
  agent scopes its diff review by `specops context impact`, and a map-digest
  drift between planning and review is surfaced as a **non-blocking** warning.
  Where SpecOps is not initialized, the directives degrade to no-ops and the
  underlying Speckit prompt still works standalone, and the internal command says how
  to finish the setup.

Any change to these directives MUST be made in the SpecOps templates so all
client repositories receive it on the next `specops extension update`, or on
`specops extension migrate` for projects not yet on the extension package.

**Rationale**: templates are the delivery vehicle of the methodology; if a
directive lives only in documentation, Speckit users never receive it.

### V. Domain Agnosticism

The CLI MUST remain agnostic to specific technologies, frameworks, and
business rules (no coupling to .NET, CQRS, RLS, or any client linter). All
client-specific behavior enters exclusively through `specops.json`
(`test_command`, `lint_command`, `skills_dir`) at the client repository
root. A feature that cannot be expressed as generic logic plus client
configuration does not belong in SpecOps.

**Rationale**: SpecOps packages a methodology, not a stack; portability to
any Speckit repository is a core requirement.

### VI. Exit Codes as Gates

Every SpecOps validation command (`specops reconcile`, `specops
consistency`) MUST return exit code 0 on success, 1 on a blocking gate result
or review REJECTED, and 2 on an infrastructure / data / usage error (for
example a corrupt or unparseable ledger), with no interactive prompts, so that
any command can serve as a gate inside injected prompts, CI pipelines, and
agent workflows. This closed three-value set (`0`/`1`/`2`) is a frozen adopter
contract (Feature 021); no command emits a code outside it.

**Rationale**: the injected prompts (Principle IV) can only enforce behavior
if the underlying commands are mechanically composable. The `1` vs `2` split
lets a workflow distinguish a blocking gate outcome (drive the corrective loop)
from an execution/data error (fix the environment) even though both are non-zero.

## Technical Constraints

- **Packaging**: Python package published to PyPI as `speckit-specops`,
  installable via `pip` (including `pip install -e .` for development), exposing
  the `specops` entrypoint with functional `--help`.
- **Dependencies**: limited to Typer (CLI), PyYAML (ledger), and `packaging`
  (PEP 440 version comparison in the CLI-compatibility gate — pure Python, zero
  transitive deps, replaces a hand-rolled parser that mis-ordered pre-releases,
  #24). Git access (evidence collection, diffs, ancestry, status) uses the `git`
  executable directly behind the owned `gitops` seam — Feature 020 removed the
  GitPython dependency (with gitdb/smmap) because the library is in maintenance
  mode; `git` on PATH was already an implicit precondition (GitPython required
  it too). The extension lifecycle commands (`specops extension …`) also require the
  `specify` executable, at the declared minimum Spec Kit version, and so does
  `specops init`. They fail closed without it, before changing anything, and MUST name
  the requirement, how to meet it and, for a project not yet on the extension package,
  the last compatible SpecOps version to go back to. Ledger and gate commands never
  need it. `specify-cli` is a
  development-only dependency, used to validate shipped workflows with Spec Kit's real
  engine. New runtime dependencies require justification in the plan's Complexity
  Tracking section.
- **Structure**: modules live under `src/specops/` (`cli.py`, `status.py`,
  `reconcile.py`, `consistency.py`) with scaffold assets in
  `src/specops/templates/` (`review.md`, `status.yaml`).
- **Provenance**: `status.py`, `reconcile.py`, and `consistency.py` are
  ports of the local reference scripts in `.specs/reference/`
  (`manage-status.py`, `reconcile-status.py`, `scope-tasks-consistency.py`)
  with all domain coupling removed (Principle V). The methodology itself is
  documented locally in `.specs/reference/methodology.md`; SpecOps has no
  dependency on, or reference to, any external project.

## Development Workflow & Quality Gates

SpecOps is developed under the plain Speckit lifecycle. The tool MUST NOT be
self-applied inside this repository while it is being defined: no
`specops.json` at the repository root, no `status.yaml` ledger under
`specs/*`, no `specops init` against this repository's own Speckit assets,
and no installed SpecOps extension or review command. Development state is tracked by
Speckit artifacts (`tasks.md` checkboxes). The stage directives under
`src/specops/templates/directives/` are product assets for client
repositories and MUST NOT be executed against this repository.

1. **Plan gate**: plans are checked manually against Principle IV's
   Empirical Verification directive — declared paths verified against the
   worktree, and every spec success criterion coverable by the planned work.
2. **Task gate**: every task is closed only with passing automated tests —
   no strict TDD required, but no task is complete without tests.
3. **Review gate**: reviews run lint and the full test suite before any code
   is read, following the token-optimized order of Principle IV. SpecOps'
   own gate behavior (reconcile, consistency, review) is validated
   exclusively through the automated test-suite fixtures under `tests/`,
   never by running `specops` commands against this repository.
4. **Human gates**: Stop-and-Ask conditions interrupt any phase at any time.

Every `plan.md` MUST include a Constitution Check section evaluating the
work against these principles; violations MUST be either resolved or
explicitly justified in Complexity Tracking before implementation starts.

## Governance

This constitution supersedes all other practices in this repository. When
guidance conflicts, the constitution wins.

- **Amendments**: any change to this file MUST update the Sync Impact Report
  comment, bump the version, and propagate required changes to the templates
  under `.specify/templates/` — and, when a Principle IV directive changes,
  to the injected templates under `src/specops/templates/` — in the same
  change set.
- **Versioning**: semantic versioning — MAJOR for backward-incompatible
  removals or redefinitions of principles; MINOR for new principles or
  materially expanded guidance; PATCH for clarifications and wording.
- **Compliance review**: all reviews (human or agent) MUST verify compliance
  with the Core Principles; added complexity MUST be justified against a
  rejected simpler alternative.

**Version**: 1.17.0 | **Ratified**: 2026-07-05 | **Last Amended**: 2026-12-15
