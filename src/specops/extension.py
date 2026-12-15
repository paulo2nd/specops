"""Native Spec Kit extension engine (Feature 005).

Registers SpecOps through the host's own extension mechanism — a SpecOps-owned
`.specify/extensions.yml` hook manifest plus per-integration command
registration — without modifying any host-owned prompt file. The Python CLI
remains the deterministic engine; this layer only registers hooks/commands that
call it.
"""
from __future__ import annotations

import datetime
import json
from pathlib import Path
from typing import Any

import yaml

from specops import compat, config, fsutil, gitops, initializer, nativereview, speckit
from specops.errors import SpecopsError

OWNER = "specops"

# The SpecOps-owned workflows (Feature 007; Feature 013 adds `specops-lite`) — additively
# registered alongside the bundled `speckit` workflow, which is never modified (Principle I).
_WORKFLOW_ENTRY = {
    "name": "SpecOps Augmented Lifecycle",
    "version": "1.1.0",
    "description": "SpecOps augmented Spec Kit lifecycle with deterministic gates.",
    "source": OWNER,
}
# Registry of every SpecOps-owned workflow id → its registry entry. install/unregister
# iterate this, so adding a workflow is a one-line change here plus its template dir.
_WORKFLOWS: dict[str, dict[str, str]] = {
    "specops": _WORKFLOW_ENTRY,
    "specops-lite": {
        "name": "SpecOps Lightweight Lane",
        "version": "1.1.0",
        "description": "Proportional lightweight lane for small reversible changes (Feature 013).",
        "source": OWNER,
    },
}
WORKFLOW_IDS = tuple(_WORKFLOWS)

# directive stem -> (hook_point, optional, description). Prompt provenance is the
# directive template (research R1); the host reads these hook points.
# `/speckit.taskstoissues` deliberately has NO entry: it is verified read-only with
# respect to ledger state (Feature 022, US3) — guarded by test_taskstoissues_readonly.
_HOOK_SPECS: list[tuple[str, str, bool, str]] = [
    ("lite", "before_specify", True,
     "SpecOps lightweight-lane recognition (propose the lite lane for small reversible changes)"),
    ("specify", "after_specify", True, "SpecOps specification directives"),
    ("clarify", "after_clarify", False,
     "SpecOps optional-step decision recording (clarify ran, Feature 022)"),
    ("checklist", "after_checklist", False,
     "SpecOps optional-step decision recording (checklist ran, Feature 022)"),
    ("plan", "before_plan", False, "SpecOps planning directives (consistency gate)"),
    ("tasks", "after_tasks", False, "SpecOps task-generation directives (ledger creation seam)"),
    ("analyze", "after_analyze", False,
     "SpecOps optional-step decision recording (analyze ran, Feature 022)"),
    ("converge-pre", "before_converge", False,
     "SpecOps converge recording-path precondition (fail closed before mutation, Feature 022)"),
    ("converge", "after_converge", False,
     "SpecOps converge recording directives (deterministic ledger append, Feature 022)"),
    ("implement", "after_implement", False, "SpecOps implementation directives (review seam)"),
]


class ExtensionError(SpecopsError):
    """Blocking failure while installing/registering the native extension (exit 1)."""


# ---------------------------------------------------------------------------
# Template + manifest I/O
# ---------------------------------------------------------------------------

def _templates_dir() -> Path:
    return Path(__file__).parent / "templates"


def _directive(stem: str) -> str:
    return (_templates_dir() / "directives" / f"{stem}.md").read_text(encoding="utf-8").strip()


def _atomic_write(path: Path, text: str) -> None:
    """Write *text* to *path* atomically (delegates to the shared fsutil, #25)."""
    fsutil.atomic_write(path, text)


def read_manifest(root: Path) -> dict[str, Any]:
    """Load `.specify/extensions.yml` as a dict, or {} when absent/empty.

    Raises :class:`ExtensionError` (a SpecopsError, so the CLI error boundary
    reports it cleanly) when the manifest is present but not valid YAML.
    """
    path = speckit.extensions_yml_path(root)
    if not path.is_file():
        return {}
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise ExtensionError(f"Cannot parse {path}: {exc}") from exc
    return data if isinstance(data, dict) else {}


def _dump(manifest: dict[str, Any]) -> str:
    return yaml.safe_dump(manifest, sort_keys=False, allow_unicode=True)


