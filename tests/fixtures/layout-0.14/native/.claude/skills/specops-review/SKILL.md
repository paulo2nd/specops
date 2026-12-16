---
description: SpecOps semantic review — deterministic gate audit plus a mandatory code review of the effective diff
---

## /specops-review

Token-optimized review command for SpecOps. It has two jobs, in strict order:

1. **Audit the SpecOps flow** — the deterministic gates (Step 2) prove the pipeline is clean.
2. **Code-review the generated code** — the surgical diff review (Step 3) hunts real defects in the code produced during IMPLEMENT. This is a genuine code review, not a checklist audit; the gates never substitute for it.

Follow the steps below in order — reject as early as possible to avoid reading unnecessary code, but once the gates pass, never skip or shorten the code review.

### Step 1 — Load Skills

Check `skills_dir` (from `specops.json`). If the directory contains skill files, load them before proceeding. If it is empty or missing, continue — skills are optional.

### Step 2 — Deterministic Gates

Run `specops preflight`.

- Exit code ≠ 0 → **REJECTED**. Report the command's output. Stop here. Do not read any code.
- Exit code 0 → all gates passed (reconcile, the selected gate-profile suite, working tree, drift). The profile suite (Feature 012) replaces the fixed lint/test gates: with no `.specify/specops/gate-profiles.yaml` it is the default `lint`/`test` profile. Each profile gate carries a disposition (`required`|`optional`|`skipped`|`cached`|`failed`|`unavailable`) — a required failure/unavailability blocks, an optional one does not. If the report shows any gate as `SKIPPED`, remember it for the revision report (Step 4). Continue.

The **drift gate** (Feature 010) blocks the review when the effective diff contains any
`unexplained` path — one that is neither declared in `plan.md` nor recorded as a
`discovered-and-acknowledged` path (`specops trace acknowledge`). Paths that are planned
or acknowledged pass. SpecOps/Speckit-managed artifacts (`specs/**`, `.specify/**`,
`specops.json`) are excluded — they are methodology state, not product drift.

### Step 2a — Context Drift & Impact (Feature 009)

If a context map exists (`.specify/specops/context-map.yaml`):

- The `specops preflight` output appends a non-blocking `[warning] context-map drift: …`
  line (after the gate report) when the map digest changed since planning. This never
  rejects the review on its own — note it in the revision report (Step 4) so the
  change is visible.
- Run `specops context impact` to see the contexts affected by the effective diff
  (directly-owned plus their reverse dependents). Use it to scope the diff review in
  Step 3: every expanded context is attributable to an `ownership`/`dependency` edge —
  do not widen the read beyond what the map explains.

When no map is present, skip this step (supported no-op).

### Step 3 — Surgical Diff Review

This step **is a code review**. A passing gate suite says nothing about whether the implemented code is correct — finding defects in it is your job here.

**Scope this round with `specops handoff record-scope`.** Run it now (the gates have passed). It records the round's reviewed scope in the ledger — git-derived, never hand-picked — and prints the exact files to read. Do **not** improvise the scope from the gate output or from a `git diff` against the previous round.

- On the **anchor round** (the first round to reach this step) it prints the **full** `baseline..HEAD` effective diff — review all of it. Every feature MUST receive one complete anchor hunt; approval fails closed (`Cannot enter DONE: the review did not cover the whole feature`) until the recorded scopes cover `baseline..HEAD`.
- On a **corrective round** it prints two sets. The **priority set** — `prev_to..HEAD` (the change since the last review) plus the files of any still-open findings — is where the defects are most likely to be: review those in **full file context**, not just the diff hunk, to catch a regression a fix introduces, and verify each `FIXED` finding (Step 4). The rest of the baseline set is printed under **not yet re-verified this round**: it was read by an earlier round, by a reviewer whose context you do not have, and nothing has re-checked it since.
- **The narrowing is a recommendation, not a boundary.** A defect an earlier round missed does not go away because the tool stopped printing the file. If your context budget will not stretch to the whole baseline set, that is a legitimate call — but it is **yours to make and to record**, not the tool's to make silently. State in the review which part of the not-yet-re-verified set you did not read and why, so the next round and the approver can see it.

Read exactly the files it lists. Do not review anything outside them.

**3a — Code review of the diff (mandatory).** Review the changed code for genuine defects:

- Correctness bugs: logic errors, inverted/missing conditions, off-by-one, wrong API usage.
- Unhandled edge cases and error paths (empty input, missing files, failure modes, concurrency).
- Regressions: behavior the diff silently changes beyond its stated intent.
- Security defects introduced by the change (injection, path traversal, unsafe deserialization, secrets).
- Tests that assert the wrong thing, cannot fail, or leave new behavior uncovered.

**Native code review (mandatory).** This integration's native reviewer is `/code-review`. Invoke it through the Skill tool before your own pass: `Skill(skill: "code-review", args: "high <from>...<head>")`, where `<from>..<head>` is the `reviewed_range` printed by `specops handoff record-scope` (write it with three dots). Always pass the level explicitly (with no level, `/code-review` reuses the last level the user typed), and never pass `ultra`, `--fix`, `--comment` or `--post`. Wait for its report before continuing.

