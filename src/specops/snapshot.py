"""All-or-nothing changes to a Spec Kit project (Feature 029, research R6).

`specify` writes many files across several calls and has no rollback of its own. Before the
first call, SpecOps copies everything those calls may touch to a temporary directory. The
copy restores the whole project when a step fails and, when all succeed, reverts the changes
Spec Kit made to files that are not SpecOps' own.
"""
from __future__ import annotations

import filecmp
import os
import re
import shutil
import tempfile
from collections.abc import Iterable, Iterator
from pathlib import Path, PurePosixPath

from specops import speckit
from specops.errors import SpecopsError

# What installing SpecOps is expected to change. Everything else is foreign.
_OWNED_RE = re.compile(
    r"""^specops\.json$
      | ^\.specify/extensions\.yml$
      | ^\.specify/extensions/(\.registry$|\.backup/|specops/)
      | ^\.specify/workflows/(workflow-registry\.json$|specops(-lite)?/)
      | (^|/)speckit[^A-Za-z0-9/]specops[^A-Za-z0-9/]   # command files, any separator
    """,
    re.VERBOSE,
)


def _roots(root: Path, also: Iterable[Path]) -> list[str]:
    """Repo-relative POSIX paths to copy: never a whole agent folder (e.g. `.claude`, which
    may hold large worktrees), only the folders Spec Kit keeps its commands in."""
    project = root.resolve()
    roots = {".specify", "specops.json"}
    for integration in speckit.installed_integrations(root):
        for rel in speckit.manifest_files(root, integration):
            # The manifest is a committed file: never follow it out of the project. An
            # absolute path would even make the copy overwrite, and so delete, its source.
            if Path(rel).anchor or ".." in Path(rel).parts:
                continue
            path = PurePosixPath(rel)
            folder = path.parent.parent if path.name == "SKILL.md" else path.parent
            is_command = "speckit" in (path.parent.name + path.name)
            roots.add(str(folder if is_command and str(folder) != "." else path))
    # A link is saved as a link, so what it points to needs its own copy.
    real = [(root / rel).resolve() for rel in roots if (root / rel).is_symlink()]
    real += [path.parent.resolve() / path.name for path in also]
    roots.update(
        path.relative_to(project).as_posix() for path in real
        if path != project and path.is_relative_to(project)
    )
    return sorted(roots)


def _files(base: Path) -> Iterator[Path]:
    """Every file and symlink under *base* (or *base* itself); links are not followed."""
    if base.is_symlink() or base.is_file():
        yield base
        return
    for folder, dirs, names in os.walk(base):
        for name in names + [d for d in dirs if (Path(folder) / d).is_symlink()]:
            yield Path(folder) / name


def _same(a: Path, b: Path) -> bool:
    if a.is_symlink() or b.is_symlink():
        return a.is_symlink() and b.is_symlink() and os.readlink(a) == os.readlink(b)
    return (
        a.is_file() and b.is_file()
        and filecmp.cmp(a, b, shallow=False)
        and a.stat().st_mode == b.stat().st_mode
    )


def _put(source: Path, target: Path) -> None:
    if target.is_symlink() or target.exists():
        target.unlink()
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target, follow_symlinks=False)


class Snapshot:
    """A temporary copy of the project files a `specify` run may touch, and of *also*."""

    def __init__(self, root: Path, also: Iterable[Path] = ()) -> None:
        self.root = root
        self._roots = _roots(root, also)
        self.location = Path(tempfile.mkdtemp(prefix="specops-snapshot-"))
        for rel in self._roots:
            source = root / rel
            if source.is_symlink() or source.is_file():
                _put(source, self.location / rel)
            elif source.is_dir():
                shutil.copytree(source, self.location / rel, symlinks=True, dirs_exist_ok=True)

    def discard(self) -> None:
        shutil.rmtree(self.location, ignore_errors=True)

    def restore_all(self) -> None:
        """Return every copied path to its original state, removing what was added.

        On failure the copy is kept, and the error names it for manual recovery.
        """
        try:
            for rel in self._roots:
                for path in list(_files(self.root / rel)):
                    saved = self.location / path.relative_to(self.root)
                    if not (saved.is_symlink() or saved.exists()):
                        path.unlink()
                        self._prune_empty(path.parent)
            self._put_back(owned=True)
        except OSError as exc:
            raise SpecopsError(
                f"Could not restore the project: {exc}. The original files are in "
                f"{self.location}; copy them back over {self.root}."
            ) from exc
        self.discard()

    def restore_foreign(self) -> None:
        """Revert changes to pre-existing files that SpecOps does not own.

        Spec Kit 0.15.1 drops the executable bit of its own scripts when the active
        integration changes. New files stay: they belong to registrations Spec Kit made.
        """
        self._put_back(owned=False)

    def _put_back(self, *, owned: bool) -> None:
        for saved in list(_files(self.location)):
            rel = saved.relative_to(self.location)
            target = self.root / rel
            if (owned or not _OWNED_RE.search(rel.as_posix())) and not _same(saved, target):
                _put(saved, target)

    def _prune_empty(self, folder: Path) -> None:
        while folder != self.root and not any(folder.iterdir()):
            if (self.location / folder.relative_to(self.root)).is_dir():
                return  # it was there, and empty, before
            folder.rmdir()
            folder = folder.parent
