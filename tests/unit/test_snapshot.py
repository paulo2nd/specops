"""Rollback and restore of a Spec Kit project (Feature 029, research R6)."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest

from specops import snapshot
from specops.errors import SpecopsError
from specops.snapshot import Snapshot
from tests.conftest import tree_digest

posix_only = pytest.mark.skipif(sys.platform == "win32", reason="POSIX modes and symlinks")


@pytest.fixture()
def project(fake_speckit_repo: Path) -> Path:
    script = fake_speckit_repo / ".specify" / "scripts" / "run.sh"
    script.parent.mkdir()
    script.write_text("#!/bin/sh\n")
    script.chmod(0o755)
    worktree = fake_speckit_repo / ".claude" / "worktrees" / "big" / "file"
    worktree.parent.mkdir(parents=True)
    worktree.write_text("x")
    return fake_speckit_repo


def test_restore_all_undoes_changes_additions_and_deletions(project: Path) -> None:
    before = tree_digest(project)
    taken = Snapshot(project)
    (project / ".specify" / "integration.json").write_text("{}")
    (project / ".claude" / "skills" / "speckit-plan" / "SKILL.md").unlink()
    added = project / ".claude" / "skills" / "speckit-specops-plan" / "SKILL.md"
    added.parent.mkdir()
    added.write_text("new")
    (project / "specops.json").write_text("{}")
    taken.restore_all()
    assert tree_digest(project) == before
    assert not added.parent.exists()
    assert not taken.location.exists()


@posix_only
def test_restore_all_handles_modes_and_symlinks(project: Path) -> None:
    link = project / ".specify" / "link"
    link.symlink_to("feature.json")
    before = tree_digest(project)
    taken = Snapshot(project)
    (project / ".specify" / "scripts" / "run.sh").chmod(0o644)
    link.unlink()
    link.write_text("no longer a link")
    taken.restore_all()
    assert tree_digest(project) == before


@posix_only
def test_restore_foreign_reverts_only_what_specops_does_not_own(project: Path) -> None:
    script = project / ".specify" / "scripts" / "run.sh"
    manifest = project / ".specify" / "extensions.yml"
    other = project / ".specify" / "extensions" / "git" / "extension.yml"
    for path in (manifest, other):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("before")
    taken = Snapshot(project)
    script.chmod(0o644)
    other.write_text("changed by someone else's re-registration")
    manifest.write_text("after")
    new = project / ".claude" / "skills" / "speckit-git-commit" / "SKILL.md"
    new.parent.mkdir()
    new.write_text("registered by Spec Kit")
    taken.restore_foreign()
    assert script.stat().st_mode & 0o777 == 0o755
    assert other.read_text() == "before"
    assert manifest.read_text() == "after"
    assert new.is_file()


def test_agent_folder_is_never_copied_whole(project: Path) -> None:
    taken = Snapshot(project)
    assert (taken.location / ".claude" / "skills").is_dir()
    assert not (taken.location / ".claude" / "worktrees").exists()
    taken.discard()


def test_failed_restore_keeps_the_copy_and_names_it(
    project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    taken = Snapshot(project)
    (project / ".specify" / "integration.json").write_text("{}")

    def refuse(source: Path, target: Path) -> None:
        raise PermissionError("read-only")

    monkeypatch.setattr(snapshot, "_put", refuse)
    with pytest.raises(SpecopsError) as exc:
        taken.restore_all()
    assert str(taken.location) in exc.value.message
    assert (taken.location / ".specify" / "integration.json").is_file()
    shutil.rmtree(taken.location)
