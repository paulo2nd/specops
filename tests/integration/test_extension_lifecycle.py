"""Integration tests for the native extension lifecycle (Feature 005, US1)."""
from __future__ import annotations

import hashlib
import json
import socket
import sys
from pathlib import Path

import pytest
import yaml
from typer.testing import CliRunner

from specops import compat, extension, initializer, migration, nativereview
from specops.cli import app
from tests.conftest import (
    _speckit_project,
    cli,
    has_none_integration,
    snapshot_tree,
    tree_digest,
)

runner = CliRunner()


def _legacy_install(root: Path) -> None:
    """Put a repo into the legacy marker-injected state."""
    initializer.run(root, non_interactive=True)


def _host_hashes(root: Path) -> dict[str, str]:
    """SHA256 of every host-owned speckit prompt file (never the SpecOps ones)."""
    out: dict[str, str] = {}
    for p in sorted(root.glob(".claude/skills/speckit-*/SKILL.md")):
        if "specops" in p.parent.name:
            continue
        out[str(p.relative_to(root))] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def _manifest(root: Path) -> dict:
    return yaml.safe_load((root / ".specify" / "extensions.yml").read_text())




# --- T010: clean install registers hooks + command, zero host modification ---

def test_install_registers_and_leaves_host_untouched(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    before = _host_hashes(root)

    assert extension.install(root) == "created"

    data = _manifest(root)
    assert set(data["hooks"]) == {
        "before_specify",  # Feature 013: lightweight-lane recognition directive
        "after_specify", "before_plan", "after_tasks", "after_implement",
        # Feature 022: optional-step decision recording + converge recording seam
        "after_clarify", "after_checklist", "after_analyze",
        "before_converge", "after_converge",
    }
    assert any(c["id"] == "speckit.specops.review" for c in data["commands"])
    assert (root / ".claude" / "skills" / "speckit-specops-review" / "SKILL.md").is_file()
    # zero host-owned files modified (SC-001)
    assert _host_hashes(root) == before


# --- Feature 007 (T010): additive `specops` workflow registration ---

def _registry(root: Path) -> dict:
    return json.loads((root / ".specify" / "workflows" / "workflow-registry.json").read_text())


def test_install_registers_specops_workflow_additively(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    # A pre-existing bundled `speckit` workflow + a foreign entry must survive.
    wf_dir = root / ".specify" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "workflow-registry.json").write_text(
        json.dumps({"schema_version": "1.0", "workflows": {
            "speckit": {"name": "Full SDD Cycle", "source": "bundled"},
            "vendor-x": {"name": "Vendor", "source": "vendor"},
        }})
    )

    assert extension.install(root) == "created"

    # SpecOps workflow file + registry key installed.
    assert (wf_dir / "specops" / "workflow.yml").is_file()
    reg = _registry(root)
    assert reg["workflows"]["specops"]["source"] == "specops"
    # Foreign + bundled entries preserved verbatim.
    assert reg["workflows"]["speckit"] == {"name": "Full SDD Cycle", "source": "bundled"}
    assert reg["workflows"]["vendor-x"] == {"name": "Vendor", "source": "vendor"}


def test_remove_prunes_only_specops_workflow(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    wf_dir = root / ".specify" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    (wf_dir / "workflow-registry.json").write_text(
        json.dumps({"schema_version": "1.0", "workflows": {
            "speckit": {"name": "Full SDD Cycle", "source": "bundled"},
        }})
    )
    extension.install(root)
    assert (wf_dir / "specops" / "workflow.yml").is_file()

    extension.remove(root)

    assert not (wf_dir / "specops" / "workflow.yml").exists()
    reg = _registry(root)
    assert "specops" not in reg["workflows"]
    assert reg["workflows"]["speckit"] == {"name": "Full SDD Cycle", "source": "bundled"}


def test_workflow_registration_is_idempotent(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    assert extension.install(root) == "created"
    assert extension.install(root) == "unchanged"


# --- T011: idempotent, semantic no-op on re-run ---

def test_install_is_idempotent(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    assert extension.install(root) == "created"
    assert extension.install(root) == "unchanged"

    data = _manifest(root)
    for entries in data["hooks"].values():
        specops = [e for e in entries if e["extension"] == "specops"]
        assert len(specops) == 1  # no duplicate hook entries
    specops_cmds = [c for c in data["commands"] if c["extension"] == "specops"]
    assert len(specops_cmds) == 1  # no duplicate command registration


# --- T012: works offline ---

def test_install_offline(fake_speckit_repo, compat_ok, monkeypatch):
    def _no_network(*args, **kwargs):
        raise RuntimeError("network disabled")

    monkeypatch.setattr(socket, "socket", _no_network)
    assert extension.install(fake_speckit_repo) == "created"


# --- T013: one command registration per installed integration ---

def _add_gemini(root: Path) -> None:
    """Add a second integration 'gemini' (separator '-', different command dir)."""
    integ = json.loads((root / ".specify" / "integration.json").read_text())
    integ["installed_integrations"].append("gemini")
    integ["integration_settings"]["gemini"] = {"invoke_separator": "-"}
    (root / ".specify" / "integration.json").write_text(json.dumps(integ))

    gdir = root / ".gemini" / "commands"
    gdir.mkdir(parents=True)
    gfiles = {}
    for role in ("specify", "plan", "tasks", "implement"):
        fp = gdir / f"speckit-{role}.md"
        fp.write_text(f"# gemini {role}\n")
        gfiles[str(fp.relative_to(root))] = "-"
    (root / ".specify" / "integrations" / "gemini.manifest.json").write_text(
        json.dumps({"integration": "gemini", "files": gfiles})
    )


def test_install_registers_every_integration(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    _add_gemini(root)
    extension.install(root)

    data = _manifest(root)
    integrations = {c["integration"] for c in data["commands"] if c["extension"] == "specops"}
    assert integrations == {"claude", "gemini"}  # SC-006
    # hooks written once, integration-neutral
    assert len(data["hooks"]["before_plan"]) == 1
    assert (root / ".gemini" / "commands" / "speckit-specops-review.md").is_file()


# --- T014: fail-closed on missing/incompatible CLI, nothing written ---

def test_install_refuses_when_cli_older(fake_speckit_repo, monkeypatch):
    root = fake_speckit_repo
    monkeypatch.setattr(compat, "installed_version", lambda: "0.2.0")
    with pytest.raises(extension.ExtensionError) as exc:
        extension.install(root)
    assert "older" in str(exc.value)
    assert not (root / ".specify" / "extensions.yml").exists()
    assert not (root / ".claude" / "skills" / "speckit-specops-review").exists()


def test_install_refuses_when_cli_missing(fake_speckit_repo, monkeypatch):
    root = fake_speckit_repo
    monkeypatch.setattr(compat, "installed_version", lambda: None)
    with pytest.raises(extension.ExtensionError):
        extension.install(root)
    assert not (root / ".specify" / "extensions.yml").exists()


# --- CLI surface wiring (T008 status, T017 install) ---

def test_cli_extension_install_and_status(fake_speckit_repo, compat_ok, monkeypatch):
    root = fake_speckit_repo
    monkeypatch.chdir(root)

    res_install = runner.invoke(app, ["extension", "install"])
    assert res_install.exit_code == 0, res_install.output
    assert "extension install: created" in res_install.output

    res_status = runner.invoke(app, ["extension", "status"])
    assert res_status.exit_code == 0, res_status.output
    assert "installation: native" in res_status.output


# ===========================================================================
# User Story 2 — legacy → native migration
# ===========================================================================

# --- T018: migration preserves config + ledgers, strips markers, goes native ---

def test_migrate_legacy_to_native_preserves_config_and_ledger(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    _legacy_install(root)

    cfg_path = root / "specops.json"
    cfg = json.loads(cfg_path.read_text())
    cfg["test_command"] = "custom-runner"
    cfg_path.write_text(json.dumps(cfg))
    ledger = root / "specs" / "001-demo" / "status.yaml"
    ledger.write_text("feature: 001-demo\ncurrent_phase: PLAN\n")
    ledger_before = ledger.read_text()

    assert migration.detect_state(root) == "legacy"
    assert migration.migrate(root) == "migrated"

    for p in root.glob(".claude/skills/speckit-*/SKILL.md"):
        assert "SPECOPS:BEGIN" not in p.read_text()
    assert migration.detect_state(root) == "native"
    assert (root / ".specify" / "extensions.yml").is_file()
    assert json.loads(cfg_path.read_text())["test_command"] == "custom-runner"  # SC-003
    assert ledger.read_text() == ledger_before  # SC-003
    assert not (root / ".specify" / ".specops-backup").exists()  # backups discarded


# --- T019: a fault mid-migration restores every touched host file exactly ---

def test_migrate_restores_host_files_on_failure(fake_speckit_repo, compat_ok, monkeypatch):
    root = fake_speckit_repo
    _legacy_install(root)
    before = {
        str(p.relative_to(root)): p.read_bytes()
        for p in root.glob(".claude/skills/speckit-*/SKILL.md")
    }

    def _boom(_root):
        raise RuntimeError("injected fault after host files stripped")

    monkeypatch.setattr(extension, "install", _boom)
    with pytest.raises(RuntimeError):
        migration.migrate(root)

    after = {
        str(p.relative_to(root)): p.read_bytes()
        for p in root.glob(".claude/skills/speckit-*/SKILL.md")
    }
    assert after == before  # 100% of touched host files restored (SC-008)
    assert not (root / ".specify" / ".specops-backup").exists()


# --- T021: migrating an already-native repo is a no-op ---

def test_migrate_already_native_is_noop(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    extension.install(root)
    assert migration.migrate(root) == "already native"


def test_cli_extension_migrate(fake_speckit_repo, compat_ok, monkeypatch):
    root = fake_speckit_repo
    _legacy_install(root)
    monkeypatch.chdir(root)
    res = runner.invoke(app, ["extension", "migrate"])
    assert res.exit_code == 0, res.output
    assert "extension migrate: migrated" in res.output


# ===========================================================================
# User Story 3 — lifecycle management (update / disable / enable / remove)
# ===========================================================================

# --- T025: disable unregisters, retains config + ledgers, host untouched ---

def test_disable_unregisters_but_retains_config_and_ledger(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    extension.install(root)
    (root / "specs" / "001-demo" / "status.yaml").write_text("feature: 001-demo\n")
    before_hosts = _host_hashes(root)

    assert extension.disable(root) == "disabled"
    assert not (root / ".specify" / "extensions.yml").exists()
    assert not (root / ".claude" / "skills" / "speckit-specops-review").exists()
    assert (root / "specops.json").is_file()  # config retained
    assert (root / "specs" / "001-demo" / "status.yaml").is_file()  # ledger retained
    assert _host_hashes(root) == before_hosts  # host untouched (SC-004)
    assert migration.detect_state(root) == "absent"
    assert extension.disable(root) == "unchanged"  # idempotent


# --- T026: enable re-registers identically to a fresh install ---

def test_enable_reregisters_identically(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    extension.install(root)
    fresh = _manifest(root)

    extension.disable(root)
    extension.enable(root)

    assert extension.semantically_equal(fresh, _manifest(root))  # SC-002
    assert (root / ".claude" / "skills" / "speckit-specops-review" / "SKILL.md").is_file()


# --- T027: remove retains ledgers; --purge deletes config + ledgers ---

def test_remove_default_retains_then_purge_deletes(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    extension.install(root)
    ledger = root / "specs" / "001-demo" / "status.yaml"
    ledger.write_text("feature: 001-demo\n")
    before_hosts = _host_hashes(root)

    assert extension.remove(root) == "removed"
    assert _host_hashes(root) == before_hosts  # no host file modified (SC-004)
    assert not (root / ".specify" / "extensions.yml").exists()
    assert (root / "specops.json").is_file()  # retained by default (FR-009)
    assert ledger.is_file()

    extension.install(root)
    ledger.write_text("feature: 001-demo\n")
    assert extension.remove(root, purge=True) == "purged"
    assert not (root / "specops.json").exists()  # FR-009a
    assert not ledger.exists()


# --- T028: update is idempotent ---

def test_update_is_idempotent(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    extension.install(root)
    assert extension.update(root) == "unchanged"


def test_cli_extension_lifecycle_commands(fake_speckit_repo, compat_ok, monkeypatch):
    root = fake_speckit_repo
    monkeypatch.chdir(root)
    assert "created" in runner.invoke(app, ["extension", "install"]).output
    assert "unchanged" in runner.invoke(app, ["extension", "update"]).output
    assert "disabled" in runner.invoke(app, ["extension", "disable"]).output
    assert "created" in runner.invoke(app, ["extension", "enable"]).output
    res = runner.invoke(app, ["extension", "remove", "--purge"])
    assert res.exit_code == 0, res.output
    assert "purged" in res.output


# ===========================================================================
# Polish — interruption safety (T032, SC-007)
# ===========================================================================

def _specops_hook_count(root: Path) -> int:
    data = _manifest(root)
    return sum(
        1
        for entries in data["hooks"].values()
        for e in entries
        if e["extension"] == "specops"
    ) + sum(1 for c in data.get("commands", []) if c["extension"] == "specops")


def test_interrupted_install_completes_on_rerun(fake_speckit_repo, compat_ok, monkeypatch):
    root = fake_speckit_repo
    real = extension._atomic_write
    calls = {"n": 0}

    def flaky(path, text):
        if calls["n"] == 0:
            calls["n"] += 1
            raise RuntimeError("interrupted before manifest write")
        return real(path, text)

    monkeypatch.setattr(extension, "_atomic_write", flaky)
    with pytest.raises(RuntimeError):
        extension.install(root)
    assert not (root / ".specify" / "extensions.yml").exists()  # no partial manifest

    # re-run reaches a consistent native state, no duplicate entries
    assert extension.install(root) == "created"
    data = _manifest(root)
    for entries in data["hooks"].values():
        assert len([e for e in entries if e["extension"] == "specops"]) == 1
    assert migration.detect_state(root) == "native"


def test_interrupted_migrate_completes_on_rerun(fake_speckit_repo, compat_ok, monkeypatch):
    root = fake_speckit_repo
    _legacy_install(root)
    real = extension.install
    state = {"fail": True}

    def flaky(r):
        if state["fail"]:
            state["fail"] = False
            raise RuntimeError("interrupted during native register")
        return real(r)

    monkeypatch.setattr(extension, "install", flaky)
    with pytest.raises(RuntimeError):
        migration.migrate(root)
    # failure restored the markers
    assert any(
        "SPECOPS:BEGIN" in p.read_text()
        for p in root.glob(".claude/skills/speckit-*/SKILL.md")
    )
    # re-run completes cleanly
    assert migration.migrate(root) == "migrated"
    assert migration.detect_state(root) == "native"
    assert not (root / ".specify" / ".specops-backup").exists()


def test_interrupted_remove_completes_on_rerun(fake_speckit_repo, compat_ok, monkeypatch):
    root = fake_speckit_repo
    extension.install(root)
    orig = extension._prune_specops
    calls = {"n": 0}

    def flaky(manifest):
        if calls["n"] == 0:
            calls["n"] += 1
            raise RuntimeError("interrupted before manifest prune")
        return orig(manifest)

    monkeypatch.setattr(extension, "_prune_specops", flaky)
    with pytest.raises(RuntimeError):
        extension.remove(root)
    # command file already gone; manifest still present
    assert not (root / ".claude" / "skills" / "speckit-specops-review" / "SKILL.md").exists()
    assert (root / ".specify" / "extensions.yml").exists()

    # re-run reaches a consistent absent state
    assert extension.remove(root) in ("removed", "unchanged")
    assert not (root / ".specify" / "extensions.yml").exists()
    assert migration.detect_state(root) == "absent"


# ===========================================================================
# Review fixes — robustness (corrupt manifest, migrate rollback, bad markers)
# ===========================================================================

# --- #1: a corrupt manifest is reported cleanly, not as a raw traceback ---

def test_corrupt_manifest_reports_cleanly(fake_speckit_repo, compat_ok, monkeypatch):
    root = fake_speckit_repo
    (root / ".specify" / "extensions.yml").write_text("hooks: [unbalanced\n")

    with pytest.raises(extension.ExtensionError):
        extension.read_manifest(root)
    with pytest.raises(extension.ExtensionError):
        migration.detect_state(root)

    monkeypatch.chdir(root)
    res = runner.invoke(app, ["extension", "status"])
    assert res.exit_code == 1  # clean error boundary, not a crash


# --- #4: a corrupted legacy marker is a clean error and restores the host file ---

def test_migrate_corrupt_marker_is_clean_error_and_restores(fake_speckit_repo, compat_ok):
    from specops.errors import SpecopsError

    root = fake_speckit_repo
    _legacy_install(root)
    plan = root / ".claude" / "skills" / "speckit-plan" / "SKILL.md"
    plan.write_text(plan.read_text().replace("<!-- SPECOPS:END plan -->", ""))  # drop END
    before = plan.read_bytes()

    with pytest.raises(SpecopsError):  # InjectionError is now a SpecopsError
        migration.migrate(root)
    assert plan.read_bytes() == before  # backed-up bytes restored


# --- #2: a failed migrate rolls back SpecOps-owned artifacts it created ---

def test_migrate_rollback_removes_artifacts_created_during_failed_install(
    fake_speckit_repo, compat_ok, monkeypatch
):
    root = fake_speckit_repo
    _legacy_install(root)
    (root / "specops.json").unlink()  # simulate a legacy state without config
    assert not (root / ".specify" / "extensions.yml").exists()

    def _boom(path, text):
        raise RuntimeError("manifest write failed")

    monkeypatch.setattr(extension, "_atomic_write", _boom)
    with pytest.raises(RuntimeError):
        migration.migrate(root)

    # config created mid-install and the native manifest are both rolled back
    assert not (root / "specops.json").exists()
    assert not (root / ".specify" / "extensions.yml").exists()
    # host markers restored
    assert any(
        "SPECOPS:BEGIN" in p.read_text()
        for p in root.glob(".claude/skills/speckit-*/SKILL.md")
    )


# ---------------------------------------------------------------------------
# Feature 028 — the review command names the integration's native reviewer
# ---------------------------------------------------------------------------

_CLAUDE_REVIEW = Path(".claude/skills/speckit-specops-review/SKILL.md")


def test_install_renders_claude_native_reviewer_idempotently(fake_speckit_repo, compat_ok):
    root = fake_speckit_repo
    extension.install(root)
    first = (root / _CLAUDE_REVIEW).read_text()
    assert "/code-review" in first and "the Skill tool" in first
    extension.update(root)
    assert (root / _CLAUDE_REVIEW).read_text() == first  # FR-011: idempotent


def test_update_replaces_review_installed_by_an_older_version(fake_speckit_repo, compat_ok):
    """SC-004: an already-installed project gets the new text via the normal update."""
    root = fake_speckit_repo
    extension.install(root)
    path = root / _CLAUDE_REVIEW
    # Written as cp1252 on purpose: "…" becomes byte 0x85, invalid UTF-8. The old
    # file must be replaced, never crash the comparison (it did on Windows).
    path.write_bytes(
        "If your environment provides a native code-review capability (e.g. the "
        "`/code-review` skill in Claude Code, …), invoke it.\n".encode("cp1252")
    )
    extension.update(root)
    text = path.read_text()
    assert "If your environment provides" not in text
    assert "**Native code review (mandatory).**" in text


def test_each_integration_copy_names_only_its_own_reviewer(fake_speckit_repo, compat_ok):
    """SC-002: Claude's copy is the native variant, Gemini's the no-native variant."""
    root = fake_speckit_repo
    _add_gemini(root)
    extension.install(root)
    claude = (root / _CLAUDE_REVIEW).read_text()
    gemini = (root / ".gemini" / "commands" / "speckit-specops-review.md").read_text()
    assert "`/code-review`" in claude and "(`claude`) has no native" not in claude
    assert "(`gemini`) has no native code-review command" in gemini
    assert "/code-review" not in gemini and "native-review-not-run" not in gemini


@pytest.mark.parametrize("command", [("extension", "install"), ("init", "--non-interactive")])
def test_invalid_native_review_refuses_install_and_writes_nothing(
    fake_speckit_repo, compat_ok, command
):
    """US3-AS3 / FR-010: non-zero exit (1, the ConfigError code) and an untouched tree."""
    root = fake_speckit_repo
    bad = {"native_review": {"claude": {"effort": "ultra"}}}
    (root / "specops.json").write_text(json.dumps(bad))
    before = snapshot_tree(root)
    result = cli(root, *command)
    assert result.returncode == 1, result.stdout + result.stderr
    assert "native_review.claude.effort" in result.stdout + result.stderr
    assert snapshot_tree(root) == before


def test_update_reports_updated_when_native_review_changes(fake_speckit_repo, compat_ok):
    """A changed `native_review` rewrites the review command: not "unchanged"."""
    root = fake_speckit_repo
    extension.install(root)
    cfg = json.loads((root / "specops.json").read_text())
    cfg["native_review"] = {"claude": {"effort": "max"}}
    (root / "specops.json").write_text(json.dumps(cfg))
    assert extension.update(root) == "updated"
    assert 'args: "max ' in (root / _CLAUDE_REVIEW).read_text()
    assert extension.update(root) == "unchanged"


# ===========================================================================
# Feature 029 US1 — every integration mix, on a real Spec Kit project
# ===========================================================================

@pytest.mark.speckit
def test_install_writes_valid_toml_and_skips_none(speckit_repo, compat_ok, monkeypatch):
    monkeypatch.chdir(speckit_repo)
    res = runner.invoke(app, ["extension", "install"])
    assert res.exit_code == 0, res.output
    if has_none_integration():
        assert "none: skipped" in res.output

    review = speckit_repo / ".gemini" / "commands" / "speckit.specops.review.toml"
    if sys.version_info >= (3, 11):
        import tomllib

        data = tomllib.loads(review.read_text(encoding="utf-8"))
        assert data["prompt"] == nativereview.render_review(speckit_repo, "gemini")
        assert data["description"]


@pytest.mark.speckit
def test_install_without_a_usable_integration_changes_nothing(
    specify_bin, tmp_path, compat_ok
):
    if not has_none_integration():
        pytest.skip("this Spec Kit has no `none` integration")
    root = _speckit_project(tmp_path / "p", "none")
    before = tree_digest(root)
    with pytest.raises(extension.ExtensionError, match="none"):
        extension.install(root)
    assert tree_digest(root) == before


def test_install_removes_the_old_review_command(fake_speckit_repo, compat_ok):
    old = fake_speckit_repo / ".claude" / "skills" / "specops-review" / "SKILL.md"
    old.parent.mkdir(parents=True)
    old.write_text("old")
    extension.install(fake_speckit_repo)
    assert not old.parent.exists()
    assert (fake_speckit_repo / _CLAUDE_REVIEW).is_file()
