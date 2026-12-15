"""SpecOps as a Spec Kit extension package (Features 005 and 029).

Installing, updating, disabling and removing SpecOps goes through Spec Kit's own ``specify
extension`` and ``specify workflow`` commands. SpecOps adds only what Spec Kit lacks: the
project configuration, the commands of integrations other than the active one, and
all-or-nothing changes.
"""
from __future__ import annotations

import filecmp
import json
import tempfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from specops import compat, config, package, specifycli, speckit
from specops.errors import SpecopsError
from specops.package import EXTENSION_ID, WORKFLOW_IDS
from specops.snapshot import Snapshot

# Installation layers (data-model §3). A project reports those present, joined with "+".
ABSENT = "absent"
PACKAGE = "package"  # the extension package, listed by Spec Kit
NATIVE = "native"  # the manifest SpecOps 0.3 to 0.14 wrote by hand
LEGACY = "legacy"  # directive blocks injected into Spec Kit's prompts

LEGACY_MARKER = "SPECOPS:BEGIN"
# Relative on purpose: Spec Kit records it in a file that projects commit.
_PACKAGE_DIR = f".specify/extensions/{EXTENSION_ID}"
# Spec Kit's own cache inside the installed copy of a package.
_DEV_CACHE = ".specify-dev"


class ExtensionError(SpecopsError):
    """Blocking failure while managing the extension (exit 1)."""


@dataclass(frozen=True)
class InstallResult:
    """Outcome of an installation: ``created``, ``updated`` or ``unchanged``."""

    status: str
    covered: list[str]  # integrations that have the SpecOps commands
    skipped: list[str]  # integrations with no command files, such as `none`


# ---------------------------------------------------------------------------
# Reading Spec Kit's state (never written here)
# ---------------------------------------------------------------------------

def _read_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise ExtensionError(f"Cannot parse {path}: {exc}") from exc
    return data if isinstance(data, dict) else {}


def package_dir(root: Path) -> Path:
    """Spec Kit's installed copy of the SpecOps package."""
    return root / _PACKAGE_DIR


def registration(root: Path) -> dict[str, Any] | None:
    """Return Spec Kit's registry entry for SpecOps, or None when it is not listed."""
    registry = _read_json(root / ".specify" / "extensions" / ".registry")
    entry = (registry.get("extensions") or {}).get(EXTENSION_ID)
    return entry if isinstance(entry, dict) else None


def workflow_file(root: Path, workflow_id: str) -> Path:
    """Path of an installed SpecOps workflow definition."""
    return root / ".specify" / "workflows" / workflow_id / "workflow.yml"


def shipped_workflow(workflow_id: str) -> Path:
    """Path of the workflow definition shipped with this SpecOps version."""
    return Path(__file__).parent / "templates" / "workflows" / workflow_id / "workflow.yml"


def registered_workflows(root: Path) -> list[str]:
    """SpecOps workflows Spec Kit lists."""
    registry = _read_json(root / ".specify" / "workflows" / "workflow-registry.json")
    listed = registry.get("workflows") or {}
    return [w for w in WORKFLOW_IDS if w in listed]


def covered_integrations(root: Path) -> list[str]:
    """Installed integrations that have the SpecOps commands, per Spec Kit's registry.

    Reading the registry needs no knowledge of where or in which format each integration
    keeps its commands (research R3). The exception is an integration in skills mode (with
    `--skills`, or Copilot by default since Spec Kit 1.x): Spec Kit records it in one list
    that does not say which integration it is for, so the files are checked.
    """
    entry = registration(root) or {}
    commands = entry.get("registered_commands") or {}
    skills = entry.get("registered_skills") or []
    return [
        i for i in speckit.installed_integrations(root)
        if commands.get(i) or (skills and speckit.has_skills(root, i, skills))
    ]


def uncovered_integrations(root: Path) -> list[str]:
    """Integrations that have command files but lack the SpecOps ones."""
    covered = covered_integrations(root)
    return [
        i for i in speckit.installed_integrations(root)
        if i not in covered and speckit.manifest_files(root, i)
    ]


# ---------------------------------------------------------------------------
# Installation state
# ---------------------------------------------------------------------------

def read_manifest(root: Path) -> dict[str, Any]:
    """Load `.specify/extensions.yml`, or {} when absent; fails closed when malformed."""
    path = speckit.extensions_yml_path(root)
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8-sig"))
    except yaml.YAMLError as exc:
        raise ExtensionError(f"Cannot parse {path}: {exc}") from exc
    return data if isinstance(data, dict) else {}


