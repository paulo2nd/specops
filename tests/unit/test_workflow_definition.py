"""Structural validation of the shipped `specops` workflow definition (Feature 007).

Portable "unit test for the definition": parses the YAML and asserts the
complement-boundary contract (C1-C4, FR-002/026) without requiring Spec Kit to be
installed. tests/integration/test_speckit_real.py runs Spec Kit's own validator on it.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from specops import specifycli

WORKFLOW = (
    Path(__file__).resolve().parents[2]
    / "src" / "specops" / "templates" / "workflows" / "specops" / "workflow.yml"
)

# Spec Kit native step types — SpecOps introduces none (FR-002).
NATIVE_STEP_TYPES = {
    "command", "shell", "prompt", "gate", "if", "switch",
    "while", "do-while", "fan-out", "fan-in", "init",
}


def _load() -> dict:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _flatten(steps: list[dict]) -> list[dict]:
    out: list[dict] = []
    for step in steps:
        out.append(step)
        for key in ("then", "else", "steps"):
            nested = step.get(key)
            if isinstance(nested, list):
                out.extend(_flatten(nested))
    return out


def test_workflow_identity() -> None:
    wf = _load()["workflow"]
    assert wf["id"] == "specops"
    assert wf["version"] == "1.1.0"
    assert _load()["requires"]["speckit_version"] == f">={specifycli.MIN_VERSION}"


def test_gates_stop_or_continue_as_labelled() -> None:
    """Feature 029 FR-002: skipping an optional step never counts as a rejection."""
    gates = {
        s["id"]: (s["options"], s.get("on_reject"))
        for s in _flatten(_load()["steps"]) if s.get("type") == "gate"
    }
    optional = (["run", "skip"], "skip")
    assert gates == {
        "clarify-gate": optional, "checklist-gate": optional,
        "analyze-gate": optional, "converge-gate": optional,
        "readiness-gate": (["approve", "reject"], "abort"),
    }


def test_all_steps_are_native_types() -> None:
    """FR-002/SC-002: SpecOps composes only Spec Kit native step types."""
    for step in _flatten(_load()["steps"]):
        step_type = step.get("type", "command")  # type defaults to 'command'
        assert step_type in NATIVE_STEP_TYPES, f"{step['id']}: non-native type {step_type!r}"


def test_no_fan_out_or_fan_in() -> None:
    """FR-026: strictly sequential — no parallel multi-agent fan-out."""
    types = {s.get("type", "command") for s in _flatten(_load()["steps"])}
    assert "fan-out" not in types
    assert "fan-in" not in types


def test_readiness_gate_between_plan_and_tasks() -> None:
    """FR-004: a human gate sits between plan and tasks; tasks cannot precede it."""
    ids = [s["id"] for s in _load()["steps"]]
    steps_by_id = {s["id"]: s for s in _load()["steps"]}
    assert "readiness-gate" in ids
    gate = steps_by_id["readiness-gate"]
    assert gate["type"] == "gate"
    assert gate.get("on_reject") == "abort"
    assert ids.index("plan") < ids.index("readiness-gate") < ids.index("tasks")


def test_optional_steps_are_human_gated() -> None:
    """FR-006: each optional step has a preceding gate and a skip-recording shell step."""
    ids = [s["id"] for s in _load()["steps"]]
    for opt in ("clarify", "checklist", "analyze"):
        assert f"{opt}-gate" in ids
        assert f"{opt}-record" in ids
        assert ids.index(f"{opt}-gate") < ids.index(f"{opt}-record")


def test_record_steps_sit_adjacent_to_their_gates() -> None:
    """Feature 022 (dissolves the #50 workaround): `record-step` buffers pre-ledger,
    so each decision is recorded immediately after its gate — bookkeeping is no
    longer deferred past the tasks step."""
    ids = [s["id"] for s in _load()["steps"]]
    for opt in ("clarify", "checklist", "analyze"):
        assert ids.index(f"{opt}-record") == ids.index(f"{opt}-gate") + 1
    # clarify/checklist decisions now precede tasks (buffered until init-spec).
    for opt in ("clarify", "checklist"):
        assert ids.index(f"{opt}-record") < ids.index("tasks")


def test_no_duplicate_step_ids() -> None:
    ids = [s["id"] for s in _flatten(_load()["steps"])]
    assert len(ids) == len(set(ids))


# --- US3: corrective loop + terminal deterministic gate (FR-015..FR-019) -------

def test_corrective_loop_is_native_do_while_on_verdict() -> None:
    steps = {s["id"]: s for s in _load()["steps"]}
    loop = steps["corrective-loop"]
    assert loop["type"] == "do-while"
    assert "max_iterations" in loop  # native bound (FR-015)
    assert "REJECTED" in loop["condition"]  # loops while the review verdict is REJECTED
    body = [s["id"] for s in loop["steps"]]
    assert "implement" in body and "review-soft" in body


def test_in_loop_review_is_soft_terminal_gate_is_hard() -> None:
    """The in-loop gate must not abort the run (--soft, exit 0); the terminal
    gate must fail closed (hard `specops preflight`) — FR-019.

    Feature 017: the deterministic gate is invoked as `preflight` (renamed from
    `review`); the semantic `speckit.specops.review` command is a separate step (see
    test_semantic_review_is_composed_and_guarded_by_mechanical_pass)."""
    all_steps = {s["id"]: s for s in _flatten(_load()["steps"])}
    assert all_steps["review-soft"]["run"] == "specops preflight --json --soft"
    assert all_steps["terminal-gate"]["run"] == "specops preflight"  # no --soft → fails closed


def test_terminal_gate_between_loop_and_done() -> None:
    ids = [s["id"] for s in _load()["steps"]]
    assert ids.index("corrective-loop") < ids.index("terminal-gate") < ids.index("done")


# --- Feature 016: semantic review composed into the corrective loop -----------

def _loop() -> dict:
    return {s["id"]: s for s in _load()["steps"]}["corrective-loop"]


def _loop_body_ids() -> list[str]:
    """Direct child step ids of the corrective loop, in order."""
    return [s["id"] for s in _loop()["steps"]]


def test_semantic_review_is_composed_and_guarded_by_mechanical_pass() -> None:
    """FR-001/FR-002 (US1): the loop invokes the semantic `speckit.specops.review` command,
    wrapped in an `if` gated on the mechanical gate passing, positioned after the
    deterministic `review-soft` gate."""
    all_steps = {s["id"]: s for s in _flatten(_load()["steps"])}

    # The semantic review is the registered agent command, not a shell gate.
    review = all_steps["semantic-review"]
    assert review.get("command") == "speckit.specops.review"
    assert "type" not in review or review["type"] == "command"  # native command step

    # It lives inside a guard that only runs when the mechanical gate did NOT reject.
    guard = all_steps["semantic-review-round"]
    assert guard["type"] == "if"
    assert "semantic-review" in [s["id"] for s in guard["then"]]

    # Ordering (mechanical-first): review-soft precedes the semantic review round.
    body = _loop_body_ids()
    assert body.index("review-soft") < body.index("semantic-review-round")


def test_semantic_review_guard_is_exact_mechanical_pass() -> None:
    """FR-002 (US4): the guard runs the semantic review only when the mechanical
    verdict is not REJECTED — a mechanical reject skips the review that round."""
    guard = {s["id"]: s for s in _flatten(_load()["steps"])}["semantic-review-round"]
    assert guard["condition"] == "{{ steps.review-soft.output.data.verdict != 'REJECTED' }}"


def test_loop_condition_reacts_to_unverified_blocking() -> None:
    """FR-003/FR-008 (US2): the do-while condition re-iterates on a mechanical
    REJECTED OR any unverified blocking finding, read from the existing handoff
    report surface (`remaining_blocking`)."""
    loop = _loop()
    # Assert the exact disjunction — not two independent substring checks. This
    # catches a regression that flips `or` to `and` (which would only re-iterate
    # when a mechanical reject AND an unverified finding both hold, silently
    # dropping the findings-aware behavior on a mechanical-pass round).
    assert loop["condition"] == (
        "{{ steps.review-soft.output.data.verdict == 'REJECTED'"
        " or steps.handoff-report.output.data.remaining_blocking }}"
    )

    report = {s["id"]: s for s in _flatten(_load()["steps"])}["handoff-report"]
    assert report["run"] == "specops handoff report --json"
    assert report.get("output_format") == "json"
    # The findings signal is produced after the semantic review, still inside the loop.
    body = _loop_body_ids()
    assert body.index("semantic-review-round") < body.index("handoff-report")


def test_loop_bound_is_unchanged() -> None:
    """FR-010: composing the review does not remove/weaken the iteration bound."""
    assert _loop()["max_iterations"] == 3


def test_enforcement_is_not_gated_by_configuration() -> None:
    """FR-015 (US3): enforcement is always-on with auto-degrade — no config/inputs
    flag gates the semantic review or the loop condition. Degrade is by absence of
    findings only (empty `remaining_blocking`)."""
    loop = _loop()
    guard = {s["id"]: s for s in _flatten(_load()["steps"])}["semantic-review-round"]
    for expr in (loop["condition"], guard["condition"]):
        assert "inputs." not in expr
        assert "config" not in expr.lower()


# --- Feature 022: converge gate in the corrective round + contract comments ----

def test_corrective_round_offers_optional_converge(tmp_path: object) -> None:
    """FR-001a: the corrective round offers converge as a recorded optional step —
    gate → record (`record-step converge`) → conditional `speckit.converge`."""
    all_steps = {s["id"]: s for s in _flatten(_load()["steps"])}

    gate = all_steps["converge-gate"]
    assert gate["type"] == "gate"
    assert gate["options"] == ["run", "skip"]
    assert gate["on_reject"] == "skip"  # optional, never aborts

    # Sticky-run recording (review fix): 'run' records unconditionally, 'skip'
    # records only --if-absent so a later round's skip never overwrites a
    # recorded run (the task-list mutation already happened).
    record = all_steps["converge-record"]
    assert record["type"] == "if"
    assert record["condition"] == "{{ steps.converge-gate.output.choice == 'run' }}"
    assert all_steps["converge-record-run"]["run"] == (
        "specops status record-step converge --decision run"
    )
    assert all_steps["converge-record-skip"]["run"] == (
        "specops status record-step converge --decision skip --if-absent"
    )
    assert [s["id"] for s in record["then"]] == ["converge-record-run"]
    assert [s["id"] for s in record["else"]] == ["converge-record-skip"]

    run_if = all_steps["converge-run"]
    assert run_if["type"] == "if"
    assert run_if["condition"] == "{{ steps.converge-gate.output.choice == 'run' }}"
    nested = {s["id"]: s for s in run_if["then"]}
    assert nested["converge"].get("command") == "speckit.converge"

    # Placement: inside the corrective-round branch, after the corrective
    # transition opens the round — converge reconciles the task list before
    # the corrective implement pass.
    branch = {s["id"]: s for s in _flatten(_load()["steps"])}["corrective-round"]
    branch_ids = [s["id"] for s in branch["then"]]
    assert branch_ids.index("open-corrective-round") < branch_ids.index("converge-gate")
    assert branch_ids.index("converge-gate") < branch_ids.index("converge-record")
    assert branch_ids.index("converge-record") < branch_ids.index("converge-run")


def test_if_needed_asymmetry_documented_as_deliberate_contract() -> None:
    """FR-009: the workflow definition documents why IT uses `--if-needed`
    (idempotent engine re-runs) while the directives use bare fail-closed
    transitions with stop-and-ask."""
    text = WORKFLOW.read_text(encoding="utf-8").lower()
    assert "--if-needed" in text
    assert "deliberate" in text
    assert "stop-and-ask" in text or "stop and ask" in text


def test_lite_workflow_gains_no_recording_steps() -> None:
    """Spec Edge Cases: the lite lane has no clarify/checklist/analyze steps and
    is untouched by Feature 022 — no record-step, no converge."""
    lite = (
        WORKFLOW.parent.parent / "specops-lite" / "workflow.yml"
    ).read_text(encoding="utf-8")
    assert "record-step" not in lite
    assert "converge" not in lite
