"""Unit tests for the pieces of the migration to the extension package (Feature 029)."""
from __future__ import annotations

from pathlib import Path

import yaml

from specops import migration

_OLD_HOOK = {"extension": "specops", "prompt": "directive"}


def _manifest(root: Path) -> Path:
    return root / ".specify" / "extensions.yml"


def test_strip_removes_every_block_and_keeps_the_rest(tmp_path: Path) -> None:
    host = tmp_path / "plan.md"
    host.write_text(
        "# Plan prompt\n\nBody.\n"
        "\n<!-- SPECOPS:BEGIN lite v1 -->\nA\n<!-- SPECOPS:END lite -->\n"
        "\n<!-- SPECOPS:BEGIN plan v1 -->\nB\n<!-- SPECOPS:END plan -->\n"
    )
    migration._strip_blocks(host)
    assert host.read_text() == "# Plan prompt\n\nBody.\n"


def test_clean_manifest_keeps_other_owners_and_registered_hooks(fake_speckit_repo: Path) -> None:
    git_hook = {"extension": "git", "command": "speckit.git.commit"}
    package_hook = {"extension": "specops", "command": "speckit.specops.tasks"}
    git_command = {"extension": "git", "id": "x"}
    _manifest(fake_speckit_repo).write_text(yaml.safe_dump({
        "installed": ["git"],
        "hooks": {
            "before_plan": [git_hook, _OLD_HOOK], "after_tasks": [_OLD_HOOK, package_hook],
            "after_clarify": [_OLD_HOOK],
        },
        "commands": [{"extension": "specops", "id": "specops-review"}, git_command],
        "specops": {"cli_compat": {}},
    }))
    migration._clean_manifest(fake_speckit_repo)
    assert yaml.safe_load(_manifest(fake_speckit_repo).read_text()) == {
        "installed": ["git"],
        "hooks": {"before_plan": [git_hook], "after_tasks": [package_hook]},
        "commands": [git_command],
    }


def test_clean_manifest_deletes_a_file_that_was_only_ours(fake_speckit_repo: Path) -> None:
    _manifest(fake_speckit_repo).write_text(yaml.safe_dump({
        "hooks": {"before_plan": [_OLD_HOOK]}, "specops": {},
    }))
    migration._clean_manifest(fake_speckit_repo)
    assert not _manifest(fake_speckit_repo).exists()


def test_manifest_paths_cannot_reach_other_files(fake_speckit_repo: Path) -> None:
    """The manifest is committed, so its paths are not trusted."""
    outside = fake_speckit_repo.parent / "specops-outside.md"
    outside.write_text("not ours")
    source = fake_speckit_repo / "src" / "specops" / "review.py"
    source.parent.mkdir(parents=True)
    source.write_text("the project's own code")
    _manifest(fake_speckit_repo).write_text(yaml.safe_dump({"commands": [
        {"extension": "specops", "path": "../specops-outside.md"},
        {"extension": "specops", "path": "README.md"},
        {"extension": "specops", "path": "src/specops/review.py"},
        {"extension": "specops", "path": str(outside)},
    ]}))
    assert migration._old_review_files(fake_speckit_repo) == []


def test_old_review_files_are_found_in_both_layouts(fake_speckit_repo: Path) -> None:
    skill = fake_speckit_repo / ".claude" / "skills" / "specops-review" / "SKILL.md"
    prompt = fake_speckit_repo / ".github" / "prompts" / "specops.review.prompt.md"
    for path in (skill, prompt):
        path.parent.mkdir(parents=True)
        path.write_text("old")
    _manifest(fake_speckit_repo).write_text(yaml.safe_dump({"commands": [
        {"extension": "specops", "path": ".github/prompts/specops.review.prompt.md"},
    ]}))
    assert set(migration._old_review_files(fake_speckit_repo)) == {skill, prompt}
