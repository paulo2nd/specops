"""Feature 013: the lightweight-lane recognition directive (FR-023, Principle IV).

Verifies the directive is delivered as the command an optional `before_specify` hook
names, and that its content encodes the required behavior (recognize → propose, never
auto-classify; degrade to a no-op without SpecOps).
"""
from __future__ import annotations

from tests.conftest import directive_path, hook_command

LITE_MD = directive_path("lite")


# --- delivery: a registered command named by the hook -----------------------

def test_hook_invokes_lite_before_specify() -> None:
    hook, text = hook_command("before_specify")
    assert hook["command"] == "speckit.specops.lite"
    assert hook["optional"] is True  # a proposal, never mandatory
    assert "lightweight" in text.lower()


def test_directive_content_encodes_required_behavior() -> None:
    text = LITE_MD.read_text(encoding="utf-8").lower()
    assert "propose" in text                     # B-2: propose, don't auto-enter
    assert "auto-classify" in text or "auto-enter" in text  # B-2 negative
    assert "specops lane" in text                # B-3: agent drives the CLI
    assert "not initialized" in text             # D-1: degrade to no-op