**Run it from the main session, not from a delegated subagent.** A subagent may lack the Skill tool; even with it, the native reviewer can run in the background and report only after the subagent has returned, so its findings never reach the verdict. If you are a delegated subagent, do not invoke it: record it as **native review not run** (reason: `delegated subagent`) and say in your report that the main session must run it over the round's `reviewed_range`. Never substitute a manual pass silently.

Carry every confirmed finding into Step 4 as a structured finding: record defects that gate approval individually with `specops handoff finding add --severity blocking …`; JSON/SARIF output may be bulk-imported with `specops handoff finding import-json` / `import-sarif` (imported findings are always advisory). The native reviewer complements your own review pass — it never replaces it, and it never records the verdict.

If the native reviewer did not run — the invocation mechanism was unavailable, you are a delegated subagent, the invocation was refused or blocked, the tool errored, or you skipped it deliberately — record it and continue with your own review:

```
specops handoff finding add --severity advisory --rule "native-review-not-run" \
  --file . --action "Native review not run: /code-review (<reason>)"
```

**Close earlier gaps.** On a corrective round, if an earlier round's `native-review-not-run` finding is still open, also run the native reviewer over that round's range (the **Range:** line of its `revisions/revision-<N>.md`), not only over this round's `reviewed_range`. Dismiss that finding only once a native review has covered its range, citing the range in `--reason` — never as belonging to a superseded round.

**3b — Conformance review.** Review the same diff against:
- The spec Success Criteria and acceptance conditions.
- The plan's declared architecture and path declarations.
- The contexts reported by `specops context impact` (Step 2a) when a map is present.
- The Constitution's Core Principles (correctness, not style).

A defect from 3a gates approval exactly like a spec violation from 3b — record both as structured findings with the appropriate severity.

### Step 4 — Record Structured Findings (Feature 011)

Findings are **first-class ledger state**, not free-form prose. For each non-conformity, record a structured finding:

```
specops handoff finding add \
  --severity <blocking|advisory> --rule "<rule violated>" \
  --file <path> --line <n> --action "<short corrective action>" \
  --expected-evidence "<what evidence will close it>" --closure "<closure criteria>"
```

- `blocking` findings gate approval; `advisory` findings are recorded but never block. `--expected-evidence`/`--closure` are required for `blocking`.
- Each finding gets a stable id `R<round>-F<NN>`. Record the paths the correction is expected to touch with `specops handoff authorize --path <p> [--path <p> …]` (the only arguments are repeatable `--path` flags).

If the gate report showed any `SKIPPED` gate, record each as an **advisory** finding so a gate that never ran is visible in the verdict, not silently approved:

```
specops handoff finding add --severity advisory --rule "skipped-gate" \
  --file . --action "Skipped gate: <name> (<reason>)"
```

Render the human-readable revision report — a deterministic projection of the structured state: a verdict/round/role/range header, findings grouped by severity with id/state/rule/action/evidence, and the remaining-blocking set, followed by the 010-compatible `[File]:[Line] - [action]` flat lines as a trailing appendix (the only part `handoff import` re-parses):

```
specops handoff render --round X    # writes revisions/revision-X.md
```

**Corrective round (re-review):** for each finding the implementer marked `FIXED`, verify it once its evidence is present:

```
specops handoff finding verify <R…-F…>
```

If a finding turns out to be a false positive (nothing to fix) or belongs to a superseded round, withdraw it instead of forcing a fix — it stops gating approval:

```
specops handoff finding dismiss <R…-F…> --reason "<why it is withdrawn>"
```

Set the review decision:
- Any **blocking** finding not yet `VERIFIED` → **REJECTED**
- Every blocking finding `VERIFIED` (advisory may remain open) → **APPROVED**

Execute the outcome. Both verdicts are recorded **from `REVIEW`**, and a corrective
round starts in `IMPLEMENT` — so re-enter the phase first (a no-op when already there):

```
specops status transition-phase REVIEW --if-needed
```

- APPROVED → `specops handoff close` then `specops status transition-phase DONE -r APPROVED`
- REJECTED → `specops status transition-phase IMPLEMENT -r REJECTED`

Without the prelude, a round that follows any earlier REJECTED round fails on the
final write (`Invalid transition: IMPLEMENT → DONE`) — the verdict is correct, the
phase simply is not where the state machine expects it (#77).

`specops status transition-phase DONE` fails closed while any blocking finding is unverified — approval cannot bypass the corrective handoff. A repository with no structured findings (legacy) degrades to the prior cycle-result gate.

**Round cap (Feature 025).** If rejecting a round would exceed the configured `review_round_cap` (`specops.json`, default 10), `transition-phase IMPLEMENT -r REJECTED` halts and asks a human instead of opening another round: it records the rejection and a `review_halt` marker, then exits non-zero. This is a stop, not a verdict — resume by raising `review_round_cap`, approving if coverage is complete, or rebaselining. Do not work around it silently.

### Active Learning

If the review reveals recurring failures or knowledge gaps that a skill could prevent, record the suggestion as an **advisory** finding (it never blocks approval):
```
specops handoff finding add --severity advisory --rule "skill-suggestion" \
  --file <path> --line <n> \
  --action "Suggest: create skill '<name>' covering <topic> to prevent recurrence"
```
Do not create the skill yourself — the advisory finding records the suggestion for the human to act on.