# ---------------------------------------------------------------------------
# SpecOps-owned entry construction & merge (preserves foreign entries)
# ---------------------------------------------------------------------------

def _build_hooks() -> dict[str, list[dict]]:
    return {
        hook_point: [
            {
                "extension": OWNER,
                "enabled": True,
                "optional": optional,
                "description": desc,
                "prompt": _directive(stem),
            }
        ]
        for stem, hook_point, optional, desc in _HOOK_SPECS
    }


def _merge_manifest(existing: dict[str, Any], commands: list[dict]) -> dict[str, Any]:
    """Merge SpecOps hooks/commands/cli_compat into *existing*, preserving every
    entry owned by another extension (invariant 1, contracts/extensions-manifest)."""
    result: dict[str, Any] = dict(existing)

    hooks: dict[str, Any] = dict(result.get("hooks") or {})
    for hook_point, entries in _build_hooks().items():
        foreign = [e for e in (hooks.get(hook_point) or []) if e.get("extension") != OWNER]
        hooks[hook_point] = foreign + entries
    result["hooks"] = hooks

    foreign_cmds = [c for c in (result.get("commands") or []) if c.get("extension") != OWNER]
    result["commands"] = foreign_cmds + commands

    result["specops"] = {"cli_compat": {"min_cli_version": compat.MIN_CLI_VERSION}}
    return result


def _specops_view(manifest: dict[str, Any]) -> dict[str, Any]:
    """Project the SpecOps-owned portion into a normalized, order-independent
    structure for semantic-equivalence comparison (research R5)."""
    view_hooks: dict[str, list[dict]] = {}
    for hook_point, entries in (manifest.get("hooks") or {}).items():
        owned = [
            {
                "optional": bool(e.get("optional", False)),
                "enabled": bool(e.get("enabled", True)),
                "description": e.get("description", ""),
                "prompt": (e.get("prompt") or "").strip(),
            }
            for e in (entries or [])
            if e.get("extension") == OWNER
        ]
        if owned:
            view_hooks[hook_point] = owned
    cmds = sorted(
        (
            {"id": c.get("id"), "integration": c.get("integration"), "path": c.get("path")}
            for c in (manifest.get("commands") or [])
            if c.get("extension") == OWNER
        ),
        key=lambda c: (c["integration"] or "", c["id"] or ""),
    )
    return {"hooks": view_hooks, "commands": cmds, "specops": manifest.get("specops") or {}}


def semantically_equal(a: dict[str, Any], b: dict[str, Any]) -> bool:
    """True when the SpecOps-owned portions of two manifests are equivalent,
    ignoring key order, formatting, and foreign entries (FR-005, SC-002)."""
    return _specops_view(a) == _specops_view(b)


# ---------------------------------------------------------------------------
# Command registration (T015) — installs SpecOps-OWNED command files only
# ---------------------------------------------------------------------------

def register_commands(root: Path) -> bool:
    """Install the review command file per integration. These are
    SpecOps-owned files, never listed in the host integration manifest (SC-006).
    Returns True when any command file was created or its content changed."""
    # Render every target before the first write (Feature 028): an invalid
    # `native_review` block then leaves no review file half-installed.
    rendered = [
        (target, nativereview.render_review(root, target["integration"]))
        for target in speckit.review_command_targets(root)
    ]
    changed = False
    for target, content in rendered:
        changed = (
            initializer.install_review(target["review_path"], content, target["separator"])
            or changed
        )
        old: Path = target["old_review_path"]  # the pre-0.15 command name
        if old.is_file():
            old.unlink()
            if old.name == "SKILL.md" and not any(old.parent.iterdir()):
                old.parent.rmdir()
            changed = True
    return changed


# ---------------------------------------------------------------------------
# Workflow registration (Feature 007, FR-001a) — additive, SpecOps-owned only
# ---------------------------------------------------------------------------

def _workflows_dir(root: Path) -> Path:
    return root / ".specify" / "workflows"


def _workflow_registry_path(root: Path) -> Path:
    return _workflows_dir(root) / "workflow-registry.json"


def workflow_file(root: Path, workflow_id: str) -> Path:
    """Path of an installed SpecOps workflow definition."""
    return _workflows_dir(root) / workflow_id / "workflow.yml"


def shipped_workflow(workflow_id: str) -> Path:
    """Path of the workflow definition shipped with this SpecOps version."""
    return _templates_dir() / "workflows" / workflow_id / "workflow.yml"


