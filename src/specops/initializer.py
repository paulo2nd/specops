"""`specops init`, and removal of the directive blocks it injected until 0.14.x.

Nothing is injected into Spec Kit's prompts any more (Feature 029). The marker grammar
stays so that `specops extension migrate` can find and remove existing blocks.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import typer

from specops import extension, fsutil, gitops, specifycli
from specops.errors import SpecopsError

# ---------------------------------------------------------------------------
# Marker grammar (R3, contracts/directive-blocks.md)
# ---------------------------------------------------------------------------

_BEGIN_RE = re.compile(r"<!-- SPECOPS:BEGIN (\S+) v(\d+) -->")
_END_RE = re.compile(r"<!-- SPECOPS:END (\S+) -->")


class InjectionError(SpecopsError):
    """Raised on corrupted markers; no file is written. A SpecopsError so the
    CLI error boundary reports it cleanly (exit 1) rather than as a traceback."""


def scan_markers(text: str) -> list[tuple[str, int, int]]:
    """
    Parse all SPECOPS marker regions in *text*.

    Returns a list of (block_id, begin_line_index, end_line_index) tuples
    where indices refer to positions in text.splitlines().

    Raises InjectionError on:
    - BEGIN without END
    - Duplicate BEGIN for the same block_id
    - Nested markers
    """
    lines = text.splitlines(keepends=True)
    open_blocks: dict[str, int] = {}  # block_id -> begin char offset
    results = []
    open_stack: list[str] = []

    # Work character-offset level for replace, but also track for error reporting
    for i, line in enumerate(lines):
        begin_m = _BEGIN_RE.search(line)
        end_m = _END_RE.search(line)
        if begin_m and end_m:
            raise InjectionError(
                f"Line {i + 1}: both BEGIN and END markers on the same line."
            )
        if begin_m:
            block_id = begin_m.group(1)
            if block_id in open_blocks:
                raise InjectionError(
                    f"Line {i + 1}: duplicate BEGIN for block '{block_id}'."
                )
            if open_stack:
                raise InjectionError(
                    f"Line {i + 1}: nested BEGIN for block '{block_id}' inside '{open_stack[-1]}'."
                )
            open_blocks[block_id] = i
            open_stack.append(block_id)
        elif end_m:
            block_id = end_m.group(1)
            if block_id not in open_blocks:
                raise InjectionError(
                    f"Line {i + 1}: END for block '{block_id}' without matching BEGIN."
                )
            begin_idx = open_blocks.pop(block_id)
            open_stack.pop()
            results.append((block_id, begin_idx, i))

    if open_blocks:
        for block_id, line_idx in open_blocks.items():
            raise InjectionError(
                f"Line {line_idx + 1}: BEGIN for block '{block_id}' without matching END."
            )

    return results


def remove_block(file_path: Path, block_id: str) -> bool:
    """
    Remove a SPECOPS marker block (block + its preceding blank separator line).

    Returns True if a block was removed, False if not present.
    Raises InjectionError on corrupted markers.
    """
    with file_path.open(encoding="utf-8", newline="") as fh:  # keep the file's line endings
        text = fh.read()
    regions = scan_markers(text)
    existing = {r[0]: r for r in regions}
    if block_id not in existing:
        return False

    lines = text.splitlines(keepends=True)
    _, begin_idx, end_idx = existing[block_id]

    # Remove the block lines plus the preceding blank separator line
    start = begin_idx
    if start > 0 and lines[start - 1].strip() == "":
        start -= 1

    new_lines = lines[:start] + lines[end_idx + 1:]
    fsutil.atomic_write(file_path, "".join(new_lines), newline="")
    return True


# ---------------------------------------------------------------------------
# `specops init`
# ---------------------------------------------------------------------------

def run(root: Path, non_interactive: bool = False) -> extension.InstallResult:
    """Check the requirements, offer `git init`, then install the extension package.

    A repository is offered only when it is the one thing missing, so declining Spec Kit's
    requirements never leaves a stray `.git/` behind (FR-035).
    """
    gitops.ensure_git_available()
    unmet = specifycli.unmet(root)
    if [r.id for r in unmet] == ["git-repo"] and not non_interactive:
        if not typer.confirm("Not a Git repository. Initialize one now?", default=True):
            raise SpecopsError("Aborted: SpecOps needs a Git repository. Nothing was changed.")
        result = subprocess.run(["git", "init", str(root)], capture_output=True, text=True)
        if result.returncode != 0:
            raise SpecopsError(f"git init failed: {result.stderr.strip()}")
        typer.echo("Git repository initialized.")
    return extension.install(root)
