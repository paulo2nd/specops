"""Unit tests for the extension module: states, refusals and rollback (Feature 029)."""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from specops import extension, specifycli
from tests.conftest import DIRECTIVES_DIR, FakeSpecify, register_extension, tree_digest

OLD_HOOK = {"extension": "specops", "enabled": True, "optional": False, "prompt": "directive"}


def _manifest(root: Path, data: dict) -> None:
    (root / ".specify" / "extensions.yml").write_text(yaml.safe_dump(data))


def _inject(root: Path) -> None:
    prompt = root / ".claude" / "skills" / "speckit-plan" / "SKILL.md"
    prompt.write_text("# plan\n\n<!-- SPECOPS:BEGIN plan v1 -->\nx\n<!-- SPECOPS:END plan -->\n")


# --- installation states (data-model §3) -------------------------------------


def test_state_absent(fake_speckit_repo: Path) -> None:
    assert extension.detect_state(fake_speckit_repo) == "absent"


def test_state_package(fake_speckit_repo: Path) -> None:
    register_extension(fake_speckit_repo)
    _manifest(fake_speckit_repo, {"hooks": {"before_plan": [
        {"extension": "specops", "command": "speckit.specops.step"},
    ]}})
    assert extension.detect_state(fake_speckit_repo) == "package"


@pytest.mark.parametrize("data", [
    {"hooks": {"before_plan": [OLD_HOOK]}},
    {"commands": [{"extension": "specops", "id": "specops-review"}]},
    {"specops": {"cli_compat": {"min_cli_version": "0.3.0"}}},
])
def test_state_native_is_any_entry_0_14_wrote(fake_speckit_repo: Path, data: dict) -> None:
    _manifest(fake_speckit_repo, data)
    assert extension.detect_state(fake_speckit_repo) == "native"


def test_state_ignores_foreign_hooks(fake_speckit_repo: Path) -> None:
    _manifest(fake_speckit_repo, {"hooks": {"before_plan": [{**OLD_HOOK, "extension": "git"}]}})
    assert extension.detect_state(fake_speckit_repo) == "absent"


def test_state_names_every_layer(fake_speckit_repo: Path) -> None:
    _inject(fake_speckit_repo)
    assert extension.detect_state(fake_speckit_repo) == "legacy"
    _manifest(fake_speckit_repo, {"hooks": {"before_plan": [OLD_HOOK]}})
    assert extension.detect_state(fake_speckit_repo) == "native+legacy"
    register_extension(fake_speckit_repo)
    assert extension.detect_state(fake_speckit_repo) == "package+native+legacy"


def test_a_missing_prompt_does_not_hide_the_blocks_in_the_others(
    fake_speckit_repo: Path,
) -> None:
    """Otherwise `init` would install the package next to them."""
    _inject(fake_speckit_repo)
    (fake_speckit_repo / ".claude" / "skills" / "speckit-implement" / "SKILL.md").unlink()
    assert extension.detect_state(fake_speckit_repo) == "legacy"


def test_malformed_manifest_is_a_clean_error(fake_speckit_repo: Path) -> None:
    (fake_speckit_repo / ".specify" / "extensions.yml").write_text("hooks: [unbalanced\n")
    with pytest.raises(extension.ExtensionError):
        extension.detect_state(fake_speckit_repo)


# --- refusals happen before any `specify` call --------------------------------


@pytest.mark.parametrize("action", ["install", "update", "disable", "enable", "remove"])
def test_old_layout_is_refused_and_points_to_migrate(
    fake_speckit_repo: Path, monkeypatch: pytest.MonkeyPatch, action: str
) -> None:
    fake = FakeSpecify()
    monkeypatch.setattr(specifycli, "run", fake)
    monkeypatch.setattr(specifycli, "unmet_speckit_cli", lambda: None)
    _manifest(fake_speckit_repo, {"hooks": {"before_plan": [OLD_HOOK]}})
    before = tree_digest(fake_speckit_repo)
    with pytest.raises(extension.ExtensionError, match="specops extension migrate"):
        getattr(extension, action)(fake_speckit_repo)
    assert fake.calls == []
    assert tree_digest(fake_speckit_repo) == before


