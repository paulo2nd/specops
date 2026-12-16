"""The extension lifecycle against the real Spec Kit (Feature 029, US5)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

from specops import config, extension, package, specifycli
from tests.conftest import cli, make_v1_ledger, tree_digest

pytestmark = pytest.mark.speckit


@pytest.fixture()
def installed(speckit_repo: Path) -> Path:
    extension.install(speckit_repo)
    return speckit_repo


def _hooks_enabled(root: Path) -> set[bool]:
    data = yaml.safe_load((root / ".specify" / "extensions.yml").read_text(encoding="utf-8"))
    return {
        e["enabled"] for entries in data["hooks"].values() for e in entries
        if e["extension"] == "specops"
    }


def _specops_command_files(root: Path) -> list[str]:
    return [
        p for p in tree_digest(root)
        if "specops" in p and not p.startswith(".specify/") and p != "specops.json"
    ]


# --- update -------------------------------------------------------------------


def test_update_without_changes_touches_nothing(installed: Path) -> None:
    before = tree_digest(installed)
    assert extension.update(installed) == "unchanged"
    assert tree_digest(installed) == before


def test_update_applies_a_new_package(
    installed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    original = package.step_text
    monkeypatch.setattr(package, "step_text", lambda point: f"{original(point)}\nNEW RULE\n")
    assert extension.update(installed) == "updated"
    rules = extension.package_dir(installed) / "steps" / "before_plan.md"
    assert "NEW RULE" in rules.read_text(encoding="utf-8")


def test_update_removes_the_per_stage_commands_of_0_15_0(
    speckit_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """0.15.0 had one command per stage, in every integration."""
    with monkeypatch.context() as m:
        old = {f"speckit.specops.{s}": "stage" for s in ("plan", "tasks", "implement-done")}
        m.setattr(package, "COMMANDS", {**package.COMMANDS, **old})
        extension.install(speckit_repo)
    assert len(_specops_command_files(speckit_repo)) == 10
    assert extension.update(speckit_repo) == "updated"
    assert len(_specops_command_files(speckit_repo)) == 4


def test_update_follows_native_review_settings(installed: Path) -> None:
    cfg = json.loads(config.config_path(installed).read_text())
    config.config_path(installed).write_text(
        json.dumps({**cfg, "native_review": {"claude": {"effort": "max"}}})
    )
    assert extension.update(installed) == "updated"
    skill = installed / ".claude" / "skills" / "speckit-specops-review" / "SKILL.md"
    assert 'args: "max ' in skill.read_text(encoding="utf-8")


def test_native_review_script_keeps_its_path(installed: Path) -> None:
    """Spec Kit rewrites `scripts/…` in a command as if it belonged to the package."""
    command = "scripts/review.sh ./templates/r ../../memory/m workflows/w"
    config.config_path(installed).write_text(
        json.dumps({"native_review": {a: {"command": command} for a in ("claude", "gemini")}})
    )
    extension.update(installed)
    for path in (
        installed / ".claude" / "skills" / "speckit-specops-review" / "SKILL.md",
        installed / ".gemini" / "commands" / "speckit.specops.review.toml",
    ):
        text = path.read_text(encoding="utf-8")
        assert "`././scripts/review.sh ././templates/r ../.././memory/m ././workflows/w`" in text


def test_invalid_native_review_refuses_and_changes_nothing(installed: Path) -> None:
    config.config_path(installed).write_text(
        json.dumps({"native_review": {"claude": {"effort": "ultra"}}})
    )
    before = tree_digest(installed)
    with pytest.raises(config.ConfigError):
        extension.update(installed)
    assert tree_digest(installed) == before


def test_update_keeps_a_disabled_installation_disabled(
    installed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    extension.disable(installed)
    assert extension.update(installed) == "unchanged"
    original = package.step_text
    monkeypatch.setattr(package, "step_text", lambda point: f"{original(point)}\nNEW RULE\n")
    assert extension.update(installed) == "updated"
    assert (extension.registration(installed) or {})["enabled"] is False
    assert _hooks_enabled(installed) == {False}


def test_update_adds_an_integration_installed_later(installed: Path) -> None:
    specifycli.run(installed, "integration", "install", "codex")
    assert extension.uncovered_integrations(installed) == ["codex"]
    assert extension.update(installed) == "updated"
    assert extension.uncovered_integrations(installed) == []


# --- disable / enable -----------------------------------------------------------


def test_disable_then_enable(installed: Path) -> None:
    ledger_dir = installed / "specs" / "001-demo"
    make_v1_ledger(ledger_dir, feature="001-demo")
    kept = [config.config_path(installed), ledger_dir / "status.yaml"]
    before = [p.read_bytes() for p in kept]

    assert extension.disable(installed) == "disabled"
    assert "Disabled" in specifycli.run(installed, "extension", "list")
    assert _hooks_enabled(installed) == {False}
    assert extension.disable(installed) == "unchanged"

    assert extension.enable(installed) == "enabled"
    assert _hooks_enabled(installed) == {True}
    assert extension.enable(installed) == "unchanged"
    assert [p.read_bytes() for p in kept] == before


def test_install_enables_a_disabled_installation(installed: Path) -> None:
    extension.disable(installed)
    assert extension.install(installed).status == "updated"
    assert (extension.registration(installed) or {})["enabled"] is True


# --- remove -----------------------------------------------------------------------


def test_remove_leaves_no_command_or_workflow_and_keeps_data(installed: Path) -> None:
    ledger_dir = installed / "specs" / "001-demo"
    make_v1_ledger(ledger_dir, feature="001-demo")
    assert _specops_command_files(installed)

    assert extension.remove(installed) == "removed"
    assert extension.detect_state(installed) == "absent"
    assert _specops_command_files(installed) == []
    assert extension.registered_workflows(installed) == []
    assert not extension.workflow_file(installed, "specops").exists()
    assert config.config_path(installed).is_file()
    assert (ledger_dir / "status.yaml").is_file()
    assert extension.remove(installed) == "unchanged"

    assert extension.remove(installed, purge=True) == "purged"
    assert not config.config_path(installed).exists()
    assert not (ledger_dir / "status.yaml").exists()


@pytest.mark.parametrize("action", ["update", "enable"])
def test_nothing_to_act_on_points_to_init(speckit_repo: Path, action: str) -> None:
    with pytest.raises(extension.ExtensionError, match="specops init"):
        getattr(extension, action)(speckit_repo)


@pytest.mark.parametrize("action", ["disable", "remove"])
def test_nothing_to_turn_off_is_unchanged(speckit_repo: Path, action: str) -> None:
    assert getattr(extension, action)(speckit_repo) == "unchanged"


def test_removal_through_speckit_is_seen_as_absent(installed: Path) -> None:
    specifycli.run(installed, "extension", "remove", "specops", "--force")
    assert extension.detect_state(installed) == "absent"
    assert extension.install(installed).status == "created"


def test_failed_removal_rolls_back(
    installed: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    before = tree_digest(installed)
    real = specifycli.run

    def fail_on_extension(root: Path, *args: str) -> str:
        if args[0] == "extension":
            raise specifycli.SpecifyError("injected")
        return real(root, *args)

    monkeypatch.setattr(specifycli, "run", fail_on_extension)
    with pytest.raises(specifycli.SpecifyError):
        extension.remove(installed)
    assert tree_digest(installed) == before


def test_cli_lifecycle(speckit_repo: Path) -> None:
    for command, line in [
        ("install", "extension install: created"), ("update", "extension update: unchanged"),
        ("status", "installation: package"), ("disable", "extension disable: disabled"),
        ("enable", "extension enable: enabled"), ("remove", "extension remove: removed"),
        ("status", "installation: absent"),
    ]:
        result = cli(speckit_repo, "extension", command)
        assert result.returncode == 0, result.stderr
        assert line in result.stdout


def test_doctor_finds_nothing_wrong_after_installing(installed: Path) -> None:
    """Also validates the installed workflows with the Spec Kit under test."""
    report = json.loads(cli(installed, "doctor", "--json").stdout)
    for domain in report["domains"]:
        if domain["domain"] in ("environment", "cli_extension", "legacy_artifacts"):
            assert domain["severity"] == "ok", domain
