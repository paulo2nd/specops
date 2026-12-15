"""Migration of older SpecOps installations to the extension package (Feature 029).

Two older layouts exist: the hook manifest SpecOps 0.3 to 0.14 wrote by hand, and the
directive blocks `specops init` injected into Spec Kit's prompts. Both are removed and
replaced by the package, or nothing changes.
"""
from __future__ import annotations

import re
from pathlib import Path

import yaml

from specops import extension, fsutil, initializer, speckit

# `specops-review/SKILL.md`, `specops.review.md`, … whatever the separator.
_REVIEW_FILE_RE = re.compile(r"(^|/)specops[^A-Za-z0-9/]review(/SKILL\.md|\.[\w.]+)$")


def _strip_blocks(path: Path) -> None:
    """Remove every directive block from *path*, preserving all other content."""
    for block_id, _begin, _end in initializer.scan_markers(path.read_text(encoding="utf-8")):
        initializer.remove_block(path, block_id)
    if extension.LEGACY_MARKER in path.read_text(encoding="utf-8"):
        # It would still count as an old layout, which every other command refuses.
        raise initializer.InjectionError(
            f"{path}: has a {extension.LEGACY_MARKER} marker that cannot be read. Nothing was "
            "changed. Remove that block by hand, then run 'specops extension migrate' again."
        )


def _old_review_files(root: Path) -> list[Path]:
    """Review command files of older versions: those the manifest lists, and those next to
    each integration's `plan` prompt (marker projects have no manifest)."""
    listed = [
        root / str(c["path"])
        for c in (extension.read_manifest(root).get("commands") or [])
        if extension.is_own_command(c) and c.get("path")
    ]
    derived = [
        speckit.old_review_path(t["plan_path"], root, t["separator"])
        for t in speckit.resolve_prompt_targets(root)
    ]
    return [p for p in dict.fromkeys(listed + derived) if p.is_file() and _is_ours(root, p)]


def _is_ours(root: Path, path: Path) -> bool:
    """The manifest is a committed file: never follow it out of the project, nor to a file
    that is not a SpecOps review command."""
    project, target = root.resolve(), path.resolve()
    return target.is_relative_to(project) and bool(
        _REVIEW_FILE_RE.search(target.relative_to(project).as_posix())
    )


def _remove_review_file(path: Path) -> None:
    path.unlink()
    if path.name == "SKILL.md" and not any(path.parent.iterdir()):
        path.parent.rmdir()


def _clean_manifest(root: Path) -> None:
    """Drop the entries SpecOps itself wrote in `.specify/extensions.yml`.

    The only place SpecOps edits this file directly: Spec Kit has no command that removes
    them (Constitution, Principle I). Entries of other extensions are kept as they are.
    """
    data = extension.read_manifest(root)
    if not data:
        return
    cleaned = {k: v for k, v in data.items() if k != extension.EXTENSION_ID}
    cleaned["hooks"] = {
        point: kept for point, entries in (data.get("hooks") or {}).items()
        if (kept := [e for e in (entries or []) if not extension.is_hand_written_hook(e)])
    }
    cleaned["commands"] = [
        c for c in (data.get("commands") or []) if not extension.is_own_command(c)
    ]
    cleaned = {k: v for k, v in cleaned.items() if v or k not in ("hooks", "commands")}
    path = speckit.extensions_yml_path(root)
    if cleaned:
        fsutil.atomic_write(path, yaml.safe_dump(cleaned, sort_keys=False, allow_unicode=True))
    else:
        path.unlink()


def migrate(root: Path) -> str:
    """Move an older installation to the extension package, or change nothing.

    Keeps `specops.json`, every ledger and the entries of other extensions (FR-026).
    Returns "migrated" or "already on the package".
    """
    extension.check_requirements(root)
    state = extension.detect_state(root)
    if state == extension.ABSENT:
        raise extension.ExtensionError(
            "SpecOps is not installed in this project. Run 'specops init'."
        )
    if not extension.is_old_layout(state):
        return "already on the package"

    review_files = _old_review_files(root)
    prompts = extension.prompts_with_blocks(root)

    def change() -> None:
        for prompt in prompts:
            _strip_blocks(prompt)
        for path in review_files:
            _remove_review_file(path)
        _clean_manifest(root)
        extension.apply(root)

    # The prompts are Spec Kit's files, and here they are meant to change. An old review file
    # may belong to an integration that is no longer installed.
    extension.transaction(
        root, change, restore_foreign=False, also=[*prompts, *review_files]
    )
    return "migrated"