def _read_registry(root: Path) -> dict[str, Any]:
    """Load Spec Kit's workflow-registry.json as a dict, or {} when absent/empty."""
    path = _workflow_registry_path(root)
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ExtensionError(f"Cannot parse {path}: {exc}") from exc
    return data if isinstance(data, dict) else {}


def install_workflow(root: Path) -> bool:
    """Install every SpecOps-owned workflow additively (FR-001a; Feature 013).

    Writes `.specify/workflows/<id>/workflow.yml` from each template and upserts each
    `<id>` key in Spec Kit's `workflow-registry.json`, preserving every foreign entry
    (never touches the bundled `speckit` workflow — Principle I). Iterates ``_WORKFLOWS``
    (currently `specops` + `specops-lite`). Idempotent: returns True only on a real change.
    """
    changed = False
    registry = _read_registry(root)
    workflows = dict(registry.get("workflows") or {})
    registry_dirty = False

    for workflow_id, entry in _WORKFLOWS.items():
        content = shipped_workflow(workflow_id).read_text(encoding="utf-8")
        wf_path = workflow_file(root, workflow_id)
        file_changed = (not wf_path.is_file()) or wf_path.read_text(encoding="utf-8") != content
        if file_changed:
            _atomic_write(wf_path, content)
            changed = True

        existing = workflows.get(workflow_id) or {}
        core_matches = all(existing.get(k) == v for k, v in entry.items())
        if not core_matches or file_changed or workflow_id not in workflows:
            ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
            workflows[workflow_id] = {
                **entry,
                "installed_at": existing.get("installed_at") or ts,
                "updated_at": ts,
            }
            registry_dirty = True
            changed = True

    if registry_dirty:
        registry.setdefault("schema_version", "1.0")
        registry["workflows"] = workflows
        _atomic_write(_workflow_registry_path(root), json.dumps(registry, indent=2) + "\n")
    return changed


def unregister_workflow(root: Path) -> bool:
    """Remove every SpecOps-owned workflow file + registry key, preserving all foreign
    entries and the bundled `speckit` workflow (Feature 013). Returns True when changed."""
    changed = False
    reg_path = _workflow_registry_path(root)
    registry = _read_registry(root) if reg_path.is_file() else {}
    workflows = dict(registry.get("workflows") or {})
    registry_dirty = False

    for workflow_id in _WORKFLOWS:
        wf_path = workflow_file(root, workflow_id)
        if wf_path.is_file():
            wf_path.unlink()
            changed = True
        wf_dir = wf_path.parent
        if wf_dir.is_dir() and not any(wf_dir.iterdir()):
            wf_dir.rmdir()
        if workflow_id in workflows:
            del workflows[workflow_id]
            registry_dirty = True
            changed = True

    if registry_dirty:
        registry["workflows"] = workflows
        _atomic_write(reg_path, json.dumps(registry, indent=2) + "\n")
    return changed


# ---------------------------------------------------------------------------
# Install orchestration (T016)
# ---------------------------------------------------------------------------

def preflight(root: Path) -> list[dict]:
    """Fail-closed pre-checks shared by install and migrate. Raises
    :class:`ExtensionError` (leaving the repo unchanged) and returns the resolved
    review-command targets on success (FR-013, FR-016)."""
    if gitops.find_repo(root) is None:
        raise ExtensionError("Not a Git repository. Run 'git init' or 'specops init' first.")
    if not speckit.has_speckit(root):
        raise ExtensionError(
            "Speckit not detected (.specify/templates/ missing). Run Speckit initialization first."
        )
    result = compat.check()
    if not result.satisfied:
        raise ExtensionError(result.reason())
    try:
        targets = speckit.review_command_targets(root)
    except speckit.ManifestResolutionError as exc:
        raise ExtensionError(f"No compatible integration: {exc}") from None
    if not targets:
        skipped = ", ".join(speckit.integrations_without_commands(root)) or "none installed"
        raise ExtensionError(f"No installed integration has command files ({skipped}).")
    return targets


