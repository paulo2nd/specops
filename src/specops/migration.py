"""Migration of older SpecOps installations to the extension package."""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from specops import extension, initializer

_BACKUP_DIRNAME = ".specops-backup"


# ---------------------------------------------------------------------------
# Migration backup set (T022, FR-008a) — recoverable pre-edit snapshots
# ---------------------------------------------------------------------------

class BackupSet:
    """Pre-edit snapshots of host-owned files, restorable to exact bytes.

    All backups live under a SpecOps-namespaced directory inside `.specify/`,
    mirroring each file's repository-relative path. ``restore_all`` copies every
    snapshot back verbatim; ``discard`` removes the backup directory.
    """

    def __init__(self, root: Path) -> None:
        self.root = root
        self.location = root / ".specify" / _BACKUP_DIRNAME
        self.entries: list[dict] = []

    def back_up(self, path: Path) -> None:
        rel = path.relative_to(self.root)
        backup_path = self.location / rel
        backup_path.parent.mkdir(parents=True, exist_ok=True)
        data = path.read_bytes()
        backup_path.write_bytes(data)
        self.entries.append(
            {"original": path, "backup": backup_path, "sha256": hashlib.sha256(data).hexdigest()}
        )

    def restore_all(self) -> list[Path]:
        """Restore every backed-up file to its exact pre-migration bytes.

        Best-effort and non-raising: each entry is attempted independently so one
        unwritable file cannot skip the rest, and no restore error is raised (it
        would mask the original migration failure). Returns the list of files
        that could not be restored. Backups are discarded only on a full restore,
        so leftover snapshots remain available for manual recovery on partial
        failure.
        """
        failed: list[Path] = []
        for entry in self.entries:
            try:
                entry["original"].write_bytes(entry["backup"].read_bytes())
            except OSError:
                failed.append(entry["original"])
        if not failed:
            self.discard()
        return failed

    def discard(self) -> None:
        if self.location.exists():
            shutil.rmtree(self.location)


def _strip_all_specops_blocks(path: Path) -> None:
    """Remove every SpecOps marker block from *path*, preserving surrounding
    content (delegates to the tested :func:`initializer.remove_block`)."""
    regions = initializer.scan_markers(path.read_text(encoding="utf-8"))
    for block_id, _begin, _end in regions:
        initializer.remove_block(path, block_id)


def migrate(root: Path) -> str:
    """Move an older installation to the extension package."""
    raise extension.ExtensionError(
        "Moving this project to the extension package is not available in this build."
    )