def is_hand_written_hook(entry: Any) -> bool:
    """True for a hook written by SpecOps 0.14.x: it carries a prompt and no command."""
    return (
        isinstance(entry, dict)
        and entry.get("extension") == EXTENSION_ID
        and not entry.get("command")
    )


def is_own_command(entry: Any) -> bool:
    """True for an entry SpecOps 0.14.x wrote in the manifest's `commands` list."""
    return isinstance(entry, dict) and entry.get("extension") == EXTENSION_ID


def _has_hand_written_manifest(root: Path) -> bool:
    data = read_manifest(root)
    hooks = [e for entries in (data.get("hooks") or {}).values() for e in (entries or [])]
    return (
        any(is_hand_written_hook(e) for e in hooks)
        or any(is_own_command(c) for c in (data.get("commands") or []))
        or EXTENSION_ID in data
    )


def prompts_with_blocks(root: Path) -> list[Path]:
    """Spec Kit prompts that still carry directive blocks injected by `specops init`."""
    found = []
    for path in speckit.host_prompt_paths(root):
        try:
            if LEGACY_MARKER in path.read_text(encoding="utf-8"):
                found.append(path)
        except (OSError, UnicodeDecodeError):
            continue
    return found


def detect_state(root: Path) -> str:
    """Return the layers present, joined with "+", or ``absent``."""
    layers = [
        (PACKAGE, registration(root) is not None),
        (NATIVE, _has_hand_written_manifest(root)),
        (LEGACY, bool(prompts_with_blocks(root))),
    ]
    return "+".join(name for name, present in layers if present) or ABSENT


def is_old_layout(state: str) -> bool:
    """True when the project must migrate before anything else."""
    return NATIVE in state or LEGACY in state


# ---------------------------------------------------------------------------
# Preconditions
# ---------------------------------------------------------------------------

def check_requirements(root: Path) -> None:
    """Refuse, before any change, when a requirement is not met (FR-020, FR-038)."""
    result = compat.check()
    if not result.satisfied:
        raise ExtensionError(result.reason())
    unmet = specifycli.unmet(root)
    if unmet:
        raise ExtensionError(
            specifycli.refusal(unmet, on_package=registration(root) is not None)
        )


def _current_layout(root: Path) -> str:
    """Return the state, refusing a project that is on an older layout."""
    state = detect_state(root)
    if is_old_layout(state):
        raise ExtensionError(
            f"This project uses an older SpecOps layout ({state}). Nothing was changed. "
            "Run 'specops extension migrate' to move it to the extension package."
        )
    return state


# ---------------------------------------------------------------------------
# Installation
# ---------------------------------------------------------------------------

def transaction(
    root: Path, change: Callable[[], object], *,
    restore_foreign: bool = True, also: Iterable[Path] = (),
) -> None:
    """Run *change*, returning the project to its previous state if anything fails.

    On success, pre-existing files SpecOps does not own go back to their original content,
    unless *restore_foreign* is False. *also* names files *change* touches outside the
    folders of the installed integrations.
    """
    snapshot = Snapshot(root, also)
    try:
        change()
        if restore_foreign:
            snapshot.restore_foreign()
    except BaseException:  # Ctrl-C included: never leave a half-installed project
        snapshot.restore_all()
        raise
    snapshot.discard()


def _same_tree(installed: Path, built: Path) -> bool:
    def names(base: Path) -> set[str]:
        return {
            f.relative_to(base).as_posix() for f in base.rglob("*")
            if f.is_file() and _DEV_CACHE not in f.relative_to(base).parts
        }

    expected = names(built)
    return names(installed) == expected and all(
        filecmp.cmp(installed / n, built / n, shallow=False) for n in expected
    )


def _is_current(root: Path, built: Path, *, enabled: bool) -> bool:
    """True when installing *built* would change nothing (research R7).

    ponytail: a command file deleted by hand is not noticed, because the registry still
    lists it. Check the files themselves if that turns out to happen in practice.
    """
    entry = registration(root)
    return (
        entry is not None
        and bool(entry.get("enabled", True)) is enabled
        and config.config_path(root).is_file()
        and _same_tree(package_dir(root), built)
        and not uncovered_integrations(root)
        and registered_workflows(root) == list(WORKFLOW_IDS)
        and all(
            workflow_file(root, w).is_file()
            and filecmp.cmp(workflow_file(root, w), shipped_workflow(w), shallow=False)
            for w in WORKFLOW_IDS
        )
    )


