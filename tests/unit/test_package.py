"""The extension package matches its contract (Feature 029, contracts/extension-package.md)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from specops import __version__, package, specifycli
from tests.conftest import tree_digest

# Hook point → (command, optional): exactly the points 0.14.x registered.
HOOKS = {
    "before_specify": ("speckit.specops.lite", True),
    "after_specify": ("speckit.specops.specify", True),
    "after_clarify": ("speckit.specops.clarify", False),
    "after_checklist": ("speckit.specops.checklist", False),
    "before_plan": ("speckit.specops.plan", False),
    "after_tasks": ("speckit.specops.tasks", False),
    "after_analyze": ("speckit.specops.analyze", False),
    "before_converge": ("speckit.specops.converge-pre", False),
    "after_converge": ("speckit.specops.converge", False),
    "after_implement": ("speckit.specops.implement", False),
}


@pytest.fixture()
def built(tmp_path: Path) -> Path:
    dest = tmp_path / "specops"
    package.build(dest)
    return dest


def _manifest(built: Path) -> dict:
    return yaml.safe_load((built / "extension.yml").read_text(encoding="utf-8"))


def test_manifest_identity_and_requirements(built: Path) -> None:
    data = _manifest(built)
    assert data["schema_version"] == "1.0"
    assert data["extension"]["id"] == "specops"
    assert data["extension"]["version"] == __version__
    assert len(data["extension"]["description"]) < 200
    assert data["requires"]["speckit_version"] == f">={specifycli.MIN_VERSION}"
    tools = {t["name"]: t for t in data["requires"]["tools"]}
    assert tools["specops"] == {
        "name": "specops", "version": f">={__version__}", "required": True,
    }
    assert tools["git"]["required"] is True


def test_every_hook_names_a_packaged_command_and_carries_no_prompt(built: Path) -> None:
    """FR-012: no directive may depend on the hook's prompt text."""
    data = _manifest(built)
    assert {
        point: (hook["command"], hook["optional"]) for point, hook in data["hooks"].items()
    } == HOOKS
    assert all("prompt" not in hook for hook in data["hooks"].values())
    names = {c["name"] for c in data["provides"]["commands"]}
    assert names == {command for command, _ in HOOKS.values()} | {"speckit.specops.review"}


def test_every_command_file_holds_setup_check_then_its_directive(built: Path) -> None:
    """FR-013/FR-029: same single source as before, behind the setup check."""
    for command in _manifest(built)["provides"]["commands"]:
        text = (built / command["file"]).read_text(encoding="utf-8")
        frontmatter = yaml.safe_load(text.split("---\n")[1])
        assert frontmatter["description"] == command["description"]
        setup = text.index("**Setup check.**")
        stem = command["name"].rsplit(".", 1)[1]
        if stem != "review":
            assert setup < text.index(package.directive(stem)[:60])
            assert package.directive(stem) in text


def test_package_ships_workflows_readme_and_licence(built: Path) -> None:
    files = {f.relative_to(built).as_posix() for f in built.rglob("*") if f.is_file()}
    assert {
        "workflows/specops/workflow.yml", "workflows/specops-lite/workflow.yml",
        "README.md", "LICENSE",
    } <= files
    assert len([f for f in files if f.startswith("commands/")]) == 11


def test_agent_token_appears_once_in_the_review_only(built: Path) -> None:
    """Spec Kit replaces `__AGENT__` wherever it is; only Step 3a may use it."""
    counts = {
        f.stem: f.read_text(encoding="utf-8").count("__AGENT__")
        for f in (built / "commands").iterdir()
    }
    assert counts.pop("speckit.specops.review") == 1
    assert not any(counts.values())


def test_two_builds_are_identical(built: Path, tmp_path: Path) -> None:
    package.build(tmp_path / "again")
    assert tree_digest(tmp_path / "again") == tree_digest(built)


def test_no_unfilled_placeholder(built: Path) -> None:
    for f in (built / "commands").iterdir():
        text = f.read_text(encoding="utf-8")
        assert not re.search(r"\{\{(native_review|version)\}\}", text), f.name


# --- one name for the review command (US3) -----------------------------------------

_REPO = Path(__file__).resolve().parents[2]
# The old names, not preceded by the `speckit` namespace.
_OLD_REVIEW = re.compile(r"(?<!speckit-)\bspecops-review\b|(?<!speckit\.)(?<!\w)specops\.review\b")


def test_package_never_names_the_old_review_command(built: Path) -> None:
    for f in built.rglob("*"):
        if f.is_file():
            assert not _OLD_REVIEW.search(f.read_text(encoding="utf-8")), f.name


@pytest.mark.parametrize("document", ["README.md", "README.pt-br.md", "docs/commands.md"])
def test_documents_name_the_old_review_command_only_for_migration(document: str) -> None:
    text = (_REPO / document).read_text(encoding="utf-8")
    for match in _OLD_REVIEW.finditer(text):
        around = text[max(0, match.start() - 400):match.end() + 400]
        assert "specops extension migrate" in around, around
