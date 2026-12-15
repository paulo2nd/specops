"""`specops init`: the front door to the extension package (Feature 029, FR-035)."""
from __future__ import annotations

import json
import os
import shutil
import stat
import sys
from pathlib import Path

import pytest
import typer

from specops import initializer, specifycli
from specops.errors import SpecopsError
from tests.conftest import cli, tree_digest

# Spec Kit stamps these with the time of the installation.
_STAMPED = {".specify/extensions/.registry", ".specify/workflows/workflow-registry.json"}


def _speckit_folder(root: Path) -> None:
    (root / ".specify" / "templates").mkdir(parents=True)


def _supported(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(specifycli, "unmet_speckit_cli", lambda: None)


@pytest.mark.speckit
def test_init_and_extension_install_give_the_same_project(
    speckit_repo: Path, tmp_path: Path
) -> None:
    """SC-014: same files either way, and no Spec Kit file is touched."""
    other = tmp_path / "other"
    shutil.copytree(speckit_repo, other, symlinks=True)
    before = tree_digest(speckit_repo)

    first = cli(speckit_repo, "init", "--non-interactive")
    second = cli(other, "extension", "install")
    assert first.returncode == 0, first.stderr
    assert second.returncode == 0, second.stderr
    assert "specops init: created" in first.stdout
    assert "extension install: created" in second.stdout

    installed, installed_other = tree_digest(speckit_repo), tree_digest(other)
    assert installed.keys() == installed_other.keys()
    assert {p for p in installed if installed[p] != installed_other[p]} <= _STAMPED
    changed = {p for p in before if installed.get(p) != before[p]}
    assert changed <= _STAMPED
    assert "SPECOPS:BEGIN" not in (
        speckit_repo / ".claude" / "skills" / "speckit-plan" / "SKILL.md"
    ).read_text(encoding="utf-8")


@pytest.mark.speckit
def test_init_keeps_user_configuration(speckit_repo: Path) -> None:
    (speckit_repo / "specops.json").write_text(
        json.dumps({"test_command": "make test", "custom": 1})
    )
    assert cli(speckit_repo, "init", "--non-interactive").returncode == 0
    data = json.loads((speckit_repo / "specops.json").read_text())
    assert (data["test_command"], data["custom"]) == ("make test", 1)


@pytest.mark.speckit
def test_init_offers_git_init_and_continues(
    speckit_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def remove_readonly(func, path, _):  # git objects are read-only on Windows
        os.chmod(path, stat.S_IWRITE)
        func(path)

    shutil.rmtree(speckit_repo / ".git", onerror=remove_readonly)
    monkeypatch.setattr(typer, "confirm", lambda *a, **k: True)
    assert initializer.run(speckit_repo).status == "created"
    assert (speckit_repo / ".git").is_dir()


def test_declining_git_init_changes_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _speckit_folder(tmp_path)
    _supported(monkeypatch)
    monkeypatch.setattr(typer, "confirm", lambda *a, **k: False)
    with pytest.raises(SpecopsError, match="Nothing was changed"):
        initializer.run(tmp_path)
    assert not (tmp_path / ".git").exists()
    assert not (tmp_path / "specops.json").exists()


def test_non_interactive_never_offers_git_init(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _speckit_folder(tmp_path)
    _supported(monkeypatch)
    monkeypatch.setattr(typer, "confirm", lambda *a, **k: pytest.fail("prompted"))
    with pytest.raises(SpecopsError, match="git init"):
        initializer.run(tmp_path, non_interactive=True)
    assert not (tmp_path / ".git").exists()


def test_git_init_is_not_offered_while_speckit_is_missing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Otherwise the refusal would leave a stray repository behind."""
    _speckit_folder(tmp_path)
    monkeypatch.setattr(specifycli, "find", lambda: None)
    monkeypatch.setattr(typer, "confirm", lambda *a, **k: pytest.fail("prompted"))
    with pytest.raises(SpecopsError) as exc:
        initializer.run(tmp_path)
    assert "`specify` command was not found" in exc.value.message
    assert "Not a Git repository" in exc.value.message
    assert not (tmp_path / ".git").exists()


@pytest.mark.skipif(sys.platform == "win32", reason="uses a POSIX shell script as `specify`")
def test_old_speckit_is_refused_with_both_ways_out(
    fake_speckit_repo: Path, tmp_path_factory: pytest.TempPathFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """SC-013, end to end through PATH lookup and `specify --version`."""
    bin_dir = tmp_path_factory.mktemp("bin")
    (bin_dir / "specify").write_text("#!/bin/sh\necho 'specify 0.12.0'\n")
    (bin_dir / "specify").chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
    before = tree_digest(fake_speckit_repo)

    result = cli(fake_speckit_repo, "init", "--non-interactive")
    assert result.returncode == 1
    assert "Spec Kit 0.12.0 found; 0.15.1 or newer is needed." in result.stderr
    assert "uv tool install --force specify-cli" in result.stderr
    assert 'pip install "speckit-specops<0.15"' in result.stderr
    assert tree_digest(fake_speckit_repo) == before


def test_not_a_speckit_project_is_refused(
    tmp_git_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _supported(monkeypatch)
    result = cli(tmp_git_repo, "init", "--non-interactive")
    assert result.returncode == 1
    assert "specify init --here" in result.stderr
