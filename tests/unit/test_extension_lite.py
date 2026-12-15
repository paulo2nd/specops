"""Feature 013: structural checks of the `specops-lite` workflow.

The definition is composed of native step types only, with a stop/promote-only
stop-and-ask and no semantic review cycle. Its registration is covered against the real
Spec Kit in tests/integration/.
"""
from __future__ import annotations

from pathlib import Path

import yaml

from specops import specifycli

LITE = (
    Path(__file__).resolve().parents[2]
    / "src" / "specops" / "templates" / "workflows" / "specops-lite" / "workflow.yml"
)
NATIVE_STEP_TYPES = {
    "command", "shell", "prompt", "gate", "if", "switch",
    "while", "do-while", "fan-out", "fan-in", "init",
}


def _flatten(steps: list[dict]) -> list[dict]:
    out: list[dict] = []
    for step in steps:
        out.append(step)
        for key in ("then", "else", "steps"):
            nested = step.get(key)
            if isinstance(nested, list):
                out.extend(_flatten(nested))
    return out


# --- structural validation of the lite definition --------------------------

def test_lite_workflow_identity() -> None:
    wf = yaml.safe_load(LITE.read_text())["workflow"]
    assert wf["id"] == "specops-lite"


def test_lite_all_steps_native() -> None:
    steps = _flatten(yaml.safe_load(LITE.read_text())["steps"])
    for step in steps:
        assert step.get("type", "command") in NATIVE_STEP_TYPES, step["id"]


def test_lite_stop_and_ask_is_halt_or_promote_only() -> None:
    """G-1/FR-008: the stop-and-ask gate exposes exactly stop|promote (no bypass)."""
    steps = _flatten(yaml.safe_load(LITE.read_text())["steps"])
    gate = next(s for s in steps if s["id"] == "halt-or-promote")
    assert gate["options"] == ["abort", "promote"]


def test_lite_gates_stop_or_continue_as_labelled() -> None:
    """Feature 029 FR-002/FR-003: Spec Kit only ends a run on an option named `reject` or
    `abort`; every other answer reaches the next steps."""
    definition = yaml.safe_load(LITE.read_text())
    gates = {
        s["id"]: (s["options"], s.get("on_reject"))
        for s in _flatten(definition["steps"]) if s.get("type") == "gate"
    }
    assert gates == {
        "eligibility-gate": (["confirm", "abort"], "abort"),
        "attest-root-cause": (["clear", "flag"], "skip"),
        "attest-public-contract": (["clear", "flag"], "skip"),
        "halt-or-promote": (["abort", "promote"], "abort"),
    }
    assert "'halt'" not in LITE.read_text()  # no step waits for an answer that cannot come
    assert definition["requires"]["speckit_version"] == f">={specifycli.MIN_VERSION}"


def test_lite_has_no_semantic_review_cycle() -> None:
    """G-3/FR-010: the lane opens no review cycle (no review command step)."""
    steps = _flatten(yaml.safe_load(LITE.read_text())["steps"])
    assert all("review" not in s.get("command", "") for s in steps)


def test_no_lane_surface_names_a_gate_review() -> None:
    """FR-021 vocabulary guard (L1): the deterministic gate is `preflight`; the lite
    workflow's `specops lane *` shell steps never invoke a gate named `review`."""
    steps = _flatten(yaml.safe_load(LITE.read_text())["steps"])
    for s in steps:
        run = s.get("run", "")
        assert "specops review" not in run
        assert "lane review" not in run
    # And the CLI exposes no `lane review` command.
    from specops import cli
    lane_cmds = {c.name for c in cli.lane_app.registered_commands}
    assert "review" not in lane_cmds