def install(root: Path) -> str:
    """Register SpecOps natively. Fail-closed pre-checks run BEFORE any write, so
    a rejected install leaves the repository unchanged (FR-001, FR-013, FR-016).

    Returns "created", "updated", or "unchanged" (semantic idempotency, FR-005).
    """
    # 1. Pre-checks — nothing is written until all pass.
    targets = preflight(root)

    # 2. Compute desired state and compare for idempotency.
    existing = read_manifest(root)
    commands = [
        {
            "id": "speckit.specops.review",
            "extension": OWNER,
            "integration": t["integration"],
            "path": str(t["review_path"].relative_to(root)),
        }
        for t in targets
    ]
    merged = _merge_manifest(existing, commands)
    manifest_path = speckit.extensions_yml_path(root)
    already = manifest_path.is_file() and semantically_equal(existing, merged)

    # 3. Register command files (idempotent overwrite of SpecOps-owned files).
    # A rewritten review command (e.g. a changed `native_review`, Feature 028) is a
    # real change even when the manifest is semantically equal.
    cmd_changed = register_commands(root)
    config.create_or_merge(root)
    # 4. Register the SpecOps-owned workflow additively (Feature 007, FR-001a).
    wf_changed = install_workflow(root)

    if already and not wf_changed and not cmd_changed:
        return "unchanged"
    if not already:
        _atomic_write(manifest_path, _dump(merged))
    return "created" if not existing else "updated"


# ---------------------------------------------------------------------------
# Lifecycle: update / disable / enable / remove (US3)
# ---------------------------------------------------------------------------

def _registered_command_paths(root: Path) -> list[Path]:
    manifest = read_manifest(root)
    return [
        root / c["path"]
        for c in (manifest.get("commands") or [])
        if c.get("extension") == OWNER and c.get("path")
    ]


def _prune_specops(manifest: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of *manifest* with every SpecOps-owned entry removed,
    preserving all foreign entries (invariant 1)."""
    result: dict[str, Any] = dict(manifest)

    hooks: dict[str, Any] = {}
    for hook_point, entries in (result.get("hooks") or {}).items():
        foreign = [e for e in (entries or []) if e.get("extension") != OWNER]
        if foreign:
            hooks[hook_point] = foreign
    if hooks:
        result["hooks"] = hooks
    else:
        result.pop("hooks", None)

    foreign_cmds = [c for c in (result.get("commands") or []) if c.get("extension") != OWNER]
    if foreign_cmds:
        result["commands"] = foreign_cmds
    else:
        result.pop("commands", None)

    result.pop("specops", None)
    return result


def unregister(root: Path) -> bool:
    """Remove SpecOps hook entries and command files from the host's active
    surface. Foreign manifest entries are preserved; when nothing SpecOps-owned
    remains, the manifest file is deleted so no SpecOps-attributable file is
    left. Returns True when something was removed (SC-004)."""
    changed = False

    for path in _registered_command_paths(root):
        if path.is_file():
            path.unlink()
            changed = True
        parent = path.parent
        if parent.is_dir() and not any(parent.iterdir()):
            parent.rmdir()

    manifest_path = speckit.extensions_yml_path(root)
    if manifest_path.is_file():
        existing = read_manifest(root)
        pruned = _prune_specops(existing)
        if not pruned:
            manifest_path.unlink()
            changed = True
        elif pruned != existing:
            _atomic_write(manifest_path, _dump(pruned))
            changed = True

    # Prune the SpecOps-owned workflow (Feature 007), preserving foreign entries.
    changed = unregister_workflow(root) or changed
    return changed


def _purge(root: Path) -> bool:
    """Delete SpecOps configuration and every feature ledger (FR-009a)."""
    changed = False
    cfg = config.config_path(root)
    if cfg.is_file():
        cfg.unlink()
        changed = True
    specs = root / "specs"
    if specs.is_dir():
        for ledger in sorted(specs.glob("*/status.yaml")):
            ledger.unlink()
            changed = True
    return changed


def disable(root: Path) -> str:
    """Unregister hooks + command from the host while retaining config/ledgers
    (FR-010). Idempotent: already-disabled is a no-op."""
    return "disabled" if unregister(root) else "unchanged"


def enable(root: Path) -> str:
    """Re-register from retained configuration, restoring the prior native state
    (FR-010). Returns install's status (created/updated/unchanged)."""
    return install(root)


def update(root: Path) -> str:
    """Re-apply the current templates idempotently. Returns install's status."""
    return install(root)


def remove(root: Path, purge: bool = False) -> str:
    """Remove the native installation. By default retains config + ledgers
    (FR-009); with ``purge`` also deletes them (FR-009a). Idempotent."""
    changed = unregister(root)
    if purge:
        changed = _purge(root) or changed
        return "purged" if changed else "unchanged"
    return "removed" if changed else "unchanged"
