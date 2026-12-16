"""Feature 023: the implement directive's Context Read Set section (Principle IV).

Verifies the directive is delivered as the command the `before_implement` hook names, and
that its content encodes the contract C1-C7 of
specs/023-context-readset-implement/contracts/implement-directive.md:
resolve the IMPLEMENT-phase read set at session start and scope reads to it,
guidance-not-gate with discoveries routed through the existing Feature 010 flow,
and safe degradation (no map / no match -> no-op; any non-zero exit -> proceed
unscoped).
"""
from __future__ import annotations

import re

from tests.conftest import directive_path, hook_command

IMPLEMENT_MD = directive_path("implement")

SECTION_HEADING = "### Context Read Set (Feature 023)"

# The only CLI surfaces the section may name (contract C7): existing, frozen
# ones, matched exactly — a prefix, extension, or unknown flag must fail.
ALLOWED_COMMANDS = {"specops context resolve", "specops trace acknowledge"}
ALLOWED_FLAGS = {"--id", "--phase", "--json"}


def _directive_text() -> str:
    return IMPLEMENT_MD.read_text(encoding="utf-8")


def _readset_section() -> str:
    """The Context Read Set section body (heading to the next ### heading),
    whitespace-normalized: content must not depend on markdown hard-wrapping."""
    text = _directive_text()
    assert SECTION_HEADING in text, f"missing section heading {SECTION_HEADING!r}"
    start = text.index(SECTION_HEADING)
    nxt = text.find("### ", start + len(SECTION_HEADING))
    raw = text[start:] if nxt == -1 else text[start:nxt]
    return " ".join(raw.split())


# --- delivery: the command the before_implement hook names ------------------


def test_hook_command_carries_implement_readset_section() -> None:
    hook, text = hook_command("before_implement")
    assert hook["command"] == "speckit.specops.implement"
    assert hook["optional"] is False
    assert SECTION_HEADING in text


def test_rules_for_doing_the_work_arrive_before_it() -> None:
    """Feature 029 FR-013: after the last task they could no longer be followed."""
    _, before = hook_command("before_implement")
    for rule in ("specops status start-task", "specops status complete-task",
                 "specops status transition-phase IMPLEMENT", "specops reconcile",
                 "Stop-and-Ask Gates"):
        assert rule in before, rule
    assert "transition-phase REVIEW" not in before

    hook, after = hook_command("after_implement")
    assert hook["command"] == "speckit.specops.implement-done"
    assert hook["optional"] is False
    assert "specops status transition-phase REVIEW" in after
    assert "speckit.specops.review" in after
    assert "start-task" not in after


# --- content: US1 — resolve at session start and scope reads (C1/C2/C3) -----


def test_directive_resolves_implement_readset_at_session_start() -> None:
    section = _readset_section()
    # C1: before the first task, one resolve per declared context id from
    # plan.md — with --json, since the package is only in the JSON envelope.
    assert "before the first task" in section
    assert "**SpecOps-Contexts**" in section
    assert "specops context resolve --id" in section
    assert "--phase implement --json" in section


def test_directive_uses_lowercase_implement_phase_flag() -> None:
    # C2: the literal flag value is the map's lowercase phase key; the uppercase
    # ledger phase name would be a usage error (exit 2).
    text = _directive_text()
    assert "--phase implement" in text
    assert "--phase IMPLEMENT" not in text


def test_directive_scopes_reads_to_union_of_packages() -> None:
    # C3: scope the session's reads to the union of the resolved packages
    # (read_set + expanded_read_set); reading less is always fine.
    section = _readset_section()
    assert "union" in section
    assert "read_set" in section and "expanded_read_set" in section
    assert "Reading less" in section or "reading less" in section


def test_directive_readset_names_no_new_surfaces() -> None:
    # C7: only existing frozen surfaces are named — no new command, flag, or
    # record. Commands are matched exactly (an extension like
    # `trace acknowledge-read` must fail), and every --flag in the section must
    # be a known flag of the allowed commands.
    section = _readset_section()
    for span in re.findall(r"`(specops[^`]*)`", section):
        cmd_tokens = ["specops"]
        for tok in span.split()[1:]:
            if tok.startswith("-") or tok.startswith("<"):
                break
            cmd_tokens.append(tok)
        assert " ".join(cmd_tokens) in ALLOWED_COMMANDS, f"unexpected surface: {span!r}"
    for flag in set(re.findall(r"--[a-z][a-z-]*", section)):
        assert flag in ALLOWED_FLAGS, f"unexpected flag: {flag!r}"
    assert "start-task" not in section  # surfacing declined (research R3)


# --- content: US2 — guidance plus record, never a gate (C4/C5) --------------


def test_directive_readset_is_never_a_gate() -> None:
    # C4: an out-of-set read is permitted, blocks nothing, and needs no
    # acknowledgement by itself.
    section = _readset_section().lower()
    assert "never a gate" in section
    assert "guidance" in section
    assert "no acknowledgement" in section


def test_directive_routes_discoveries_to_existing_acknowledge_flow() -> None:
    # C5: a discovery that leads to a *changed* undeclared path follows the
    # existing Feature 010 flow — cross-reference, not restatement.
    section = _readset_section()
    assert "Discovered Paths (Feature 010)" in section
    assert "specops trace acknowledge" in section
    # Cross-reference, not restatement: the acknowledge command's flags live in
    # the Feature 010 section only.
    assert "--reason" not in section
    # No new acknowledgement type for reads is invented.
    assert "read acknowledgement" not in section.lower()


# --- content: US3 — degradation (C6, Rule 5) --------------------------------


def test_directive_degrades_when_no_map_present() -> None:
    # C6: "no map present" (exit 0) -> the step is a supported no-op.
    section = _readset_section().lower()
    assert "no map present" in section
    assert "no-op" in section


def test_directive_degrades_no_matching_context_contributes_no_package() -> None:
    # C6 (review fix F3): a declared id with no matching context (also exit 0 —
    # e.g. the map was edited after plan time) contributes no package; the
    # agent reads normally for that scope instead of silently dropping context.
    section = _readset_section().lower()
    assert "no matching context" in section
    assert "contributes no package" in section


def test_directive_degrades_on_any_nonzero_exit_never_halts() -> None:
    # C6: any non-zero exit of the resolution step -> proceed without read-set
    # scoping; never halt. (Covers the invalid-map exit 1, frozen contract.)
    section = _readset_section().lower()
    assert "non-zero exit" in section
    assert "without read-set scoping" in section
    assert "never halt" in section
