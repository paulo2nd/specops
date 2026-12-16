"""SpecOps against the real Spec Kit engine (Feature 029).

Every test runs the real `specify` executable in a throwaway project. CI runs the module
at the 0.15.1 floor and at the latest release; `SPECOPS_REQUIRE_SPECKIT=1` there turns a
missing `specify` into a failure, so none of this can be skipped silently.
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest
import yaml

from specops import extension, package, specifycli, speckit
from tests.conftest import _speckit_project, cli, has_none_integration, tree_digest

pytestmark = pytest.mark.speckit

WORKFLOWS = Path(specifycli.__file__).parent / "templates" / "workflows"


def _validate(tmp_path: Path, source: Path) -> None:
    """`specify workflow add` runs Spec Kit's own `validate_workflow` before installing."""
    (tmp_path / ".specify").mkdir()
    specifycli.run(tmp_path, "workflow", "add", "--dev", str(source))


@pytest.mark.parametrize("workflow_id", ["specops", "specops-lite"])
def test_shipped_workflow_passes_speckit_validation(
    specify_bin: str, tmp_path: Path, workflow_id: str
) -> None:
    """SC-001: zero validation errors, at whichever Spec Kit version is under test."""
    _validate(tmp_path, WORKFLOWS / workflow_id)


def test_the_validator_really_validates(specify_bin: str, tmp_path: Path) -> None:
    """Guards the test above: the 0.14.x gate definition must be rejected."""
    text = (WORKFLOWS / "specops" / "workflow.yml").read_text(encoding="utf-8")
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "workflow.yml").write_text(
        text.replace("    on_reject: skip\n", "", 1), encoding="utf-8"
    )
    with pytest.raises(specifycli.SpecifyError, match="clarify-gate"):
        _validate(tmp_path, broken)


@pytest.mark.skipif(sys.platform == "win32", reason="needs a pseudo-terminal")
def test_abort_ends_the_lite_workflow(speckit_repo: Path, specify_bin: str) -> None:
    """SC-003: the stop option ends the run before any later step executes."""
    import pty

    specifycli.run(speckit_repo, "workflow", "add", "--dev", str(WORKFLOWS / "specops-lite"))
    terminal, stdin = pty.openpty()  # the gate only prompts on a terminal
    os.write(terminal, b"2\n")  # [1] confirm  [2] abort
    result = subprocess.run(
        [specify_bin, "workflow", "run", "specops-lite", "-i", "change=fix a typo"],
        cwd=speckit_repo, stdin=stdin, capture_output=True, text=True, timeout=60,
    )
    os.close(stdin)
    os.close(terminal)
    assert "aborted" in result.stdout, result.stdout + result.stderr
    assert "lane-start" not in result.stdout
    assert not list(speckit_repo.rglob("lane.yaml"))


# ---------------------------------------------------------------------------
# The installed package (US2)
# ---------------------------------------------------------------------------

def _dead_network(monkeypatch: pytest.MonkeyPatch) -> None:
    """Any connection attempt fails at once: installation must work offline (SC-008)."""
    for name in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy"):
        monkeypatch.setenv(name, "http://127.0.0.1:9")


def _specops_hooks(root: Path) -> dict[str, dict]:
    data = yaml.safe_load((root / ".specify" / "extensions.yml").read_text(encoding="utf-8"))
    return {
        point: entry for point, entries in data["hooks"].items()
        for entry in entries if entry["extension"] == "specops"
    }


def _command_files(root: Path, command: str) -> dict[str, Path]:
    return {
        "claude": root / ".claude" / "skills" / command.replace(".", "-") / "SKILL.md",
        "gemini": root / ".gemini" / "commands" / f"{command}.toml",
    }