def _register_in_every_integration(root: Path) -> None:
    """Make the commands available everywhere, not only in the active integration.

    Spec Kit registers an extension for the active integration only, and for another one
    when it becomes active. So each becomes active once, and the original comes last — even
    when it is the only one, because that also turns the symlinks `--dev` creates into
    regular files, which survive a clone on Windows (research R2, R3).
    """
    installed = speckit.installed_integrations(root)
    default = speckit.default_integration(root) or (installed[0] if installed else None)
    for integration in [i for i in installed if i != default] + ([default] if default else []):
        specifycli.run(root, "integration", "use", integration)
    if not covered_integrations(root):
        names = ", ".join(installed) or "none installed"
        raise ExtensionError(f"No installed integration has command files ({names}).")


def _install_package(root: Path, built: Path) -> None:
    specifycli.run(root, "extension", "add", "--dev", str(built), "--force")
    _register_in_every_integration(root)
    for workflow_id in WORKFLOW_IDS:
        specifycli.run(
            root, "workflow", "add", "--dev", f"{_PACKAGE_DIR}/workflows/{workflow_id}"
        )
    config.create_or_merge(root)


def apply(root: Path, *, keep_disabled: bool = False) -> bool:
    """Bring the project to this version's package. Returns False when already there.

    The caller has checked the requirements and the layout.
    """
    with tempfile.TemporaryDirectory(prefix="specops-package-") as tmp:
        built = Path(tmp) / EXTENSION_ID
        package.build(built, root)
        entry = registration(root)
        disabled = keep_disabled and entry is not None and not entry.get("enabled", True)
        if _is_current(root, built, enabled=not disabled):
            return False

        def change() -> None:
            _install_package(root, built)
            if disabled:  # reinstalling enables it again
                specifycli.run(root, "extension", "disable", EXTENSION_ID)

        transaction(root, change)
    return True


def install(root: Path) -> InstallResult:
    """Install the extension package, or refresh it. Changes nothing when it refuses."""
    check_requirements(root)
    state = _current_layout(root)
    changed = apply(root)
    covered = covered_integrations(root)
    return InstallResult(
        status="unchanged" if not changed else "created" if state == ABSENT else "updated",
        covered=covered,
        skipped=[i for i in speckit.installed_integrations(root) if i not in covered],
    )


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------

def update(root: Path) -> str:
    """Apply the package shipped with this SpecOps; a disabled one stays disabled."""
    check_requirements(root)
    if _current_layout(root) == ABSENT:
        raise ExtensionError("SpecOps is not installed in this project. Run 'specops init'.")
    return "updated" if apply(root, keep_disabled=True) else "unchanged"


def _set_enabled(root: Path, enabled: bool) -> bool:
    entry = registration(root)
    if entry is None or bool(entry.get("enabled", True)) is enabled:
        return False
    verb = "enable" if enabled else "disable"
    transaction(root, lambda: specifycli.run(root, "extension", verb, EXTENSION_ID))
    return True


def disable(root: Path) -> str:
    """Stop the SpecOps hooks, keeping the package, configuration and ledgers."""
    check_requirements(root)
    _current_layout(root)
    return "disabled" if _set_enabled(root, False) else "unchanged"


def enable(root: Path) -> str:
    """Undo :func:`disable`."""
    check_requirements(root)
    if _current_layout(root) == ABSENT:
        raise ExtensionError("SpecOps is not installed in this project. Run 'specops init'.")
    return "enabled" if _set_enabled(root, True) else "unchanged"


def _uninstall(root: Path) -> None:
    for workflow_id in registered_workflows(root):
        specifycli.run(root, "workflow", "remove", workflow_id)
    if registration(root) is not None:
        specifycli.run(root, "extension", "remove", EXTENSION_ID, "--force")


def _purge(root: Path) -> bool:
    """Delete SpecOps configuration and every feature ledger (FR-009a)."""
    paths = [config.config_path(root), *sorted((root / "specs").glob("*/status.yaml"))]
    existing = [p for p in paths if p.is_file()]
    for path in existing:
        path.unlink()
    return bool(existing)


def remove(root: Path, purge: bool = False) -> str:
    """Uninstall SpecOps. Keeps configuration and ledgers unless *purge*."""
    check_requirements(root)
    _current_layout(root)
    changed = registration(root) is not None or bool(registered_workflows(root))
    if changed:
        transaction(root, lambda: _uninstall(root))
    if purge:
        changed = _purge(root) or changed
        return "purged" if changed else "unchanged"
    return "removed" if changed else "unchanged"