@pytest.mark.parametrize("on_package", [False, True])
def test_unmet_requirement_is_refused_before_any_change(
    fake_speckit_repo: Path, monkeypatch: pytest.MonkeyPatch, on_package: bool
) -> None:
    monkeypatch.setattr(specifycli, "find", lambda: None)
    if on_package:
        register_extension(fake_speckit_repo)
    before = tree_digest(fake_speckit_repo)
    with pytest.raises(extension.ExtensionError) as exc:
        extension.install(fake_speckit_repo)
    assert "Nothing was changed" in exc.value.message
    assert ("speckit-specops<0.15" in exc.value.message) is not on_package
    assert tree_digest(fake_speckit_repo) == before


# --- the `specify` calls, and rollback when one of them fails ------------------


@pytest.mark.speckit
def test_install_call_order(speckit_repo: Path, flaky_specify: FakeSpecify) -> None:
    result = extension.install(speckit_repo)
    calls = flaky_specify.calls
    assert calls[0][:3] == ("extension", "add", "--dev")
    used = [c[2] for c in calls if c[:2] == ("integration", "use")]
    assert used[-1] == "claude"  # the original default is active again
    assert sorted(used) == sorted([*result.covered, *result.skipped])
    assert calls[-2:] == [
        ("workflow", "add", "--dev", f".specify/extensions/specops/workflows/{w}")
        for w in ("specops", "specops-lite")
    ]


@pytest.mark.speckit
def test_install_rolls_back_whichever_call_fails(
    speckit_repo: Path, flaky_specify: FakeSpecify
) -> None:
    """SC-006: a failure at any step leaves the project exactly as it was."""
    before = tree_digest(speckit_repo)
    extension.transaction(speckit_repo, lambda: None)
    for step in range(20):
        flaky_specify.calls.clear()
        flaky_specify.fail_at = step
        try:
            extension.install(speckit_repo)
        except specifycli.SpecifyError:
            assert tree_digest(speckit_repo) == before, f"after failing call {step}"
        else:
            break
    assert step >= 5  # add, claude, gemini and two workflows at the very least
    assert extension.detect_state(speckit_repo) == "package"


@pytest.mark.speckit
def test_interrupted_install_rolls_back(
    speckit_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = tree_digest(speckit_repo)

    def interrupted(root: Path) -> None:
        raise KeyboardInterrupt

    monkeypatch.setattr(extension.config, "create_or_merge", interrupted)
    with pytest.raises(KeyboardInterrupt):
        extension.install(speckit_repo)
    assert tree_digest(speckit_repo) == before



def _directives_mentioning_amendment() -> list[Path]:

    return [
        p for p in sorted(DIRECTIVES_DIR.glob("*.md"))
        if "amend-task" in p.read_text(encoding="utf-8")
    ]


def test_at_least_one_directive_teaches_amendment() -> None:
    """The failure that produced #74 is an agent recovering from a dead session, so
    the directives are where the knowledge has to land."""
    assert _directives_mentioning_amendment()


def test_every_directive_mentioning_amendment_states_the_restriction() -> None:
    """FR-025/SC-010: an agent that can amend freely can also amend away its own bad
    closes — the laundering this feature refuses. The restriction must be *stated*,
    not merely implied by omission."""
    for path in _directives_mentioning_amendment():
        text = path.read_text(encoding="utf-8").lower()
        assert "recovery move" in text, path.name
        assert "previous session" in text, path.name
        assert "current run" in text, path.name


def test_directives_do_not_promise_mechanical_enforcement() -> None:
    """FR-026: SpecOps has no notion of which session closed a task. A directive that
    implied otherwise would set the agent up to trust a refusal that never comes."""
    for path in _directives_mentioning_amendment():
        text = path.read_text(encoding="utf-8").lower()
        assert "will not refuse you" in text or "cannot tell" in text, path.name