def test_install_registers_every_command_in_every_integration(
    speckit_repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """SC-002, SC-004, SC-008."""
    _dead_network(monkeypatch)
    result = extension.install(speckit_repo)
    assert (result.status, result.covered) == ("created", ["claude", "gemini"])
    assert result.skipped == (["none"] if has_none_integration() else [])

    hooks = _specops_hooks(speckit_repo)
    assert len(hooks) == 11
    assert {h["command"] for h in hooks.values()} == {package.STEP}
    assert not any(h["optional"] for h in hooks.values())
    for command in package.COMMANDS:
        for path in _command_files(speckit_repo, command).values():
            assert path.is_file() and not path.is_symlink(), path  # symlinks break on Windows

    assert "SpecOps" in specifycli.run(speckit_repo, "extension", "list")
    assert "Integration status: OK" in specifycli.run(speckit_repo, "integration", "status")
    assert speckit.default_integration(speckit_repo) == "claude"
    assert extension.registered_workflows(speckit_repo) == ["specops", "specops-lite"]


def test_installed_text_is_the_packaged_text(speckit_repo: Path) -> None:
    """FR-013/FR-007: the step command reaches each format, and the rules are unmodified."""
    extension.install(speckit_repo)
    for point in package.STEPS:
        rules = extension.package_dir(speckit_repo) / "steps" / f"{point}.md"
        assert rules.read_text(encoding="utf-8") == package.step_text(point)
    files = _command_files(speckit_repo, package.STEP)
    path = ".specify/extensions/specops/steps/<hook point>.md"
    assert path in files["claude"].read_text(encoding="utf-8")
    if sys.version_info >= (3, 11):
        import tomllib

        data = tomllib.loads(files["gemini"].read_text(encoding="utf-8"))
        assert path in data["prompt"]


def test_install_changes_no_existing_file(speckit_repo: Path) -> None:
    """Includes file modes: Spec Kit 0.15.1 drops its scripts' executable bit."""
    before = tree_digest(speckit_repo)
    extension.install(speckit_repo)
    after = tree_digest(speckit_repo)
    changed = {p for p in before if after.get(p) != before[p]}
    assert changed <= {".specify/workflows/workflow-registry.json"}


def test_second_install_is_unchanged(speckit_repo: Path) -> None:
    extension.install(speckit_repo)
    before = tree_digest(speckit_repo)
    assert extension.install(speckit_repo).status == "unchanged"
    assert tree_digest(speckit_repo) == before


def test_review_is_right_in_each_integration_after_a_switch(speckit_repo: Path) -> None:
    """SC-010: `integration use` rewrites the commands from the package."""
    extension.install(speckit_repo)
    specifycli.run(speckit_repo, "integration", "use", "gemini")
    for integration, path in _command_files(speckit_repo, "speckit.specops.review").items():
        text = path.read_text(encoding="utf-8")
        assert f"Your integration is `{integration}`." in text
        assert "__AGENT__" not in text


def test_skills_mode_integration_is_covered(speckit_repo: Path) -> None:
    """Spec Kit records integrations in `--skills` mode differently."""
    specifycli.run(
        speckit_repo, "integration", "install", "copilot", "--force",
        "--integration-options=--skills",
    )
    assert "copilot" in extension.install(speckit_repo).covered
    review = speckit_repo / ".github" / "skills" / "speckit-specops-review" / "SKILL.md"
    assert "Your integration is `copilot`." in review.read_text(encoding="utf-8")
    assert extension.install(speckit_repo).status == "unchanged"


def test_copilot_with_its_default_options(specify_bin: str, tmp_path: Path) -> None:
    """Spec Kit 1.x puts Copilot in skills mode without recording any option."""
    root = _speckit_project(tmp_path / "copilot", "copilot")
    assert extension.install(root).covered == ["copilot"]
    assert extension.install(root).status == "unchanged"
    # The shared skills list must not make an integration added later look covered.
    specifycli.run(root, "integration", "install", "codex", "--force")
    assert extension.uncovered_integrations(root) == ["codex"]
    assert extension.update(root) == "updated"
    assert extension.uncovered_integrations(root) == []


def test_other_extensions_are_left_alone(speckit_repo: Path) -> None:
    specifycli.run(speckit_repo, "extension", "add", "git")
    before = tree_digest(speckit_repo)
    hooks = yaml.safe_load((speckit_repo / ".specify" / "extensions.yml").read_text())["hooks"]
    extension.install(speckit_repo)
    after = tree_digest(speckit_repo)
    assert all(after[p] == before[p] for p in before if "git" in p)
    now = yaml.safe_load((speckit_repo / ".specify" / "extensions.yml").read_text())["hooks"]
    for point, entries in hooks.items():
        assert [e for e in now[point] if e["extension"] != "specops"] == entries


def test_no_machine_path_is_committed(speckit_repo: Path) -> None:
    """Projects commit `.specify/`: the workflow source must not name a home folder."""
    extension.install(speckit_repo)
    registry = json.loads(
        (speckit_repo / ".specify" / "workflows" / "workflow-registry.json").read_text()
    )
    for workflow_id in package.WORKFLOW_IDS:
        # Spec Kit records it with the separator of the platform.
        source = registry["workflows"][workflow_id]["source"].replace("\\", "/")
        assert source == f".specify/extensions/specops/workflows/{workflow_id}"


def test_project_without_usable_integration_is_refused(
    specify_bin: str, tmp_path: Path
) -> None:
    if not has_none_integration():
        pytest.skip("this Spec Kit has no `none` integration")
    root = _speckit_project(tmp_path / "only-none", "none")
    before = tree_digest(root)
    with pytest.raises(extension.ExtensionError, match="none"):
        extension.install(root)
    assert tree_digest(root) == before


def test_each_integration_gets_only_the_review_and_the_step(speckit_repo: Path) -> None:
    """SC-011, and nothing else in the user's menu."""
    extension.install(speckit_repo)
    added = [p for p in tree_digest(speckit_repo)
             if "specops" in p and p != "specops.json" and not p.startswith(".specify/")]
    assert sorted(added) == [
        ".claude/skills/speckit-specops-review/SKILL.md",
        ".claude/skills/speckit-specops-step/SKILL.md",
        ".gemini/commands/speckit.specops.review.toml",
        ".gemini/commands/speckit.specops.step.toml",
    ]



# ---------------------------------------------------------------------------
# The release archive, installed directly through Spec Kit (US6)
# ---------------------------------------------------------------------------

def test_archive_installs_from_a_url_and_init_finishes_the_setup(
    speckit_repo: Path, specify_bin: str, tmp_path: Path
) -> None:
    """SC-012, and the second entry point the catalog gives (FR-030)."""
    served = tmp_path / "served"
    served.mkdir()
    package.build_archive(served / "specops.zip")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(served))
    with http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/specops.zip"
        result = subprocess.run(
            [specify_bin, "extension", "add", "specops", "--from", url],
            cwd=speckit_repo, input="y\n", capture_output=True, encoding="utf-8",
            env={**os.environ, "NO_PROXY": "127.0.0.1", "PYTHONIOENCODING": "utf-8"},
        )
        server.shutdown()
    assert result.returncode == 0, result.stdout + result.stderr
    assert extension.detect_state(speckit_repo) == "package"

    def finding_ids() -> set[str]:
        report = json.loads(cli(speckit_repo, "doctor", "--json").stdout)
        return {f["id"] for d in report["domains"] for f in d["findings"]}

    assert {"setup-unfinished", "coverage-gemini"} <= finding_ids()
    skill = _command_files(speckit_repo, package.STEP)["claude"]
    assert "Setup check." in skill.read_text(encoding="utf-8")

    assert extension.install(speckit_repo).status == "updated"
    assert not {"setup-unfinished", "coverage-gemini"} & finding_ids()
