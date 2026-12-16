"""Moving 0.14.x projects to the extension package, on the real Spec Kit (Feature 029, US4)."""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
import yaml

from specops import doctor, extension, initializer, migration, package, specifycli, speckit, trace
from tests.conftest import (
    FakeSpecify,
    add_marker_014,
    add_native_014,
    cli,
    git,
    tree_digest,
)

pytestmark = pytest.mark.speckit


def _other_hooks(root: Path) -> dict[str, list]:
    data = yaml.safe_load((root / ".specify" / "extensions.yml").read_text(encoding="utf-8"))
    hooks = {
        point: [e for e in entries if e["extension"] != "specops"]
        for point, entries in data["hooks"].items()
    }
    return {point: entries for point, entries in hooks.items() if entries}


def test_migration_keeps_everything_that_is_not_the_old_layout(
    old_project: tuple[Path, str, dict], monkeypatch: pytest.MonkeyPatch
) -> None:
    """SC-005, SC-008, SC-011."""
    root, state, clean = old_project
    for name in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")
    assert extension.detect_state(root) == state
    before, hooks = tree_digest(root), _other_hooks(root)

    assert migration.migrate(root) == "migrated"

    after = tree_digest(root)
    assert extension.detect_state(root) == "package"
    assert after["specops.json"] == before["specops.json"]
    assert after["specs/001-demo/status.yaml"] == before["specs/001-demo/status.yaml"]
    assert _other_hooks(root) == hooks
    # Prompts, templates and the other extension are what they were before SpecOps came.
    spec_kit_state = {
        ".specify/extensions.yml", ".specify/extensions/.registry",
        ".specify/workflows/workflow-registry.json",
    }
    assert {p for p in clean if after.get(p) != clean[p]} <= spec_kit_state

    assert not [p for p in after if re.search(r"(^|/)specops[-.]review", p)]
    data = yaml.safe_load((root / ".specify" / "extensions.yml").read_text(encoding="utf-8"))
    assert "commands" not in data
    assert "specops" not in data
    assert extension.uncovered_integrations(root) == []
    assert extension.registered_workflows(root) == ["specops", "specops-lite"]
    assert migration.migrate(root) == "already on the package"
    assert tree_digest(root) == after


def test_a_failure_at_any_step_restores_the_project(
    old_project: tuple[Path, str, dict], flaky_specify: FakeSpecify
) -> None:
    """SC-006."""
    root, _, _ = old_project
    before = tree_digest(root)
    for step in range(20):
        flaky_specify.calls.clear()
        flaky_specify.fail_at = step
        try:
            migration.migrate(root)
        except specifycli.SpecifyError:
            assert tree_digest(root) == before, f"after failing call {step}"
        else:
            break
    assert step >= 5
    assert extension.detect_state(root) == "package"


def test_a_failure_restores_the_review_file_of_a_removed_integration(
    speckit_repo: Path, flaky_specify: FakeSpecify
) -> None:
    add_native_014(speckit_repo)
    review = speckit_repo / ".github" / "prompts" / "specops.review.prompt.md"
    review.parent.mkdir(parents=True)
    review.write_text("old")
    manifest = speckit_repo / ".specify" / "extensions.yml"
    data = yaml.safe_load(manifest.read_text(encoding="utf-8"))
    data["commands"].append(
        {"extension": "specops", "path": review.relative_to(speckit_repo).as_posix()}
    )
    manifest.write_text(yaml.safe_dump(data), encoding="utf-8")
    before = tree_digest(speckit_repo)
    flaky_specify.fail_at = len(flaky_specify.calls)
    with pytest.raises(specifycli.SpecifyError):
        migration.migrate(speckit_repo)
    assert tree_digest(speckit_repo) == before


def test_old_layout_is_refused_by_init_and_reported_by_doctor(
    old_project: tuple[Path, str, dict]
) -> None:
    root, state, _ = old_project
    before = tree_digest(root)
    result = cli(root, "init", "--non-interactive")
    assert result.returncode == 1
    assert "specops extension migrate" in result.stderr
    assert f"installation: {state}" in cli(root, "extension", "status").stdout

    report = json.loads(cli(root, "doctor", "--json").stdout)
    domains = {d["domain"]: d["findings"] for d in report["domains"]}
    legacy = domains["legacy_artifacts"][0]
    assert state in legacy["message"]
    assert legacy["next_action_code"] == doctor.NA_MIGRATE_LEGACY
    if "native" in state:  # 0.14.x installed workflows Spec Kit rejects
        codes = {
            f["next_action_code"] for f in domains["cli_extension"] if "workflow" in f["id"]
        }
        assert codes == {doctor.NA_MIGRATE_LEGACY}
    assert tree_digest(root) == before


def test_package_added_over_the_old_manifest_is_finished(speckit_repo: Path) -> None:
    """Spec Kit replaces the hooks and leaves the rest of the 0.14.x manifest behind."""
    extension.install(speckit_repo)
    add_native_014(speckit_repo)
    assert extension.detect_state(speckit_repo) == "package+native"
    assert migration.migrate(speckit_repo) == "migrated"
    assert extension.detect_state(speckit_repo) == "package"


def test_cli_migrate(speckit_repo: Path) -> None:
    result = cli(speckit_repo, "extension", "migrate")
    assert result.returncode == 1
    assert "specops init" in result.stderr
    add_native_014(speckit_repo)
    result = cli(speckit_repo, "extension", "migrate")
    assert result.returncode == 0, result.stderr
    assert "extension migrate: migrated" in result.stdout


