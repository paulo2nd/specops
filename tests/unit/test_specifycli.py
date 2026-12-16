"""Unit tests for the `specify` seam and the requirement message (Feature 029)."""
from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from specops import specifycli


@pytest.fixture()
def fake_version(monkeypatch: pytest.MonkeyPatch):
    """Pretend `specify` is installed and prints *output* for --version."""
    def use(output: str, returncode: int = 0) -> None:
        monkeypatch.setattr(specifycli, "find", lambda: "/bin/specify")
        monkeypatch.setattr(
            specifycli, "_execute",
            lambda exe, args, cwd: subprocess.CompletedProcess(args, returncode, output, "boom"),
        )
    return use


def test_version_is_parsed(fake_version) -> None:
    fake_version("specify 1.5.1\n")
    assert specifycli.version() == "1.5.1"


def test_version_none_when_not_installed(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(specifycli, "find", lambda: None)
    assert specifycli.version() is None
    assert specifycli.unmet_speckit_cli().id == "speckit-cli"


@pytest.mark.parametrize(
    ("output", "met"),
    [("specify 0.15.1", True), ("specify 1.5.1", True), ("specify 0.15.0", False),
     ("specify 0.15.1rc1", False), ("No such option: --version", False)],
)
def test_floor(fake_version, output: str, met: bool) -> None:
    fake_version(output)
    requirement = specifycli.unmet_speckit_cli()
    assert (requirement is None) is met
    if not met:
        assert requirement.id == "speckit-version"


def test_every_unmet_requirement_is_listed_at_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(specifycli, "find", lambda: None)
    assert [r.id for r in specifycli.unmet(tmp_path)] == [
        "speckit-cli", "speckit-project", "git-repo",
    ]


def test_healthy_project_has_no_unmet_requirement(fake_speckit_repo: Path, fake_version) -> None:
    fake_version("specify 1.5.1")
    assert specifycli.unmet(fake_speckit_repo) == []


def test_refusal_offers_both_ways_out(fake_speckit_repo: Path, fake_version) -> None:
    fake_version("specify 0.12.0")
    text = specifycli.refusal(specifycli.unmet(fake_speckit_repo), on_package=False)
    assert "Spec Kit 0.12.0 found; 0.15.1 or newer is needed." in text
    assert "Nothing was changed." in text
    assert "uv tool install --force specify-cli" in text
    assert 'pip install "speckit-specops<0.15"' in text


def test_refusal_never_offers_downgrade_on_the_package(
    fake_speckit_repo: Path, fake_version
) -> None:
    fake_version("specify 0.12.0")
    text = specifycli.refusal(specifycli.unmet(fake_speckit_repo), on_package=True)
    assert "uv tool install" in text
    assert "speckit-specops<0.15" not in text


def test_refusal_for_git_or_project_only_has_no_downgrade(tmp_path: Path, fake_version) -> None:
    fake_version("specify 1.5.1")
    text = specifycli.refusal(specifycli.unmet(tmp_path), on_package=False)
    assert "git init" in text
    assert "specify init --here" in text
    assert "speckit-specops<0.15" not in text


def test_run_raises_with_speckit_output(tmp_path: Path, fake_version) -> None:
    fake_version("Error: nope", returncode=1)
    with pytest.raises(specifycli.SpecifyError) as exc:
        specifycli.run(tmp_path, "extension", "list")
    assert "specify extension list" in exc.value.message
    assert "Error: nope" in exc.value.message


def test_run_without_executable_raises(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(specifycli, "find", lambda: None)
    with pytest.raises(specifycli.SpecifyError):
        specifycli.run(tmp_path, "extension", "list")


def test_run_ignores_an_exported_project_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SPECIFY_INIT_DIR would send `specify` to another project than *root*."""
    seen: dict = {}

    def fake_run(cmd, **kwargs):
        seen.update(kwargs)
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setenv("SPECIFY_INIT_DIR", "/elsewhere")
    monkeypatch.setattr(specifycli, "find", lambda: "/bin/specify")
    monkeypatch.setattr(subprocess, "run", fake_run)
    specifycli.run(tmp_path, "extension", "list")
    assert "SPECIFY_INIT_DIR" not in seen["env"]
    assert seen["cwd"] == tmp_path
