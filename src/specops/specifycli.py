"""The single seam to Spec Kit's ``specify`` executable (Feature 029).

SpecOps installs and manages itself through ``specify extension`` and ``specify
workflow``. ``specify`` normally lives in its own environment, so it is called as an
executable and never imported — the same arrangement ``gitops`` has with ``git``.

Only ``specops init``, the ``specops extension`` commands and ``specops doctor`` use this
module. Ledger and gate commands MUST keep working without Spec Kit's CLI.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from packaging.version import InvalidVersion, Version

from specops import __version__, gitops, speckit
from specops.errors import SpecopsError

# Oldest supported Spec Kit. Also pinned in the `speckit-floor` CI job and in both
# shipped workflows' `requires.speckit_version`.
MIN_VERSION = "0.15.1"

# Last SpecOps line that works with older Spec Kit releases.
DOWNGRADE_COMMAND = 'pip install "speckit-specops<0.15"'

_TIMEOUT_SECONDS = 300
_VERSION_RE = re.compile(r"\d+\.\d+\S*")


class SpecifyError(SpecopsError):
    """A ``specify`` command failed, or a requirement is not met (exit 1).

    ``detail`` holds Spec Kit's own output when the command ran and refused, and is empty
    when it could not run at all.
    """

    def __init__(self, message: str, detail: str = "") -> None:
        super().__init__(message)
        self.detail = detail


@dataclass(frozen=True)
class Requirement:
    """One unmet requirement (data-model §2)."""

    id: str
    found: str
    needed: str
    problem: str
    fix: str


def find() -> str | None:
    """Return the path of the ``specify`` executable, or None."""
    return shutil.which("specify")


def _execute(exe: str, args: tuple[str, ...], cwd: Path) -> subprocess.CompletedProcess[str]:
    env = {
        **os.environ,
        # Plain, unwrapped UTF-8 output whatever the console is (a Windows code page
        # cannot encode the check marks Spec Kit prints).
        "PYTHONIOENCODING": "utf-8", "NO_COLOR": "1", "COLUMNS": "400",
    }
    # An exported override would make `specify` act on another project than `cwd`.
    env.pop("SPECIFY_INIT_DIR", None)
    try:
        return subprocess.run(
            [exe, *args], cwd=cwd, env=env, stdin=subprocess.DEVNULL, capture_output=True,
            encoding="utf-8", errors="replace", timeout=_TIMEOUT_SECONDS, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise SpecifyError(f"Could not run 'specify {' '.join(args)}': {exc}") from exc


def version() -> str | None:
    """Return the installed Spec Kit version, or None when absent or unreadable."""
    exe = find()
    if exe is None:
        return None
    try:
        match = _VERSION_RE.search(_execute(exe, ("--version",), Path.cwd()).stdout)
    except SpecifyError:
        return None
    return match.group(0) if match else None


def run(root: Path, *args: str) -> str:
    """Run ``specify <args>`` in *root* and return its stdout.

    Raises :class:`SpecifyError` carrying Spec Kit's own output when it fails.
    """
    exe = find()
    if exe is None:
        raise SpecifyError("Spec Kit's `specify` command was not found.")
    result = _execute(exe, args, root)
    if result.returncode != 0:
        detail = (result.stdout + result.stderr).strip()
        raise SpecifyError(f"'specify {' '.join(args)}' failed:\n{detail}", detail)
    return result.stdout


def _supported(found: str) -> bool:
    try:
        return Version(found) >= Version(MIN_VERSION)
    except InvalidVersion:
        return False


def unmet_speckit_cli() -> Requirement | None:
    """Return the unmet requirement on the ``specify`` executable, if any."""
    needed = f">= {MIN_VERSION}"
    if find() is None:
        return Requirement(
            "speckit-cli", "", needed,
            f"Spec Kit's `specify` command was not found; {MIN_VERSION} or newer is needed. "
            "(Creating a project with `uvx` does not keep it installed.)",
            "install Spec Kit (recommended): uv tool install specify-cli",
        )
    found = version()
    if found is not None and _supported(found):
        return None
    return Requirement(
        "speckit-version", found or "unknown", needed,
        f"Spec Kit {found or '(unknown version)'} found; {MIN_VERSION} or newer is needed.",
        "update Spec Kit (recommended): uv tool install --force specify-cli",
    )


def unmet(root: Path) -> list[Requirement]:
    """Return every unmet requirement of *root* at once (FR-038)."""
    cli = unmet_speckit_cli()
    result = [cli] if cli else []
    if not speckit.has_speckit(root):
        result.append(Requirement(
            "speckit-project", "", "a Spec Kit project",
            "This is not a Spec Kit project (.specify/templates/ is missing).",
            "create the Spec Kit project: specify init --here",
        ))
    if gitops.find_repo(root) is None:
        result.append(Requirement(
            "git-repo", "", "a Git repository",
            "Not a Git repository.",
            "create the Git repository: git init",
        ))
    return result


def refusal(requirements: list[Requirement], *, on_package: bool) -> str:
    """Render the requirement message of contracts/cli.md.

    The downgrade is offered only when Spec Kit itself is the problem and the project is
    not on the extension package yet, which SpecOps 0.14.x does not understand.
    """
    lines = [f"SpecOps {__version__} cannot be set up here:"]
    lines += [f"  - {r.problem}" for r in requirements]
    lines.append("Nothing was changed. You can:")
    lines += [f"  - {r.fix}" for r in requirements]
    if not on_package and any(r.id in ("speckit-cli", "speckit-version") for r in requirements):
        lines += [
            "  - or go back to the last SpecOps for older Spec Kit versions:",
            f"      {DOWNGRADE_COMMAND}",
            "    (with pipx, uv or conda, use the same version limit)",
        ]
    return "\n".join(lines)
