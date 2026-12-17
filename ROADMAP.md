# SpecOps Evolution Roadmap

This roadmap defines the sequence of Spec Kit features that evolve SpecOps from
an additive workflow guard into a context-aware, auditable execution layer. It
is a planning index, not an execution ledger. The authoritative execution state
for an active feature remains that feature's `specs/NNN-*/status.yaml`.

## Design Philosophy — a paved road you can leave, on the record

SpecOps is neither a rigid gate that blocks nor a suggestion that can be ignored.
It presents a **correct path** and allows deviation from it **as long as the
deviation is recorded** — an acknowledged path (Feature 010), a dismissed finding
(Feature 011), a skipped gate recorded as a finding. What it blocks is *silent*
deviation, not deviation itself. This is what lets one mechanism serve both
less-experienced teams adopting SDD (the record forces reflection and teaches the
shape) and large organizations that must guarantee delivery (every deviation is
auditable).

Two boundaries make this coherent, and every feature MUST honor them:

- **Record, do not validate.** It is SpecOps's job to record the deviation and its
  reason deterministically; it is **not** SpecOps's job to judge whether the reason
  is good — that is the team's internal governance, not the tool's (Principle II
  records; Principle IV judges). A meaningless reason is a team problem, not a tool
  failure.
- **A minimal non-pierceable core.** A small, well-chosen set of safety-critical
  gates — persisted-schema changes, secrets, public-contract breaks, destructive or
  irreversible actions — is **not** furável: there SpecOps halts and asks a human
  (the constitution's Stop-and-Ask gates) rather than recording a bypass. Keeping
  this core *small* is a deliberate design responsibility; everything else is the
  paved road.

This philosophy is slated for formalization as a Core Principle in the constitution
by a future feature; it is stated here so the intervening features stay aligned.

## Roadmap Rules

1. Implement one numbered feature at a time, in the order defined below unless
   a dependency review explicitly changes the order.
2. Each feature gets its own branch, Spec Kit artifact directory, review cycle,
   pull request, and release note.
3. Do not place implementation paths in this roadmap. Paths must be discovered
   empirically during `/speckit.plan` and carry SpecOps action suffixes.
4. Keep the CLI deterministic. Agent orchestration belongs to Spec Kit workflow
   primitives; repository state, validation, evidence, and verdict transitions
   belong to SpecOps.
5. New behavior must degrade safely when an optional context map, workflow, or
   integration capability is absent.
6. Preserve offline operation after installation and avoid stack-specific
   behavior in the SpecOps core.
7. Update this roadmap only when a feature is merged, split, reordered, or
   removed. In-progress details belong to the feature artifacts.
8. SpecOps is a **complement** to Spec Kit, never a replacement, and never
   reimplements a capability Spec Kit already ships. Spec Kit already provides a
   resumable workflow engine with native step types (`command`, `shell`,
   `prompt`, `gate`, `if`, `switch`, `while`, `do-while`, `fan-out`, `fan-in`),
   the `specify workflow` lifecycle (`run`, `resume`, `status`, `add`, `remove`,
   `catalog`, `step`, …), `specify check`, and the extension/integration/preset
   systems. Any feature that needs orchestration, a human gate, a loop, resume,
   or a status/diagnostic surface MUST compose or extend those primitives and add
   only the deterministic ledger, validation, evidence, reconciliation, and
   verdict layer that Spec Kit lacks — plus workflow *definitions* and CLI
   outcome contracts that plug into the native engine.

## Tracking Model

Roadmap status uses four values:

- `PLANNED`: brief approved, feature artifacts not created.
- `ACTIVE`: feature directory and ledger created; consult its `status.yaml`.
- `MERGED`: reviewed, approved, and merged.
- `SUPERSEDED`: replaced by another numbered feature with an explicit reason.

| ID | Feature | Status | Depends on | Milestone |
|---|---|---|---|---|
| 005 | Native Spec Kit Extension | MERGED | — | Foundation |
| 006 | Ledger v2 Integrity | MERGED | 005 | Foundation |
| 007 | Native Workflow Orchestration | MERGED | 005, 006 | Foundation |
| 008 | Context Map Core | MERGED | 005, 006 | Context Intelligence |
| 009 | Context-Aware Planning and Impact | MERGED | 008 | Context Intelligence |
| 010 | End-to-End Traceability | MERGED | 006, 009 | Auditability |
| 011 | Structured Corrective Handoff | MERGED | 006, 010 | Auditability |
| 012 | Gate Profiles and Structured Evidence | MERGED | 006, 008, 010 | Auditability |
| 013 | Lightweight Workflow Lane | MERGED | 007, 011, 012 | Adoption |
| 014 | Diagnostics and Machine Reports | MERGED | 005–016 | Adoption |
| 015 | External Review Ingestion | MERGED | 011, 012 | Adoption |
| 016 | Review Composition in the Workflow | MERGED | 007, 011 | Adoption |
| 017 | Gate Rename & Vocabulary Pass | MERGED | — | Adoption |
| 018 | Internal Hardening | MERGED | — | 1.0 Readiness |
| 019 | Hardening II — API & State Robustness | MERGED | 018 | 1.0 Readiness |
| 020 | GitPython Removal | MERGED | 018 | 1.0 Readiness |
| 021 | Contract Freeze for 1.0 | MERGED | 018, 019, 020 | 1.0 Readiness |
| 022 | Lifecycle Recording Coverage | MERGED | 006, 007, 010, 021 | Lifecycle Coverage |
| 023 | Context Read-Set Consumption in IMPLEMENT | MERGED | 009 | Lifecycle Coverage |
| 024 | Test Execution Only at the Review Gate | MERGED | 012, 021 | Review Integrity |
| 025 | Review Round Integrity | MERGED | 004, 010, 011, 021 | Review Integrity |
| 026 | Supported Recovery Operations | MERGED | 006, 010, 021 | Field Hardening |
| 027 | Cross-Round Review Coverage | MERGED | 025, 026 | Field Hardening |
| 028 | Native Code Review in `/specops-review` | MERGED | 005, 011, 015 | Native Review |
| 029 | Spec Kit Extension Package | MERGED | 005, 007, 022, 028 | Spec Kit Alignment |

### Build sequence (dependency review — 2026-07-23)

The numeric ID is a stable identity assigned at creation; the **build order is not
strictly numeric**. Per Rule 1, this dependency review sets the sequence for the
remaining (PLANNED) features:

> **012 → 016 → 017 → 013 → 015 → 014**

- **012** stays first — buildable now (deps merged), completes the Auditability
  milestone, and unblocks 013 and 015.
- **016** next — buildable now and the highest-value remaining item: it closes the
  gap where a *workflow-driven* run passes the deterministic gates without actually
  performing or enforcing the semantic review.
- **017** next — buildable now and cheap; rename the gate while the surface is still
  small, so 013/015/014 compose against `preflight` from the start.
- **013**, then **015** — both blocked on 012; the proportional lightweight lane
  (adoption thesis) before the external-review ingestion (enterprise thesis).
- **014** last — a diagnostic surface must sit over the *final* system; it now
  depends on 005–016 and reflects the 017 rename.

The 016/017 micro-order is flexible (both are small, buildable now, and both touch
`workflow.yml`); 017-first minimizes churn, 016-first ships the correctness fix
sooner.

### Build sequence (dependency review — 2026-07-25)

The Adoption milestone is complete (005–017 MERGED). The 1.0 Readiness cycle,
seeded by the 2026-07-25 code/process review (bug-sized findings went to issues
#23–#28; process items to #29/#30 — never to this roadmap, per the Dependency and
Replanning Policy), builds strictly in order:

> **018 → 019 → 020 → 021**

- **018** first and already ACTIVE — the consolidation every later feature edits
  through; running anything in parallel with it guarantees same-file conflicts
  (`trace.py`, `handoff.py`, `cli.py`, `status.py`).
- **019** second — finishes the internal robustness work 018 deliberately excluded;
  several of its items get cheaper after 018 (e.g. the handoff loader's union
  return collapses naturally once result types are unified).
- **020** third — swapping the git layer is safest after the internal API is public
  and stable (018) and the state paths are hardened (019); it also requires a
  constitution amendment to the named dependency list.
- **021** last — freezing contracts only makes sense over the final internals and
  the final dependency set.

### Open-issue alignment (2026-07-25)

Per the Dependency and Replanning Policy, defect fixes are **never** roadmap
features — they land as dedicated fix PRs that close their issue (`Fixes #NN`).
This section only sequences them against the active cycle so fixes and Feature
018's rewrite of the same files do not collide. Feature 018's scope guard (task
T035) verifies none of these is silently absorbed.

| Issue | Files touched | Resolve | Why this timing |
|---|---|---|---|
| [#23](https://github.com/paulo2nd/specops/issues/23) config data loss | `config.py` | **Before 018 implementation** | Outside 018's blast radius; data-loss class, should not wait |
| [#24](https://github.com/paulo2nd/specops/issues/24) PEP 440 comparison | `compat.py` | **Before 018 implementation** | Outside 018's blast radius. Requires a constitution PATCH amendment: the Technical Constraints dependency list must add `packaging` with the fix's justification |
| [#28](https://github.com/paulo2nd/specops/issues/28) missing utf-8 | `config.py`, `speckit.py` | **Before 018 implementation** | Outside 018's blast radius; mechanical |
| [#27](https://github.com/paulo2nd/specops/issues/27) path-prefix check | `lane.py` | **After 018 merges** | One line, but inside a file US1/US2 rewrite — avoid rebase noise |
| [#26](https://github.com/paulo2nd/specops/issues/26) broad excepts | `cli.py`, `trace.py`, `lane.py`, `consistency.py` | **After 018 merges** | Same files US1/US2 restructure; the narrowed handlers should target the final shape |
| [#25](https://github.com/paulo2nd/specops/issues/25) atomic writes | `initializer.py`, `extension.py`, `ledger.py` (+ new `fsutil.py`) | **After 018 merges** | The shared helper should be built against 018's promoted public API |
| [#29](https://github.com/paulo2nd/specops/issues/29) CI/release hardening | `.github/` only | **Anytime** | No production code; independent of the cycle |
| [#30](https://github.com/paulo2nd/specops/issues/30) repo hygiene | docs/metadata only | **Anytime** | No production code; independent of the cycle |

When a fix PR closes one of these, no roadmap update is needed (issues are not
roadmap rows); this table is refreshed only if the sequencing itself changes.

### Execution plan — waves and release points (2026-07-25)

The agreed order of everything open (features and issues), grouped by what lands
together. GitHub milestones `0.5.1` and `0.6.0` mirror the release points.

| Wave | Work | Vehicle | Release point |
|---|---|---|---|
| 1 | #23 + #28 (config robustness + utf-8) | one fix PR off `main` | — |
| 1 | #24 (PEP 440 via `packaging`) + constitution PATCH amendment (dependency list) | own fix PR off `main` | **0.5.1** after both merge |
| 2 | Feature 018 (US1 → US2 → US3 → US4, one commit per story) | feature PR (branch `018-internal-hardening`) | — |
| 2∥ | #29 (CI/release) and #30 (hygiene) — no production code, zero conflict with 018 | one PR each, anytime during wave 2 | — |
| 3 | #26 + #27 (narrowed handlers + `is_relative_to` in the files 018 rewrote) | one fix PR after 018 merges | — |
| 3 | #25 (single `atomic_write` in a new `fsutil`, built on 018's public API) | own fix PR | **0.6.0** — all review issues closed |
| 4 | Feature 019 — Hardening II | feature PR | — |
| 5 | Feature 020 — GitPython Removal (+ constitution amendment) | feature PR | — |
| 6 | Feature 021 — Contract Freeze | feature PR | **1.0.0-rc**; `1.0.0` once the real-usage criterion is met |

Rationale for the intermediate releases: #23/#24 are user-facing defects in
0.5.0 (config loss, wrong version gate) — they warrant a patch release ahead of
the long cycle; 0.6.0 marks the point where the 2026-07-25 review is fully
discharged (Feature 018 + every issue closed).

### Build sequence (dependency review — 2026-07-30)

The 1.0 Readiness milestone is complete (018–021 MERGED). A 2026-07-30 review of
the directive contract (which phase uses which CLI capability) found lifecycle
coverage gaps. Per the Dependency and Replanning Policy, defect-sized findings
went to issues — #50 (workflow.yml records clarify/checklist decisions before
the ledger exists), #51 (implement directive's corrective round lacks a
findings-discovery step), #52 (commands.md review-summary drift) — never to this
roadmap. The two feature-sized gaps form the Lifecycle Coverage cycle:

> **023 → 022**

- **023** first — directive and documentation work over already-frozen surfaces
  (`context resolve --phase` has existed since Feature 009); zero contract risk,
  buildable immediately.
- **022** second — requires a ledger design decision (the pre-ledger recording
  seam and the converge append semantics) and builds on the #50 fix, which
  should land first as its own fix PR off `main`.

Issue timing: #50 before Feature 022's implementation (its fix defines the
recording seam 022 generalizes); #51 and #52 are directive/doc text fixes,
anytime, no conflict with either feature.

### Build sequence (adoption review — 2026-08-31)

The Review Integrity milestone is complete (024–025 MERGED). The first review
driven by **external adoption** rather than internal audit — an adopter running
`0.11.0` on a real multi-round feature — filed issues #69, #71–#77. Per the
Dependency and Replanning Policy, defect-sized findings stay as issues and never
enter this roadmap; only the capability gaps become features.

Triage, verified against `main` @ `bfaf85b`:

| Issue | Verdict | Vehicle |
|---|---|---|
| #69 template pins `schema_version: 4` | defect, reproduced | fix PR → `0.12.0` |
| #71 `(remove)` path checked against the index, not history | defect, reproduced | fix PR → `0.12.0` |
| #77 `/specops-review` directive skips `REVIEW` before `DONE` | defect, reproduced (directive, not CLI) | fix PR → `0.12.0` |
| #72 refusals exit 0 | **not reproducible** — every refusal raises through the single error boundary and exits 1 | closed; the missing invariant test ships in `0.12.0` |
| #73 `preflight` reports `PASS` from cache | defect, but of **labelling** — the cache key already carries `commit_range` and `worktree_digest`, so invalidation is correct | fix PR → `0.12.0` (behaviour-visible) |
| #74 no path to correct a DONE task | capability gap | **Feature 026** |
| #75 no CLI to repoint/rename the active feature | capability gap (the "echo the resolved feature" half is a defect → `0.12.0`) | **Feature 026** |
| #76 corrective rounds narrow coverage instead of accumulating it | capability gap in the 025 design | **Feature 027** |

> **026 → 027**

- **026** first — both halves are additive commands over frozen surfaces
  (`status`, the feature pointer); no change to the review loop, so it cannot
  conflict with 027.
- **027** second — it revises Feature 025's own coverage model, and its recovery
  story (an approval blocked by a never-read baseline file) reads better once
  026 has given the ledger a supported correction path.

Release point: **`0.12.0`** for all five reproduced defects plus the #72 invariant
test. A `0.11.1` patch was prepared for the first three (PR #79, on the `0.5.1`
precedent) but folded into `0.12.0` instead once #73/#75 proved same-day work —
it was never tagged, so no `v0.11.1` exists. The Field Hardening milestone closes
with 026 and 027 merged.

### Build sequence (Spec Kit alignment review — 2026-12-15)

A compatibility review against Spec Kit 1.5.1 found five defects and one design gap.
The Dependency and Replanning Policy would ship the defects as a separate patch, but
the release plan is a single release, and several fixes (the review command id
above all) change again with the extension package. So, as a deliberate exception,
the defects become Feature 029's first user story and everything ships as `0.15.0`;
no `0.14.2` is released.

> **029 (US1 compatibility fixes → US2+ extension package)**

- **US1 (P1)** first: it fixes defects present in any packaging and adds a test that
  runs Spec Kit's own `validate_workflow`, so it is independently testable and
  guards every later story.
- **US2+** second: the extension package, delegation to `specify extension` and the
  migration, built on top of the US1 test.

## Standard Spec Kit Execution Protocol

This protocol has **two distinct layers**; do not conflate them.

- **Development protocol (how the SpecOps team builds each feature)**: we build
  SpecOps using **plain Spec Kit artifacts only**. We do **not** run SpecOps
  against the SpecOps repository, do not create a SpecOps ledger or `status.yaml`
  here, and do not run `specops` gates on our own commits. Our dev loop is:
  `/speckit.specify → /speckit.clarify → /speckit.checklist → /speckit.plan →
  human approval → /speckit.tasks → /speckit.analyze → /speckit.implement`,
  followed by ordinary PR review and the repository quality gates
  (ruff, mypy, pytest). See the "No Self-Application" constraint.
- **Delivered capability (what each feature must give end users)**: the SpecOps
  command behavior described per feature (ledger creation, `specops consistency`,
  `specops reconcile`, `specops review`, the workflow definition, etc.) is what
  the feature ships to adopters. It is proven by that feature's own automated
  tests against fixtures and sample repositories — never by dogfooding on this
  repository.

Apply the steps below with that separation in mind: the `/speckit.*` steps are
our real dev process; every `specops *` behavior is a delivered capability we
build and test, not a gate we run on this repo.

### 1. Start

- Begin from an up-to-date default branch with a clean working tree.
- Create a branch using the repository's numbered feature convention.
- Change the roadmap row from `PLANNED` to `ACTIVE` only in the feature's first
  planning commit.
- Run `/speckit.specify` with the feature brief recorded below.

### 2. Requirements quality

- Run `/speckit.clarify`; no unresolved high-impact ambiguity may reach planning.
- Run `/speckit.checklist` for requirements completeness, testability, failure
  semantics, upgrade behavior, and backward compatibility.
- Keep success criteria observable and independent of implementation choices.

### 3. Planning readiness gate

- Run `/speckit.plan` and verify every path and convention against the current
  repository before declaring it.
- Record migration, compatibility, security, and rollback decisions explicitly.
- Ensure the feature *delivers* a working `specops consistency` for end users,
  covered by the feature's tests — do not run it against this repository.
- Obtain explicit human approval of `spec.md` and `plan.md` before generating
  tasks or implementing code.

### 4. Tasks and analysis

- Run `/speckit.tasks`; every task must carry one or more `[SC-xxx]` tags.
- Run `/speckit.analyze` and resolve all critical cross-artifact findings.
- Track our own development state with plain Spec Kit artifacts (`spec.md`,
  `plan.md`, `tasks.md`). The SpecOps ledger and `status.yaml` are a **delivered
  capability** exercised in the feature's tests, not created for this repository.

### 5. Implementation and review

- Run `/speckit.implement` to build the feature, using the configured commit
  granularity.
- Run all feature-specific tests plus the repository quality gates.
- The deterministic SpecOps review gates, ledger review cycles, and versioned
  corrective handoffs are **delivered capabilities** the feature must implement
  and cover with tests; our own change is reviewed through ordinary PR review,
  not by running `specops review` on this repository.

### 6. Completion

- Merge only after `APPROVED` and after documentation, changelog, migrations,
  and compatibility notes are complete.
- Change the roadmap row from `ACTIVE` to `MERGED` in the completion change.
- Record any newly discovered follow-up as a new numbered feature or as an
  explicit amendment to a future feature; do not silently expand scope.

## Global Definition of Done

Every feature must satisfy all applicable items:

- All success criteria have task coverage and objective evidence.
- The delivered SpecOps commands (`specops consistency`, `specops reconcile`,
  `specops review`, and any new surfaces) pass in the feature's own tests against
  fixtures/sample repositories — not by running them against this repository.
- No capability reimplements something Spec Kit already provides (Rule 8); any
  orchestration, gate, loop, resume, or status surface composes native Spec Kit
  primitives.
- Ruff, mypy, and the complete pytest suite pass at the repository thresholds.
- New CLI surfaces have unit, integration, error-path, and idempotency coverage.
- Persisted formats are versioned and have forward migration tests.
- Read-only commands do not mutate repository or ledger state.
- State-changing commands are atomic, interruption-safe, and fail closed on
  ambiguous repository identity.
- Human-readable output remains concise; automation surfaces have stable JSON.
- English and Portuguese documentation remain behaviorally equivalent.
- The changelog records user-visible behavior and migration requirements.
- No capability requires a particular programming language or application
  architecture unless provided by a documented adapter.

## Feature 005 — Native Spec Kit Extension

### Objective

Deliver SpecOps through native Spec Kit extension and hook mechanisms while
retaining the Python CLI as the deterministic engine and preserving a documented
legacy initialization path.

### Required outcomes

- Install, update, disable, enable, and remove SpecOps through native extension
  lifecycle commands.
- Register lifecycle hooks without modifying integration-managed prompt files.
- Support every compatible installed integration through Spec Kit's own command
  registration mechanism.
- Detect supported and legacy installations and provide a non-destructive
  migration path.
- Preserve offline use after the extension and CLI artifacts are installed.
- Make repeated installation and migration idempotent.

### Explicit non-goals

- No ledger schema redesign.
- No context map.
- No autonomous agent dispatch.
- No removal of the legacy initialization path until a later major release.

### Acceptance gate

A clean Spec Kit repository can install, use, update, and remove SpecOps without
leaving modified integration-managed files, while a legacy repository can
migrate without losing configuration or feature ledgers.

### `/speckit.specify` brief

> Package SpecOps as a native Spec Kit extension with lifecycle hooks,
> integration-neutral command registration, idempotent install/update/remove,
> and a safe migration path from marker-injected legacy installations. Keep the
> Python CLI as the deterministic execution engine and preserve offline use.

## Feature 006 — Ledger v2 Integrity

### Objective

Version and harden the execution ledger so it remains correct under upgrades,
interruptions, branch changes, and competing sessions.

### Required outcomes

- Add an explicit ledger schema version and deterministic migrations.
- Use timezone-aware timestamps with stable serialization.
- Reject state-changing operations when feature, branch, baseline, or active
  workspace identity is inconsistent.
- Add locking or compare-and-swap semantics to prevent lost updates.
- Formalize invariants for phases, tasks, recovery, and review cycles.
- Add active artifact, workflow lane, and ledger revision metadata.
- Preserve read compatibility with supported v1 ledgers.

### Explicit non-goals

- Evidence remains compatible with its current representation until Feature 012.
- No new agent orchestration.
- No context routing.

### Acceptance gate

Migration tests cover every supported prior ledger shape; concurrent or stale
writes fail without data loss; interrupted atomic writes leave the previous
valid ledger readable.

### `/speckit.specify` brief

> Introduce a versioned Ledger v2 with migrations, timezone-aware timestamps,
> workspace identity validation, concurrency protection, explicit invariants,
> and richer recovery metadata. Preserve supported v1 ledgers and guarantee
> atomic, interruption-safe state changes.

## Feature 007 — Native Workflow Orchestration

### Objective

Ship an installable **workflow definition** that composes Spec Kit's native
workflow engine to run the SpecOps-augmented lifecycle, plus the ledger
reconciliation and CLI outcome contract that keep SpecOps's deterministic state
authoritative. SpecOps builds **no** orchestrator: Spec Kit already provides the
resumable engine, human gate, bounded loop, and branching (Rule 8).

### Required outcomes

- Deliver a workflow *definition* that composes Spec Kit native steps
  (`command`, `shell`, `gate`, `do-while`, `if`/`switch`) to run specify,
  clarify, checklist, plan, tasks, analyze, implement, and review, interleaving
  the deterministic SpecOps gates at the right points.
- Position the human readiness gate between planning and task generation using
  Spec Kit's native `gate` step — not a SpecOps-built gate.
- Model rejection and corrective review as Spec Kit's native `do-while` loop,
  bounded by its `max_iterations`, conditioned on the SpecOps review outcome.
- Provide ledger reconciliation that aligns the SpecOps ledger with the actual
  repository/workflow state between steps and after a Spec Kit `workflow resume`;
  fail closed on irreconcilable divergence.
- Provide a stable CLI outcome contract (exit codes / signals) so native gate/
  loop/branch steps can distinguish gate rejection, execution failure, and
  infrastructure error.
- Avoid a separate integration-specific agent command dispatcher in SpecOps, and
  avoid reimplementing the engine, resume, gate, or loop.

### Explicit non-goals

- No SpecOps-built workflow engine, resume mechanism, human gate, loop, or
  branching primitive — all are Spec Kit's.
- No lightweight lane.
- No context map.
- No parallel multi-agent fan-out until state ownership is proven safe.

### Acceptance gate

Running the shipped definition under Spec Kit's engine can pause, resume (via
`specify workflow resume`), reject, correct, approve, and recover after
interruption, while SpecOps reconciliation keeps the ledger authoritative and
never lets it diverge silently — and no orchestration primitive is implemented
inside SpecOps.

### `/speckit.specify` brief

> Ship a SpecOps lifecycle workflow *definition* that composes Spec Kit's native
> engine (command/shell/gate/do-while/if) to run the augmented lifecycle with
> deterministic SpecOps gates interleaved, plus ledger reconciliation and a
> stable CLI outcome contract that keep the ledger authoritative. Build no
> engine, resume, gate, or loop inside SpecOps, and no separate agent-dispatch
> abstraction — compose Spec Kit's primitives.

## Feature 008 — Context Map Core

### Objective

Introduce a generic, versioned context map that describes repository contexts,
ownership, phase-specific reading sets, dependencies, gates, and risk metadata.

### Required outcomes

- Define a stack-neutral schema under the SpecOps namespace in `.specify`.
- Separate context matching, reading guidance, topology, dependencies, gates,
  and policy metadata into independently validated fields.
- Provide `context init`, `context validate`, `context resolve`, and
  `context explain` commands.
- Resolve contexts from explicit IDs and repository paths deterministically.
- Detect invalid paths, duplicates, ambiguous ownership, dependency cycles,
  unsafe path traversal, and unsupported schema versions.
- Treat a missing context map as a supported, explicitly reported state.
- Provide stable JSON output for every read-only context command.

### Explicit non-goals

- No semantic source-code dependency parser in the core.
- No automatic edits based on agent inference.
- No planning or review integration until Feature 009.

### Acceptance gate

The same map and inputs always produce the same ordered context package and
reason trace; invalid or ambiguous maps fail before any workflow state changes.

### `/speckit.specify` brief

> Add a generic, versioned SpecOps context map with deterministic path and ID
> resolution, phase-specific read sets, ownership, dependencies, gates, and risk
> metadata. Provide init, validate, resolve, explain, and JSON interfaces while
> keeping the core stack-neutral and safe when no map exists.

## Feature 009 — Context-Aware Planning and Impact

### Objective

Use the context map to minimize agent reads, verify planned topology, and expand
review scope only when declared dependencies justify it.

### Required outcomes

- Resolve and display the minimum context package at each lifecycle phase.
- Require plans to declare context IDs when a map is present.
- Validate planned paths against context ownership without assuming ownership is
  an exclusive write-permission boundary.
- Add `context impact` for changed paths, directly affected contexts, declared
  dependents, contracts, tests, gates, and risks.
- Store the resolved context IDs and map digest in task/review ledger records.
- Detect moved or removed paths that leave the context map stale.
- Make every expanded review file explainable by a dependency or policy edge.

### Explicit non-goals

- No language-specific graph engine in the core.
- No hard rejection solely because a file was not predicted during planning.
- No scope-drift acknowledgement model until Feature 010.

### Acceptance gate

Planning and review produce deterministic, reasoned read scopes; topology drift
is detected; dependency expansion never degenerates into an unexplained
repository-wide read.

### `/speckit.specify` brief

> Integrate the SpecOps context map into planning, implementation, and review.
> Resolve minimal phase-specific reads, validate declared topology, calculate
> explainable impact through declared dependencies, snapshot context provenance
> in the ledger, and detect stale map entries after moves or removals.

## Feature 010 — End-to-End Traceability

### Objective

Create a deterministic trace from requirements through tasks, planned contexts
and paths, commits, evidence, review findings, and corrective work.

### Required outcomes

- Model trace links from success criteria to tasks, paths/contexts, commits,
  evidence, findings, and corrections.
- Validate missing links, dangling references, and contradictory ownership.
- Classify changed paths as `planned`, `discovered-and-acknowledged`, or
  `unexplained`.
- Allow a discovered path to be acknowledged once with a concise reason and
  task association.
- Block review only for unexplained effective-diff paths, not legitimate
  discoveries.
- Add human-readable and JSON trace reports.

### Explicit non-goals

- No structured corrective authorization rules until Feature 011.
- No test-result artifact redesign until Feature 012.

### Acceptance gate

Every effective-diff path and every completed success criterion has a complete,
machine-checkable trace or an explicit blocking diagnostic.

### `/speckit.specify` brief

> Build deterministic end-to-end traceability from success criteria through
> tasks, contexts and paths, commits, evidence, review findings, and corrections.
> Introduce planned, discovered-and-acknowledged, and unexplained path classes so
> review blocks unexplained drift without rejecting legitimate discoveries.

## Feature 011 — Structured Corrective Handoff

### Objective

Make review findings and correction authorization first-class, versioned state
instead of relying on loosely formatted revision prose.

### Required outcomes

- Give each finding a stable ID, severity, rule, location, and concise action.
- Record authorized corrective paths, expected evidence, and closure criteria.
- Track finding state through `OPEN`, `FIXED`, and `VERIFIED` transitions.
- Link corrections to tasks, commits, evidence, and the originating review cycle.
- Add CLI commands to create, validate, report, and close corrective handoffs.
- Render compatible Markdown revision reports from structured state.
- Prevent approval while blocking findings remain unverified.

### Explicit non-goals

- Review findings do not automatically modify product code.
- No issue-tracker integration.
- No parallel correction ownership.

### Acceptance gate

A rejected review can be resumed by a fresh session using only repository state,
and approval is impossible until all blocking findings have verified evidence.

### `/speckit.specify` brief

> Introduce structured corrective handoffs with stable finding IDs, severity,
> authorized paths, expected evidence, closure criteria, lifecycle states, and
> trace links. Keep Markdown revision reports as a rendered human interface and
> prevent approval while blocking findings remain unverified.

## Feature 012 — Gate Profiles and Structured Evidence

### Objective

Replace single global lint/test commands and opaque evidence strings with
context-aware gate profiles and verifiable evidence records.

### Required outcomes

- Define ordered gate profiles with commands, applicability, timeout, required
  status, and failure semantics.
- Select profiles from explicit configuration, context, risk, and changed paths.
- Store evidence as versioned objects containing producer, command, exit code,
  timestamp, commit range, affected paths, summary, and optional artifact digest.
- Preserve migration from current evidence strings.
- Add stable JSON reports and an optional SARIF adapter for review findings.
- Distinguish required, optional, skipped, cached, failed, and unavailable gates.
- Make cache reuse conditional on command, inputs, context-map digest, and commit.

### Explicit non-goals

- SpecOps does not interpret test-framework-specific result formats in the core.
- No remote artifact storage.
- No overlap with Spec Kit's native `gate` step or capability system: SpecOps
  gate *profiles* are deterministic verification command suites invoked as native
  `shell`/`command` steps that produce evidence — a distinct concept from Spec
  Kit's human `gate` (Rule 8).

### Acceptance gate

Every review verdict identifies exactly which gates ran, why they applied, what
inputs they covered, and which immutable evidence records support the result.

### `/speckit.specify` brief

> Add ordered, context-aware gate profiles and migrate evidence from summary
> strings to versioned records with command, result, timestamp, commit range,
> paths, provenance, and digests. Provide stable JSON reporting, safe caching,
> migration compatibility, and optional SARIF output.

## Feature 013 — Lightweight Workflow Lane

### Objective

Provide a proportional workflow for small, reversible changes without weakening
the safety gates required for high-impact work.

### Required outcomes

- Define explicit eligibility and promotion criteria for the lightweight lane.
- Use branch history as the minimal execution state until closure.
- Require stop-and-ask gates for persistence, security, public contracts,
  dependency changes, destructive actions, and ambiguous root cause.
- Permit bundling adjacent reversible changes under human supervision.
- Generate a concise retrospective artifact and evidence at closure.
- Promote to the full feature workflow without losing commits or context.
- Integrate with native Spec Kit workflow primitives rather than duplicating a
  separate orchestrator.

### Explicit non-goals

- No automatic classification of a change as lightweight without confirmation.
- No formal independent review cycle inside the lightweight lane.
- No bypass for applicable deterministic gate profiles.
- No SpecOps-built lane orchestrator: the lane is a Spec Kit workflow definition
  (installed via `specify workflow add`) using native `gate`/`prompt` steps for
  the stop-and-ask checkpoints; SpecOps adds only the eligibility/promotion
  logic, retrospective evidence, and ledger state (Rule 8).

### Acceptance gate

A small change can be completed with materially less ceremony, while any risk or
scope expansion that exceeds the lane is detected and promoted without losing
audit history.

### `/speckit.specify` brief

> Add a human-confirmed lightweight workflow lane for small reversible changes,
> with minimal branch-based state, explicit high-risk stop-and-ask gates,
> retrospective closure evidence, and lossless promotion to the full feature
> workflow when risk or scope grows.

## Feature 014 — Diagnostics and Machine Reports

### Objective

Provide one diagnostic surface that explains installation health, workflow
state, ledger integrity, context health, gate readiness, and the next safe action.

### Required outcomes

- Add `specops doctor` and `specops doctor --json`.
- Diagnose CLI/extension compatibility, integration health, legacy installation
  artifacts, configuration, active feature identity, ledger schema, context-map
  validity, workflow/ledger divergence, and gate availability.
- Separate `ok`, `warning`, `blocking`, and `execution-error` findings.
- Recommend deterministic next actions without mutating state.
- Add a compact project/feature status report for humans and automation.
- Guarantee read-only operation and stable machine-readable schemas.

### Explicit non-goals

- No automatic repair in the first version.
- No telemetry transmission.
- No hosted dashboard.
- No re-checking of what `specify check` and `specify workflow status` already
  report; `specops doctor` complements them, adding only SpecOps-specific
  diagnostics (ledger schema, context-map health, workflow/ledger divergence) and
  deferring to the native commands for engine and integration health (Rule 8).

### Acceptance gate

A user or CI job can identify why a workflow cannot safely continue and obtain a
specific next action from a single read-only command.

### `/speckit.specify` brief

> Add a read-only SpecOps doctor and status reporting surface with stable JSON.
> Diagnose extension and integration compatibility, legacy artifacts,
> configuration, feature identity, ledger and context-map health, workflow drift,
> and gate availability, with severity-classified findings and deterministic
> next-action guidance.

## Feature 015 — External Review Ingestion

### Objective

Let review findings from **any** external reviewer — an LLM code review, a static
analyzer, or a human — enter the structured corrective handoff (Feature 011)
through a stable, versioned, stack-neutral input contract, so the bug-finding
*judgment* SpecOps deliberately does not perform becomes enforceable, auditable
handoff state.

This closes the boundary the roadmap draws on purpose: `/specops-review` (the
Principle IV directive) orchestrates the **agent's own** review — a disciplined,
scoped, single-pass read of the diff against spec/plan/constitution — which is the
always-on baseline reviewer. Feature 015 lets a **stronger or specialized** source
(a multi-agent bug hunt, a static analyzer, a human) feed the *same* handoff, so
the enforcement layer is not limited to the built-in review. SpecOps still never
performs the bug-finding itself (Principle IV) and never re-verifies a finding's
correctness — it records the finding as a snapshot of judgment (like a human's
review comment) and gates on that snapshot deterministically (Principle II/VI).

### Required outcomes

- Provide a versioned, stack-neutral findings **input contract** (a documented JSON
  schema) consumed by `specops handoff finding import-json`, creating structured
  findings from any producer without coupling SpecOps to any specific tool. Like the
  rest of the state-changing surface, ingestion is **invoked by the review directive
  / workflow** (as a step of `/specops-review`), not typed by hand — a human may run
  it directly, but it is engine plumbing, not a daily human command.
- Provide an optional **SARIF input adapter** (complementing the SARIF *output*
  adapter of Feature 012) so SARIF-emitting tools (CodeQL, semgrep, LLM reviewers)
  feed the handoff.
- Record each imported finding's **producer/source** (tool + version) and the
  **commit/effective-diff digest** it was reviewed against; a finding whose
  reviewed range no longer matches the current effective diff MUST be reported as
  **stale**, never silently trusted (reusing the Feature 009/010 digest-drift
  pattern).
- Import findings as **`advisory` by default**; promotion to `blocking` is an
  explicit, audited triage step. No external producer unilaterally blocks a merge;
  an automated reviewer's confidence is not a deterministic gate.
- Guarantee **deterministic ingestion**: identical input produces byte-identical
  handoff state; the approval gate stays deterministic over the recorded snapshot
  even though the upstream review is not reproducible.
- Preserve every read-only/idempotency/exit-code guarantee of the Feature 011
  surface; a re-import of the same findings is idempotent.

### Explicit non-goals

- SpecOps does not run, bundle, or require any specific reviewer (tool-agnostic).
- SpecOps does not judge, re-verify, or calibrate the correctness/confidence of
  imported findings — that stays the producer's and the human's job (Principle IV).
- No auto-blocking on external findings; no bundled LLM-reviewer integration.
- No change to how findings are verified or how approval is gated (Feature 011).

### Acceptance gate

Findings from at least two distinct producers (a JSON contract sample and a SARIF
sample) import deterministically into the handoff as `advisory` findings carrying
their producer and diff digest; a finding whose reviewed range has moved is flagged
`stale`; and approval remains impossible until an imported finding that a human
escalated to `blocking` is verified.

### `/speckit.specify` brief

> Add a versioned, stack-neutral input contract (JSON + an optional SARIF adapter)
> that ingests external review findings into the structured corrective handoff as
> advisory findings carrying producer and effective-diff-digest provenance and
> staleness detection, keeping bug-finding judgment with the producer and
> enforcement with SpecOps.

## Feature 016 — Review Composition in the Workflow

### Objective

Compose the **semantic agent review** (`/specops-review`) and the Feature 011
**blocking-findings enforcement** into the Feature 007 workflow definition, so
running the shipped workflow performs the *actual code review* and enforces its
findings — not only the deterministic gates. Recorded as a follow-up discovered
during Feature 011's review (roadmap replanning policy: a follow-up becomes a new
numbered feature).

**The gap this closes.** Feature 007 shipped a workflow that composes the lifecycle
+ the deterministic gates + a corrective `do-while` loop driven by the `specops
review` (gate) verdict. It deliberately did **not** compose the semantic review or
findings, because structured findings did not exist yet (007 FR-027 excluded the
findings schema; that is Feature 011). Feature 011 then added structured findings
and the blocking-approval invariant at the `DONE` transition — but its scope was
the handoff mechanics, not the workflow. The result: a **workflow-driven** run
today passes the deterministic gates without ever invoking `/specops-review`, so no
findings are recorded and the Feature 011 enforcement gates an *empty set*. The
corrective loop only iterates on mechanical failures (lint/test/drift), never on
"the reviewer found a defect." The implement directive already says "hand off to
`/specops-review`" — but the workflow does not make that hand-off. No feature owned
stitching the two together; this one does.

### Required outcomes

- The workflow's corrective loop MUST invoke the **semantic review** (the
  registered `/specops-review` command, or an equivalent review step that reads the
  effective diff and records structured findings) — not only the deterministic
  `specops review` gate.
- The loop condition and the terminal completion gate MUST react to **unverified
  blocking findings** (Feature 011), so a feature with an open blocking finding
  cannot fall through to `DONE` — not merely to the deterministic gate verdict.
- The deterministic gate (`specops review` / `preflight`) MUST remain the
  fail-closed **precondition**: reject early on a mechanical failure, then run the
  semantic review only once it passes (token discipline, Principle IV).
- Compose **Spec Kit native steps only** (`command`/`shell`/`gate`/`do-while`/`if`)
  and the existing handoff CLI — SpecOps adds no engine, loop, or gate primitive
  (Rule 8, consistent with Feature 007).
- Forward-seam ledger transitions remain owned by the injected directives (Feature
  007 clarification); this feature composes the review step and the findings-aware
  conditions, and MUST NOT duplicate transitions.
- When no structured findings are produced (a repo/agent that does not record
  them), the workflow MUST **degrade** to the prior deterministic-only behavior
  (roadmap Rule 5, Feature 011 degrade path) — never block on an empty finding set.

### Explicit non-goals

- No new orchestrator, loop, gate, or resume primitive (Rule 8).
- No parallel multi-agent fan-out (consistent with Feature 007).
- No change to the finding lifecycle or the `specops handoff` CLI (Feature 011);
  this feature composes them, it does not redefine them.
- Not the external-review ingestion of Feature 015; this composes the **built-in**
  review. (016 depends only on merged features and is buildable immediately, so it
  should generally land **before** 015.)

### Acceptance gate

Running the shipped workflow on a feature that contains a real non-conformity
drives the semantic review, records a **blocking** finding, iterates the corrective
loop until it is fixed and verified, and **cannot reach `DONE`** while that finding
is unverified — proving the workflow *performs and enforces* the review, not just
the deterministic gates; a feature with no findings still completes (degrade).

### `/speckit.specify` brief

> Compose the semantic agent review (`/specops-review`) and the Feature 011
> blocking-findings enforcement into the Feature 007 workflow definition, so a
> workflow-driven run performs the actual code review, records structured findings,
> and makes the corrective loop and completion gate react to unverified blocking
> findings — using only Spec Kit native steps and the existing handoff CLI, with the
> deterministic gate kept as the fail-closed precondition and safe degradation when
> no findings are produced.

## Feature 017 — Gate Rename & Vocabulary Pass

### Objective

Correct the review/enforce vocabulary before 1.0 so the deterministic gate is no
longer misnamed "review". Rename the gate suite `specops review → specops preflight`
and reserve "review" for the things that genuinely review. This is standalone
naming hygiene — it depends on no other feature and is buildable immediately;
extracted from Feature 015 because it is orthogonal to the ingestion work and must
not be coupled to that feature's dependency on Feature 012.

**Why it matters even though the CLI is workflow-driven.** The audience for the
command name is the **workflow/directive author** who composes with these
primitives, not the daily human. A primitive named `review` that only *gates* risks
**miscomposed workflows** — an author writes "run `specops review`" believing the
review happens there and omits the actual review step (exactly the Feature 016 gap).
Honest primitive names are how correct workflows get composed.

### Required outcomes

- Rename the deterministic gate suite (reconcile/lint/test/drift) from `specops
  review` to **`specops preflight`**, so the name matches what it is — a mechanical
  verification gate, not a code review. "Review" is reserved for the phase
  (`REVIEW`), the `/specops-review` directive (which genuinely orchestrates the
  agent's review), and the cycle verdict (`APPROVED`/`REJECTED`).
- Retain `specops review` as a **deprecated alias**: identical behavior plus a
  one-line deprecation notice on stderr, for a defined window. Remove no earlier than
  the next MINOR release, and never inside a patch.
- Update the directive templates (including the Feature 007 `workflow.yml` steps),
  the constitution, and the EN/PT documentation in the same change set, keeping them
  behaviorally equivalent.
- Sweep for other overloaded terms while here (a deliberate pre-1.0 vocabulary pass)
  and rename or document any that mislead the composing author, applying the same
  alias/deprecation discipline to any additional user-facing rename.

### Explicit non-goals

- No behavior change to the gate itself — this is naming, not logic.
- No breaking removal in this feature; the alias must ship and stay for its window.
- No rename of stable persisted fields or JSON keys that downstream features
  (011–016) already bind to, unless an alias preserves the old key.

### Acceptance gate

`specops preflight` runs the gate suite and `specops review` still works as a
deprecated alias emitting a one-line notice; the shipped `workflow.yml`, directives,
constitution, and docs use `preflight`; and no consumer (workflow step, JSON
contract, test) breaks on the rename.

### `/speckit.specify` brief

> Rename the deterministic review gate `specops review → specops preflight`,
> retaining `specops review` as a deprecated alias with a stderr notice for a defined
> window, and reserve "review" for the phase, the `/specops-review` directive, and
> the verdict. Update the workflow definition, directives, constitution, and EN/PT
> docs, and sweep for other overloaded terms as a pre-1.0 vocabulary pass — behavior
> unchanged, no breaking removal in this feature.

## Feature 018 — Internal Hardening

### Objective

Consolidate the internal infrastructure duplicated across Features 008–013 into
single definition sites, with byte-identical CLI behavior throughout. Feature
artifacts exist at `specs/018-internal-hardening/` (ACTIVE — consult them for
authoritative detail).

### Required outcomes

- One command-result abstraction (`outcome.CommandResult`) serves all five command
  families; the two mirrored result dataclasses are eliminated.
- One output-emission function replaces the five per-family emit helpers; the lane
  JSON envelope gains the standard fields it was missing — the feature's **single
  sanctioned behavior delta**, additive only.
- Zero cross-module references to underscore-prefixed helpers in production code
  (39 verified sites promoted to documented public names, no aliases).
- One ledger-loading path, one evidence-grammar owner, one finding-record factory
  with a co-located, round-trip-tested line parser/renderer.
- Test harness consolidated: one git helper, shared parametrized ledger builders,
  in-process integration tests by default with an explicit subprocess smoke set.
- A golden-capture harness proves the behavior freeze mechanically at every story
  checkpoint.

### Explicit non-goals

- No new runtime dependencies; no ledger schema bump (stays v7).
- No overlap with issues #23–#28 (tracked separately) and no dependency changes
  (GitPython is Feature 020).
- No reimplementation of anything Spec Kit provides (Rule 8).

### Acceptance gate

Golden replay is byte-identical across all command families except the lane JSON
envelope addition; the cross-module privacy scan reports zero; every consolidated
artifact has exactly one definition site; the full suite passes at the repository
thresholds with integration wall-clock reduced ≥30%.

### `/speckit.specify` brief

> Consolidate the duplicated internal infrastructure that accumulated across
> features 008–013 — result types, output emission, cross-module private API,
> ledger reads, evidence grammar, finding records, test harness — without changing
> any user-facing CLI behavior or output contract, except the acknowledged lane
> JSON envelope omission, which is fixed. (Executed 2026-07-25; artifacts at
> `specs/018-internal-hardening/`.)

## Feature 019 — Hardening II: API & State Robustness

### Objective

Finish the internal robustness work Feature 018 deliberately excluded: decompose
the remaining long state-transition functions, replace fragile internal signatures
and duplicated parsing, type the ledger records, and fix the known ledger-lock
race — all behavior-preserving.

### Required outcomes

- Decompose `status` phase-transition and task-completion flows into named
  sub-steps with a single DONE-gate implementation (today duplicated verbatim).
- Replace the handoff loader's union return with a typed error path, removing the
  repeated isinstance boilerplate at every caller.
- Single `git diff --name-status` parser (rename-awareness as a parameter) shared
  by the lane and gitops paths; the `"(human)"` ledger sentinel no longer leaks
  into generic git helpers (callers filter).
- Ledger template rendering asserts placeholder completeness (no silent `{{...}}`
  residue on template drift).
- `TypedDict` schema for ledger records (tasks, findings, review cycles, evidence)
  giving mypy key-level checking with zero serialization change.
- Gate-profile field knowledge single-sourced between lenient parse and validate
  (declarative field table); doctor's error path no longer threads exceptions as
  arguments.
- Fix the ledger-lock stale-reclaim race (TOCTOU): either harden the in-tree lock
  or adopt a locking dependency — the decision and its Complexity Tracking
  justification belong to this feature's plan (a new runtime dependency requires
  constitutional justification).

### Explicit non-goals

- No user-visible behavior, output, or exit-code change; no schema bump.
- No new CLI surfaces.
- Not the GitPython replacement (Feature 020).

### Acceptance gate

Full suite green with byte-identical CLI behavior; the lock race is covered by a
concurrency test that fails on the old implementation; mypy passes with the typed
ledger records; the duplicated DONE gate, diff parser, and sentinel special-case
each have exactly one implementation.

### `/speckit.specify` brief

> Complete the internal robustness pass deferred from Feature 018: decompose the
> long status transitions, type the ledger records, single-source the remaining
> duplicated parsers and gates, remove domain sentinels from generic git helpers,
> assert template-rendering completeness, simplify doctor's error flow, and fix
> the ledger-lock stale-reclaim race — all with zero user-visible behavior change.

## Feature 020 — GitPython Removal

### Objective

Replace GitPython with direct git plumbing invocations behind the existing gitops
seam, removing three runtime dependencies (gitpython, gitdb, smmap — the library
is in maintenance mode) and the associated mypy override, while keeping every
git-dependent behavior byte-identical.

### Required outcomes

- `gitops` becomes the single git access layer, exposing a minimal repository
  abstraction (root discovery, branch, HEAD, commit ranges, ancestry, blob/tree
  lookup, porcelain status/diff) implemented over `git` plumbing commands.
- GitPython's error taxonomy is mapped to the existing SpecOps error contract;
  exit codes and diagnostics are preserved.
- The constitution's Technical Constraints dependency list is amended in the same
  change set (GitPython is currently named there).
- The mypy `git.*` override is removed from `pyproject.toml`; type annotations
  move to the new abstraction.
- Behavior verified against the Feature 018 golden-capture harness plus the
  subprocess smoke set (real repositories, real encodings, Windows-class paths).

### Explicit non-goals

- No new git capabilities or performance work beyond the mechanical replacement.
- No change to what is recorded in the ledger.
- No CLI surface change.

### Acceptance gate

The dependency tree contains no gitpython/gitdb/smmap; all git-dependent commands
replay byte-identical on the golden fixtures; the full suite passes on all CI
platforms; the constitution amendment lands in the same change set.

### `/speckit.specify` brief

> Replace GitPython with direct git plumbing behind the gitops seam: a minimal
> typed repository abstraction, an error-taxonomy mapping preserving today's
> diagnostics and exit codes, removal of the gitpython/gitdb/smmap dependencies
> and the mypy override, and a constitution amendment to the named dependency
> list — behavior byte-identical, verified against the golden-capture harness.

## Feature 021 — Contract Freeze for 1.0

### Objective

Declare and enforce the stability of every surface adopters bind to —
`specops.json`, `status.yaml`, `lane.yaml`, gate-profile files, JSON output
envelopes, exit codes, and the findings-input contract — so a 1.0.0-rc can be cut
per the milestone-based release strategy.

### Required outcomes

- A published stability policy: which surfaces are frozen, what additive change
  means for each, and the deprecation discipline for anything else (extending the
  Feature 017 alias precedent).
- Contract tests that lock the frozen shapes (schema-level assertions over the
  persisted formats and output envelopes), failing on any unversioned change.
- Versioning policy for post-1.0 evolution of persisted formats (migration
  obligations per ledger schema bump, envelope `output_version` semantics).
- CHANGELOG and EN/PT documentation state the freeze; the 1.0.0-rc is cut when
  the real-usage criterion of the release strategy is satisfied.

### Explicit non-goals

- No new capabilities; freezing is the feature.
- No removal of deprecated aliases inside this feature.

### Acceptance gate

Every frozen surface has a contract test and documented stability class; a
1.0.0-rc can be tagged with the stability policy published, and any breaking
change afterward is mechanically detected by the contract tests.

### `/speckit.specify` brief

> Freeze the adopter-facing contracts for 1.0: publish the stability policy for
> persisted formats, JSON envelopes, and exit codes; add contract tests that lock
> the frozen shapes; define the post-1.0 versioning and migration obligations; and
> cut 1.0.0-rc once the real-usage criterion is met — no new capabilities, no
> alias removals.

## Feature 022 — Lifecycle Recording Coverage

### Objective

Give every Spec Kit lifecycle command a defined SpecOps story, closing the two
coverage gaps found in the 2026-07-30 directive-contract review: the
task-list-mutating auxiliary commands (`/speckit.converge`,
`/speckit.taskstoissues`) have no directive, no hook, and undefined ledger
behavior; and the optional-step decisions (clarify/checklist/analyze) are
recorded only in workflow-driven runs — and even there through a seam that
fails before the ledger exists (issue #50).

### Required outcomes

- A converge directive/hook defining the SpecOps steps when converge appends
  tasks to an existing `tasks.md`: appended tasks enter the ledger through a
  deterministic CLI path (append vs. rebaseline semantics decided in the
  feature's plan), carry `[SC-xxx]` coverage tags, and reconcile cleanly.
- Running converge on a SpecOps-managed repository without the recording path
  fails closed with a specific diagnostic — never silent ledger divergence.
- `/speckit.taskstoissues` is verified and documented as read-only with respect
  to ledger state (or given a trivial directive if it is not).
- Optional-step decision parity: clarify/checklist/analyze run/skip decisions
  are recorded in **both** entry modes (workflow-driven and slash-command),
  through a recording seam that works before the ledger exists — buffered,
  earlier ledger creation, or retroactive recording at `init-spec` — building on
  the issue #50 fix.
- Recording is mandatory; the step is not. Every optional step remains freely
  skippable — a `skip` is a first-class recorded decision, and no entry mode
  ever forces an optional step to run or blocks on a recorded skip (Design
  Philosophy: record, do not validate).
- The `--if-needed` asymmetry between the workflow definition (idempotent
  engine re-runs) and the directives (bare fail-closed transitions with
  stop-and-ask) is documented as a deliberate contract.
- New behavior degrades safely: with SpecOps not initialized, every new
  directive is a no-op (Rule 5).
- Contract discipline: additive only under the Feature 021 freeze; any ledger
  schema change ships with a migration per the post-1.0 versioning policy.

### Explicit non-goals

- No reimplementation of converge or taskstoissues themselves (Rule 8) —
  SpecOps adds only the recording, validation, and ledger layer.
- No automatic classification or judgment of converge-added work — record, do
  not validate (Design Philosophy).
- No issue-tracker integration beyond what `taskstoissues` already does.

### Acceptance gate

On a SpecOps-managed fixture: converge-appended tasks enter the ledger with SC
tags and execute through the normal start/complete loop with `specops
reconcile` green; converge without the recording path fails closed; and a full
lifecycle run in either entry mode leaves all three optional-step decisions
recorded in the ledger — including a run where the human skips every optional
step, which completes without obstruction.

### `/speckit.specify` brief

> Define the SpecOps story for every lifecycle command: a converge directive
> with deterministic ledger append/rebaseline semantics and SC coverage tags, a
> verified read-only taskstoissues, and optional-step decision recording that
> works in both workflow-driven and slash-command runs including before the
> ledger exists — every decision recorded, no optional step made mandatory,
> fail closed on unrecorded task-list mutation, degrade to no-ops without
> SpecOps, and stay additive under the 1.0 contract freeze.

## Feature 023 — Context Read-Set Consumption in IMPLEMENT

### Objective

Close the Feature 009 loop: the minimal phase read set is computed at plan time
(`context plan-check`) and consumed at review time (`context impact`), but
nothing consumes it during IMPLEMENT — the phase that reads the most. Make the
implement directive resolve and honor the minimal read set.

### Required outcomes

- The implement directive instructs the agent, at session start before the
  first task, to resolve the IMPLEMENT-phase read set (`specops context resolve
  --phase IMPLEMENT`, per task path or feature-level) and scope its reads to
  the resolved context package.
- Out-of-set reads follow the paved road: a genuine discovery is acknowledged
  through the existing Feature 010 flow (`specops trace acknowledge`) — the
  read set is guidance plus record, never a gate.
- Reuse the existing deterministic resolution and stable JSON (Feature 008) —
  no new resolution engine. Whether the task's resolved read set is also
  surfaced in `status start-task` output (additive only under the 021 freeze)
  is decided in the feature's plan.
- New behavior degrades safely: with no context map the directive step is a
  supported no-op (Rule 5).
- English and Portuguese documentation updated equivalently.

### Explicit non-goals

- No enforcement or blocking on out-of-set reads — this feature scopes reads;
  it does not create a new gate.
- No change to context-resolution semantics or the context-map schema.
- No new CLI surface unless the plan proves `context resolve` insufficient for
  per-task scoping.

### Acceptance gate

On a mapped fixture, an IMPLEMENT session's prescribed reads are covered by the
resolved context package for each task; an out-of-set discovery is acknowledged
through the existing trace flow without blocking; and an unmapped repository
behaves exactly as today.

### `/speckit.specify` brief

> Consume the context map's minimal read set during IMPLEMENT: the implement
> directive resolves the phase read set with the existing `context resolve
> --phase` surface and scopes agent reads to it, out-of-set discoveries flow
> through the existing acknowledgement path, behavior degrades to a no-op
> without a map, and no new gate or resolution engine is introduced.

## Feature 024 — Test Execution Only at the Review Gate

### Objective

Stop the SpecOps workflow from running the target project's test suite
redundantly within a single feature run. Today a full run executes the suite
`U+2` times (once per user story via `complete-task --auto`, once in the soft
review gate, once again in the terminal gate). Move all test execution to the
review gate: closing a user story records only diff/commit evidence and runs no
test, and the terminal gate reuses the soft gate's already-computed full-suite
result instead of re-running it. On the happy path a per-story test is purely
confirmatory — the story's code is already written and committed before it would
run — so it only adds cost; the gate remains the single point of test enforcement.

### Required outcomes

- Closing a user story's final task with `--auto` runs no test command; it still
  records commit and code-diff evidence mechanically (development-phase provenance
  preserved).
- The terminal gate reuses the soft review gate's full-suite result within the
  same corrective-loop iteration when nothing relevant changed, so the full suite
  executes at most once per iteration — activating Feature 012's latent gate-run
  evidence reuse.
- Only command-executing gates (`lint`, `test`) participate in reuse; the
  state-derived gates (`reconcile`, `working-tree`, `drift`) always recompute. The
  cache key includes a working-tree digest so any change — committed or not —
  invalidates reuse; a new run supersedes the prior record for its key.
- The gate-run cache is ephemeral, git-directory-local state
  (`<git-dir>/specops/gate-cache/<feature>.yaml`), never the committed ledger, so
  `preflight` stays byte-for-byte read-only with respect to the ledger and the
  working tree (Principle IV needs no amendment; Principle III narrows so `--auto`
  runs no test).
- The review gate remains the single point of test enforcement — no change reaches
  DONE without a passing full-suite gate result. Existing ledgers and evidence
  records remain readable.

### Explicit non-goals

- No targeted/impacted per-story testing or framework-specific test selection —
  SpecOps stays agnostic to test frameworks and result formats (deferred as YAGNI;
  reintroducible later as an optional client-provided command).
- No change to correctness-enforcement strength; only the *location* and
  *redundancy* of test execution change.
- No persisted cross-clone audit trail for gate runs — they are reproducible; the
  durable audit remains the review verdict plus `complete-task` task evidence.

### Acceptance gate

On the happy path for a `U`-user-story feature the full suite executes exactly
once (down from `U+2`) with zero per-story runs; running the gate suite twice over
an unchanged tree executes each command once and reports the second as reused; a
tree change invalidates reuse; closing a story with `--auto` invokes no test but
still records commit/diff evidence; and the committed ledger and working tree are
byte-identical before and after any `preflight` run.

### `/speckit.specify` brief

> Move all test execution to the review gate: closing a user story records only
> commit/diff evidence and runs no test, and the terminal gate reuses the soft
> gate's already-computed full-suite result (via an ephemeral git-directory-local
> gate-run cache keyed on command, commit range, paths, context digest, and
> working-tree digest) so the suite runs at most once per corrective iteration —
> the gate stays the single point of test enforcement, `preflight` stays
> byte-for-byte read-only, and existing ledgers remain readable.

## Feature 025 — Review Round Integrity

### Objective

Harden the multi-round semantic review loop (Feature 016 + `templates/review.md`)
so no approval can rest on an incomplete defect hunt and reviewer non-determinism
cannot spin the loop without bound. Today a rejected round that fails at the
deterministic gates (Step 2) never reaches the semantic review (Step 3); when a
round finally passes the gates, the reviewer's incremental instinct can approve a
small delta that no full `baseline..HEAD` hunt ever covered — and nothing caps
the round count. Close both holes deterministically, recording not validating.

### Required outcomes

- Each Step-3 round records a `reviewed_range` derived deterministically from
  commit ranges — the anchor round covers `baseline..HEAD`; a corrective round
  covers `prev_to..HEAD`. The range is computed from the ledger baseline and
  round HEADs, never self-reported by the reviewer.
- Approval fails closed unless the union of recorded `reviewed_range`s covers the
  full `baseline..HEAD` (at least one anchor round exists). A legacy ledger with
  no reviewed-scope records degrades to the current cycle-result behavior.
- `templates/review.md` Step 3 distinguishes the anchor round (review the full
  effective diff) from a corrective round (review `prev_to..HEAD` in full file
  context for regression, plus verify each `FIXED` finding); re-hunting unchanged,
  already-reviewed code is an explicit non-goal.
- A configurable round cap halts and asks a human when exceeded — the
  non-pierceable core, recorded as ledger state, never a judgment on a finding.
- Ledger schema bump with forward migration; English and Portuguese documentation
  updated equivalently.

### Explicit non-goals

- No judgment of whether a finding is legitimate or a reason is good (Principle IV
  / "record, do not validate").
- No change to the deterministic `preflight` gate suite (Features 004/012/024) —
  this feature hardens the semantic review loop, not the gates.
- No auto-fixing, auto-dismissing, or auto-verifying of findings.
- No new resolution engine — reviewed scope reuses the existing gitops name-only
  diff against the ledger baseline.

### Acceptance gate

A REJECTED(gates) → REJECTED(anchor Step-3) → APPROVED(corrective) sequence
records a union `reviewed_range` covering `baseline..HEAD`; an APPROVE attempt with
no anchor full pass fails closed; a run exceeding the round cap halts and asks; and
a legacy repository with no reviewed-scope records still closes through the prior
cycle-result path.

### `/speckit.specify` brief

> Harden the multi-round semantic review so approval requires a recorded anchor
> round covering the full `baseline..HEAD` defect hunt, corrective rounds are
> scoped to `prev_to..HEAD` (full file context for regression) plus `FIXED`-finding
> verification, each round's reviewed range is derived deterministically from commit
> ranges (no self-reporting), a union-coverage guard fails approval closed when no
> anchor pass exists, and a configurable round cap halts and asks a human — all
> recording, never judging a finding's merit, and degrading to today's behavior on
> legacy ledgers.

## Feature 026 — Supported Recovery Operations

### Objective

Give the ledger a **supported way to be corrected**. Today the two states an
interrupted session leaves behind have no legal move: a task closed with wrong or
missing evidence cannot be amended (`start-task` refuses to reopen it,
`complete-task` refuses to write to it — #74), and the active-feature pointer
`.specify/feature.json` can only be repointed by hand (#75), which contradicts the
workflow's own rule that ledger state is CLI-only. Both push the operator toward
hand-editing the very files the ledger exists to make trustworthy. Close both with
auditable commands, recording — never laundering — the correction.

### Required outcomes

- `specops status amend-task <id> --evidence … --reason …` **appends** a
  correction to a DONE task rather than rewriting it: the ledger records both what
  was claimed and what was later verified, so an amended task is *more*
  informative than a silently-correct one. Reopening a DONE task remains
  unsupported — amendment-only cannot be used to quietly launder a bad close.
- `specops feature use <dir>` repoints the active feature explicitly, validating
  that the directory exists and carries the expected artifacts; `status init-spec`
  repoints to the feature it initializes, covering the common case with no extra
  step.
- `consistency`, `preflight`, and `status show` echo the resolved feature
  directory, so a stale pointer is visible in the very output it would otherwise
  corrupt. (Shipped ahead of this feature in `0.12.0` — the defect half of #75.)
- `specops feature rename <old> <new>` makes renumbering a supported operation
  (directory, branch reference, artifacts, ledger identity) instead of the current
  delete-the-ledger-and-re-init improvisation.
- SpecOps resolves the active feature with the **same precedence Spec Kit uses**
  (`SPECIFY_FEATURE_DIRECTORY` before `.specify/feature.json`). Added during
  specification: SpecOps reads only the pointer file today, so with the override set
  the two tools resolve different features — the #75 failure through another door,
  and one that would make `feature use` report a repoint that has no effect.
  `feature rename` refuses when the override names the source directory, since
  completing it would leave the override aimed at a directory that no longer exists.
- An amended evidence value never loses its provenance by being **inherited**:
  closing a review finding with automatic evidence copies the task's recorded
  string, so that path carries the amendment marker too. Added during
  specification — without it the correction is laundered one record downstream,
  which is the outcome this feature exists to prevent.
- Ledger schema bump with forward migration if the amendment record requires one;
  English and Portuguese documentation updated equivalently.

### Explicit non-goals

- No judgment of whether an amendment's reason is good (Principle IV / "record,
  do not validate").
- No reopening of DONE tasks, and no editing or deletion of a prior evidence
  entry — corrections are append-only.
- No automatic recovery: SpecOps never infers what the interrupted session
  *meant* to record.
- No change to the deterministic gate suite or to the review loop.

### Acceptance gate

A task closed with wrong evidence can be amended and the ledger shows both
records with their reasons; `reconcile` accepts the amended ledger; a fresh
feature initialized by `init-spec` is validated by `consistency` without any hand
edit of `feature.json`; a renumbered feature keeps a coherent ledger identity;
and every one of the new commands refuses non-zero with a reason on its
precondition failures (the #72 invariant).

### `/speckit.specify` brief

> Add the ledger's supported correction path: an append-only
> `status amend-task` that records a corrected evidence entry and its reason on an
> already-DONE task without reopening it, a `feature use` command plus automatic
> repointing by `init-spec` so the active-feature pointer is never edited by hand,
> and a `feature rename` that carries a renumbering across directory, branch,
> artifacts, and ledger identity — all recording, never validating, and never
> mutating or deleting a prior evidence entry.

## Feature 027 — Cross-Round Review Coverage

### Objective

Make review rounds **accumulate** coverage instead of shrinking it. Feature 025
scopes a corrective round to `prev_to..HEAD` plus prior findings' files, which is
correct as a *priority* and unsafe as a *boundary*: it assumes round 1 read the
baseline completely and correctly, which is exactly the assumption a review exists
not to rely on. A defect in the baseline that round 1 missed becomes structurally
invisible to every round that follows — and the more rounds a feature needs, the
more confident the process looks while its coverage narrows (#76). An adopter's
out-of-band full-feature review has already caught, in this blind spot, two
blocking defects in one feature and a cross-tenant data leak in another, the
latter after four rounds including one that ended APPROVED.

### Required outcomes

- `handoff record-scope` keeps presenting `prev_to..HEAD` plus prior findings'
  files as the round's **priority**, but also emits the full `baseline..HEAD` set
  marked as not yet re-verified this round. The narrowing becomes a
  recommendation the reviewer can see past, not a boundary the tool enforces
  invisibly. Not yet shipped — the `0.12.0` release notes claim no part of it, and
  `record-scope` still emits the priority set alone; this is the feature's first slice.
- The ledger tracks, across rounds, which baseline product paths have been read by
  *some* round and which have never been read by any — derived from recorded
  ranges, never self-reported.
- APPROVED fails closed while the never-read set is non-empty, with the same
  legacy-degradation rule Feature 025 established for ledgers carrying no
  reviewed-scope records.
- The reviewer directive states the tradeoff explicitly: if a round declines to
  read part of the baseline for context-budget reasons, that decision is the
  reviewer's to record, not the tool's to make silently.

### Explicit non-goals

- No re-reading mandate: the feature records what was covered, it does not
  prescribe how a reviewer spends its context.
- No change to the round cap, the finding lifecycle, or the deterministic gate
  suite.
- No path-similarity heuristics — coverage stays derived from commit reach, as
  `reviewscope.assess` already computes it.

### Acceptance gate

A REJECTED → REJECTED → APPROVED sequence in which no round ever read a
baseline-changed file fails closed on approval and names that file; the same
sequence with an anchor round covering it approves; a ledger with no
reviewed-scope records still closes through the prior behavior; and
`record-scope` on a corrective round emits both the priority set and the
not-yet-re-verified full set.

### `/speckit.specify` brief

> Make multi-round review accumulate coverage: `handoff record-scope` emits the
> full `baseline..HEAD` set alongside the corrective priority set marked as not
> yet re-verified, the ledger derives from recorded ranges which baseline product
> paths no round has ever read, and APPROVED fails closed while that never-read
> set is non-empty — degrading to today's behavior on ledgers with no
> reviewed-scope records, and never prescribing how a reviewer spends its context.

## Feature 028 — Native Code Review in `/specops-review`

### Objective

Make `/specops-review` actually invoke the agent's native code reviewer instead of
mentioning one as a conditional example. In an adopter run the review executed in a
subagent without Claude Code's Skill tool: `/code-review` never ran, the reviewer fell
back to a manual pass without saying so, and three rounds of verdicts carried no trace
of it.

### Required outcomes

- The review command is rendered per installed integration from a built-in map. Each
  copy names its own native reviewer and makes invoking it mandatory, or states plainly
  that there is none.
- The map lists only reviewers that are built in, that the agent can invoke itself
  mid-session, and that can target the round's range, each backed by the tool's own
  documentation. Today that is Claude Code's `/code-review`.
- The instruction covers delegated subagents (they need the invocation mechanism) and
  a no-silent-fallback convention: an advisory `native-review-not-run` finding.
- An optional `specops.json` → `native_review` block overrides the reviewer or its
  effort per integration, and fails closed on invalid input.

### Explicit non-goals

- No change to the review process, the ledger, the CLI command set, the finding model
  or the approval gates.
- No attempt to verify that the native reviewer actually ran.

### Acceptance gate

With Claude Code installed, the rendered review command names `/code-review` and the
Skill tool with no conditional wording; a second installed integration renders its own
reviewer or its absence; installed projects receive it through
`specops extension update`; and the existing review, ledger and approval suites pass
unchanged.

### `/speckit.specify` brief

> Make `/specops-review` use the configured integration's native code reviewer: render
> the review command per integration naming the exact command (Claude Code:
> `/code-review` via the Skill tool, effort high), mandatory where it exists and
> including delegated subagents, with an advisory `native-review-not-run` finding when
> it does not run, and per-integration overrides in `specops.json` — without changing
> the review process or its records.

## Feature 029 — Spec Kit Extension Package

### Objective

Make SpecOps work correctly on current Spec Kit releases, then ship it as a real
Spec Kit extension package, installed and managed by `specify extension`, so every
lifecycle hook calls a registered command instead of carrying its directive as an
inline prompt.

A 2026-12-15 review against Spec Kit 1.5.1 found five defects. Both shipped
workflows fail the engine's own validation (gates with `[run, skip]`/`[clear, flag]`
options and no valid `on_reject`; in `specops-lite`, choosing `cancel` or `halt`
never stops the run). The workflow's semantic-review step dispatches
`speckit.specops.review`, a command SpecOps never installs. An installed `none`
integration aborts `specops extension install`. The Gemini review command is
Markdown written into a `.toml` file. And `specops doctor` reports `ok` through all
of it.

It also found a design gap. Spec Kit treats each hook as a command to invoke:
mandatory hooks render only `EXECUTE_COMMAND: {command}`, and the `prompt` field is
shown only for optional hooks as a confirmation question. SpecOps hooks carry no
`command`, so the directives reach the agent only if the model reads the YAML on
its own. SpecOps is also invisible to `specify extension list`, and
`specops extension` reimplements a lifecycle Spec Kit already ships (Rule 8).

### Required outcomes

**US1 (P1) — compatibility fixes, independently testable:**

- Both workflows pass Spec Kit's `validate_workflow`: `on_reject: skip` on the
  run/skip and clear/flag gates, and the `specops-lite` stop options renamed to
  `abort` so choosing them ends the run.
- A test runs Spec Kit's real `validate_workflow` over both templates, with
  `specify-cli` as a dev-only dependency (runtime stays offline and dependency-free).
- The workflow's semantic-review step dispatches a review command that exists for
  every installed integration.
- Integrations with no command files (`none`) are skipped; install fails only when
  no usable integration remains.
- A TOML-format integration (Gemini) receives a valid TOML review command.
- `.specify/integration.json` is read with a UTF-8 BOM and in the legacy
  single-`integration` shape, as Spec Kit itself accepts.
- `specops doctor` reports an invalid installed workflow instead of `ok`.
- The workflows declare a tested `speckit_version` floor (at least `>=0.15.1`).

**US2+ — extension package:**

- The wheel ships an extension package (`extension.yml` plus one command file per
  directive) under the `specops` extension id.
- Every hook references a command named `speckit.specops.<stage>`; the directive
  text lives in that command file, sourced from the existing directive templates.
- The review command is `speckit.specops.review`, the id the workflow engine
  dispatches. `/specops-review` is removed with no alias: no SpecOps tooling needs it, and
  users switch to the new name when they migrate.
- `specops extension install|update|disable|enable|remove` delegate to the matching
  `specify extension` and `specify workflow` commands; SpecOps keeps only what Spec
  Kit lacks (`specops.json`, ledgers, the per-integration review rendering).
- Detection reports a new installation state for the current hand-written manifest,
  and `specops extension migrate` moves it to the package without losing
  configuration, ledgers or foreign extension entries.
- `specops doctor` also reports an extension that Spec Kit does not list.
- Each release publishes an extension archive installable from its URL, and SpecOps is
  submitted to Spec Kit's community catalog after `0.15.0` is out.
- `specops init` becomes the front door: it checks the requirements, offers `git init`
  and installs the extension package, like `specops extension install`. It no longer
  injects directive blocks into Spec Kit's prompts; existing blocks are still recognized
  and removed by `migrate`.
- SpecOps states its Spec Kit requirement up front (README, CHANGELOG, `init`,
  `extension` commands and `doctor`). When Spec Kit is too old, it offers both ways out:
  update Spec Kit, or go back with `pip install "speckit-specops<0.15"`.
- The README Quick Start uses `specops init`.

**Spec Kit behaviors that shape the design** (checked on 1.5.1 while specifying):

- `specify extension add` registers commands only for the active integration, so SpecOps
  must cover the other installed ones.
- Switching the active integration rewrites its commands from the package, so the
  per-integration review text cannot depend on editing installed files.
- `specify extension update` only looks at catalogs, so updating the shipped package
  means reinstalling it.
- Installing over a 0.14.x manifest leaves its top-level command entries behind, so
  `migrate` must remove them.
- Spec Kit 1.5.1 needs Python 3.11+, so the validator test cannot run on the 3.10 CI job.
- The built-in community catalog is discovery only, and an archive needs `extension.yml`
  at its top level, so the repository's source archive is not installable.

### Explicit non-goals

- No change to the ledger schema, the CLI gate commands, the finding model or the
  review process.
- No new orchestration: workflows keep composing native steps only.
- No use of Spec Kit agent `events` yet; that is a later, separate decision.
- No removal of the `specops init` command, and no forced migration of projects that
  still carry injected blocks.

### Acceptance gate

On a clean Spec Kit repository at the declared floor and at the latest release,
`specify workflow run specops` and `specops-lite` pass the engine's validation (the
US1 test proves it in CI), `specops extension install` succeeds with `none` and a
TOML integration installed and leaves `specify integration status` at OK, SpecOps
appears in `specify extension list`, every SpecOps hook in `.specify/extensions.yml`
names a command that exists for each installed integration, `doctor` flags an
invalid workflow, and a repository on the 0.14.x manifest migrates with its ledgers
and foreign entries intact.

### `/speckit.specify` brief

> Make SpecOps compatible with current Spec Kit releases and repackage it as a
> native Spec Kit extension, in one release. First (P1, independently testable):
> make both workflows pass Spec Kit's own `validate_workflow` (gate `on_reject`
> fixes, lite stop options that really abort) with a test that runs the real
> validator, make the workflow's review step dispatch a command that exists, skip
> integrations without command files such as `none`, write a valid TOML review
> command for Gemini, accept BOM and legacy `integration.json`, and make `doctor`
> report an invalid workflow instead of `ok`. Then: ship an `extension.yml` whose
> hooks call registered `speckit.specops.*` commands holding today's directive
> text, install and manage it through `specify extension` and `specify workflow`
> instead of hand-writing `.specify/extensions.yml`, rename the review command to
> `speckit.specops.review` with no `/specops-review` alias, make `specops init` install
> the package instead of injecting prompt blocks, state the Spec Kit requirement with a
> downgrade option, migrate 0.14.x installations losslessly, and publish a release archive ready for Spec Kit's
> community catalog — without changing the ledger, gates or review process.

## Dependency and Replanning Policy

- A feature may be split when `/speckit.clarify` or `/speckit.plan` proves that
  it cannot remain independently testable or reviewable.
- A split receives the next available feature number; the original row records
  the replacement IDs and becomes `SUPERSEDED` only if no part remains.
- Reordering requires updating dependency columns and documenting the reason in
  the first affected feature's `research.md`.
- New requirements discovered during implementation do not enter the active
  feature unless they are necessary to satisfy an existing success criterion.
- Security or data-integrity defects may interrupt the roadmap through a
  dedicated fix branch, but fixes are never added as roadmap features.

## Release Milestones

### Foundation complete

Features 005–007 are merged. SpecOps installs natively, owns a versioned and
concurrency-safe ledger, and can run the full lifecycle through a resumable
workflow.

### Context Intelligence complete

Features 008–009 are merged. Agents receive deterministic minimal context and
review impact is explainable through repository-owned metadata.

### Auditability complete

Features 010–012 are merged. Requirements, changes, evidence, findings, and
corrections form a verifiable trace backed by context-aware gate profiles.

### Adoption complete

Features 013–017 are merged. Small changes have a proportional safe lane, a single
diagnostic interface explains project health and next actions, the shipped workflow
actually performs and enforces the semantic review (not just the deterministic
gates), any external reviewer's findings — LLM, static analyzer, or human — feed the
structured handoff through a stable input contract, and the deterministic gate is
honestly named (`preflight`).

### 1.0 Readiness complete

Features 018–021 are merged. The internals are single-sourced behind documented
public contracts (018), the remaining state-handling and locking debt is retired
(019), the dependency footprint is minimal with git access behind an owned seam
(020), and every adopter-facing contract is frozen, tested, and documented (021).
With the real-usage criterion of the release strategy satisfied, `1.0.0-rc` is
cut; `1.0.0` follows per the milestone-based release policy.

### Lifecycle Coverage complete

Features 022–023 are merged. Every lifecycle command — converge, taskstoissues,
and the optional steps in both entry modes — has a defined, recorded SpecOps
story with fail-closed handling of unrecorded task-list mutation, and the
context map's minimal read set is consumed at implement time, not only at plan
and review.

### Review Integrity complete

Features 024–025 are merged. Test execution is consolidated at the review gate —
no redundant per-story runs, the terminal gate reuses the soft gate's result
(024, released `0.9.0`) — and the multi-round semantic review is sound: every
approval is anchored to a recorded full `baseline..HEAD` defect hunt, corrective
rounds are scoped to their delta, and a configurable round cap halts to a human
rather than looping unbounded (025, released `0.10.0`).

### Field Hardening complete

Features 026–027 are merged. This milestone was driven by **external adoption**
rather than internal audit — an adopter running `0.11.0` on a real multi-round
feature filed #69 and #71–#77 — so both features close gaps that only showed up
in use.

The ledger has a supported way to be corrected: a DONE task can be amended with
audited provenance instead of hand-editing the files the ledger exists to make
trustworthy, and the active feature can be repointed or renamed without
destroying its history (026, released `0.13.0`).

Multi-round review accumulates coverage instead of narrowing it. A corrective
round's delta is now a stated *priority* rather than a boundary: `record-scope`
also prints the full `baseline..HEAD` set with the remainder marked as not yet
re-verified, so a defect an earlier round missed can no longer be hidden from
later rounds by the tool. Approval fails closed on any product path no recorded
round has ever reached, and names it; a round is credited only with what can
still be verified (027, released `0.13.0`).

### Native Review complete

Feature 028 is merged. Like Field Hardening, it came from real use: in an adopter's
multi-round review the native code reviewer was only mentioned as a conditional
example, a subagent without Claude Code's Skill tool never ran `/code-review`, and
three rounds of verdicts carried no trace of the silent fallback.

`/specops-review` is now rendered per installed integration. Where the integration
has a native reviewer the agent can invoke itself against the round's range — today
Claude Code's `/code-review` through the Skill tool — invoking it is mandatory; a
delegated subagent must have the invocation mechanism, and a native review that did
not run is recorded as an advisory `native-review-not-run` finding. Integrations
without one say so plainly, and projects can override the reviewer or its effort per
integration in `specops.json`. The review process, ledger and approval gates are
unchanged (028, released `0.14.0`).

### Spec Kit Alignment complete

Feature 029 is merged. Like Field Hardening and Native Review, it came from outside
the internal audit: a compatibility review against Spec Kit 1.5.1 showed that both
shipped workflows failed the engine's own validation, that the review command id
did not match what the workflow engine dispatches, that the `none` and Gemini
integrations broke installation, and that SpecOps hooks carried their directives as
inline prompts with no command, invisible to `specify extension list`.

Both workflows now pass Spec Kit's validator, checked in CI against the real engine,
and `doctor` flags an invalid one. SpecOps is a real Spec Kit extension package:
every hook calls a registered `speckit.specops.*` command, installation and
lifecycle go through `specify extension` and `specify workflow`, `specops init` installs
that package instead of injecting prompt blocks, and 0.14.x installations migrate
losslessly. The ledger, gates and review process are
unchanged (029, released `0.15.0`; `0.15.1` replaced the per-stage commands with one
internal command, so users only type Spec Kit's own). SpecOps has been listed in Spec
Kit's community catalog since 2026-12-16.