def test_work_in_progress_continues_after_migrating(speckit_repo: Path) -> None:
    """Scenario 6: the ledger goes on from where it was."""
    add_native_014(speckit_repo)
    feature = speckit_repo / "specs" / "001-demo"
    feature.mkdir(parents=True)
    (speckit_repo / ".specify" / "feature.json").write_text(
        json.dumps({"feature_directory": "specs/001-demo"})
    )
    (feature / "spec.md").write_text("# Spec\n\n- **SC-001**: measurable.\n")
    (feature / "plan.md").write_text("# Plan\n")
    (feature / "tasks.md").write_text("# Tasks\n\n- [ ] T001 Do it [SC-001]\n")
    phases = [("status", "transition-phase", p) for p in ("PLAN", "TASKS", "IMPLEMENT")]
    for args in (("status", "init-spec"), *phases, ("status", "start-task", "T001")):
        result = cli(speckit_repo, *args)
        assert result.returncode == 0, result.stderr
    migration.migrate(speckit_repo)
    result = cli(
        speckit_repo, "status", "complete-task", "T001", "--evidence", "CLI_LOG:checked"
    )
    assert result.returncode == 0, result.stderr


def _unexplained(root: Path) -> list[str]:
    """Paths the drift gate rejects, after committing everything."""
    git(root, "add", "-A")
    git(root, "commit", "-m", "chore: SpecOps")
    rejected = [p["path"] for p in trace.classify(root).paths if p["class"] == trace.UNEXPLAINED]
    result = cli(root, "preflight")
    assert result.returncode == (1 if rejected else 0), result.stdout + result.stderr
    return rejected


@pytest.mark.parametrize("layout", ["native", "legacy"])
def test_migrating_and_updating_mid_feature_passes_the_drift_gate(
    speckit_repo: Path, monkeypatch: pytest.MonkeyPatch, layout: str
) -> None:
    """FR-034. Prompts that lose an injected block are Spec Kit's, so they still count."""
    root = speckit_repo
    (add_native_014 if layout == "native" else add_marker_014)(root)
    (root / "specops.json").write_text(
        json.dumps({"test_command": "git --version", "lint_command": ""})
    )
    feature = root / "specs" / "001-demo"
    feature.mkdir(parents=True)
    (root / ".specify" / "feature.json").write_text(
        json.dumps({"feature_directory": "specs/001-demo"})
    )
    (feature / "spec.md").write_text("# Spec\n\n- **SC-001**: measurable.\n")
    (feature / "plan.md").write_text("# Plan\n\n- `src/a.py` (create)\n")
    (feature / "tasks.md").write_text("# Tasks\n\n- [ ] T001 Do it in src/a.py [SC-001]\n")
    git(root, "add", "-A")
    git(root, "commit", "-m", "plan")
    phases = [("status", "transition-phase", p) for p in ("PLAN", "TASKS", "IMPLEMENT")]
    for args in (("status", "init-spec"), *phases, ("status", "start-task", "T001")):
        assert cli(root, *args).returncode == 0
    (root / "src").mkdir()
    (root / "src" / "a.py").write_text("A = 1\n")
    assert _unexplained(root) == []

    migration.migrate(root)
    prompts = [p.relative_to(root).as_posix() for p in speckit.host_prompt_paths(root)]
    assert sorted(_unexplained(root)) == (sorted(prompts) if layout == "legacy" else [])
    if layout == "legacy":
        for prompt in prompts:
            result = cli(root, "trace", "acknowledge", prompt, "--out-of-feature",
                         "--reason", "SpecOps migration")
            assert result.returncode == 0, result.stderr

    original = package.step_text
    monkeypatch.setattr(package, "step_text", lambda point: f"{original(point)}\nNEW RULE\n")
    assert extension.update(root) == "updated"
    assert _unexplained(root) == []


def test_corrupt_block_is_a_clean_error_and_changes_nothing(
    old_project: tuple[Path, str, dict]
) -> None:
    root, state, _ = old_project
    prompt = root / ".claude" / "skills" / "speckit-tasks" / "SKILL.md"
    prompt.write_bytes(prompt.read_bytes() + b"\n<!-- SPECOPS:BEGIN broken v1 -->\n")
    before = tree_digest(root)
    with pytest.raises(initializer.InjectionError):
        migration.migrate(root)
    assert tree_digest(root) == before


def test_old_speckit_is_refused_with_the_downgrade(
    old_project: tuple[Path, str, dict], monkeypatch: pytest.MonkeyPatch
) -> None:
    root, _, _ = old_project
    monkeypatch.setattr(specifycli, "version", lambda: "0.12.0")
    before = tree_digest(root)
    with pytest.raises(extension.ExtensionError) as exc:
        migration.migrate(root)
    assert "speckit-specops<0.15" in exc.value.message
    assert tree_digest(root) == before


def test_unreadable_marker_is_refused_not_reported_as_migrated(speckit_repo: Path) -> None:
    prompt = speckit_repo / ".claude" / "skills" / "speckit-plan" / "SKILL.md"
    prompt.write_text(
        prompt.read_text()
        + "\n<!-- SPECOPS:BEGIN lite v1 -->\nx\n<!-- SPECOPS:END lite -->\n"
        + "\n<!-- SPECOPS:BEGIN plan -->\nx\n"  # no version
    )
    before = tree_digest(speckit_repo)
    with pytest.raises(initializer.InjectionError, match="speckit-plan"):
        migration.migrate(speckit_repo)
    assert tree_digest(speckit_repo) == before
