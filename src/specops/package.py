"""Build the SpecOps extension package that Spec Kit installs (Feature 029).

The package is the delivery vehicle of the Principle IV directives. The user keeps typing
Spec Kit's commands: each lifecycle hook makes the agent run one internal command, which
points it to the directive of that hook. The review is the only command meant for people.
Layout and contents: ``specs/029-speckit-extension-package/contracts/``.
"""
from __future__ import annotations

import importlib.metadata
import json
import shutil
import sys
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import yaml

from specops import __version__, compat, fsutil, nativereview, specifycli

EXTENSION_ID = "specops"
WORKFLOW_IDS = ("specops", "specops-lite")

_TEMPLATES = Path(__file__).parent / "templates"
# Where the steps are in a project, as Spec Kit installs the package.
_STEPS_DIR = f".specify/extensions/{EXTENSION_ID}/steps"
_REPOSITORY = "https://github.com/paulo2nd/specops"
_DESCRIPTION = (
    "Auditable execution ledger, deterministic gates and a structured review cycle "
    "for the Spec Kit lifecycle."
)


# The only two commands. Adding one puts it in the user's menu, in every integration.
STEP = f"speckit.{EXTENSION_ID}.step"
REVIEW = f"speckit.{EXTENSION_ID}.review"
COMMANDS = {
    STEP: "Internal - runs by itself from Spec Kit hooks. Do not call it by hand.",
    REVIEW: "SpecOps semantic review — deterministic gate audit plus a mandatory code review "
            "of the effective diff",
}

# Hook point -> directive template. Each becomes `steps/<hook point>.md`, which the agent
# reads when the hook invokes STEP. Every hook is mandatory: Spec Kit only suggests an
# optional one to the user, and SpecOps must act without being called.
# `/speckit.taskstoissues` deliberately has NO entry: it is verified read-only with respect
# to ledger state (Feature 022, US3) — guarded by test_taskstoissues_readonly.
STEPS = {
    "before_specify": "lite",
    "after_specify": "specify",
    "after_clarify": "clarify",
    "after_checklist": "checklist",
    "before_plan": "plan",
    "after_tasks": "tasks",
    "after_analyze": "analyze",
    "before_converge": "converge-pre",
    "after_converge": "converge",
    "before_implement": "implement",  # not after: these rules govern how every task is done
    "after_implement": "implement-done",
}


def manifest() -> dict[str, Any]:
    """Return the ``extension.yml`` document."""
    return {
        "schema_version": "1.0",
        "extension": {
            "id": EXTENSION_ID,
            "name": "SpecOps",
            "version": __version__,
            "description": _DESCRIPTION,
            "category": "process",
            "effect": "read-write",
            "author": "Paulo Segundo",
            "repository": _REPOSITORY,
            "homepage": _REPOSITORY,
            "license": "MIT",
        },
        "requires": {
            "speckit_version": f">={specifycli.MIN_VERSION}",
            "tools": [
                {"name": "specops", "version": f">={__version__}", "required": True},
                {"name": "git", "required": True},
            ],
        },
        "provides": {
            "commands": [
                {"name": name, "file": f"commands/{name}.md", "description": description}
                for name, description in COMMANDS.items()
            ],
        },
        "hooks": {
            point: {
                "command": STEP, "optional": False,
                "description": f"SpecOps rules for {point}: {_STEPS_DIR}/{point}.md",
            }
            for point in STEPS
        },
        "tags": ["workflow", "governance", "review", "traceability"],
    }


def manifest_text() -> str:
    """Return ``extension.yml`` as YAML."""
    return yaml.safe_dump(manifest(), sort_keys=False, allow_unicode=True, width=100)


def step_text(point: str) -> str:
    """Return the rules the agent follows at hook *point*."""
    path = _TEMPLATES / "directives" / f"{STEPS[point]}.md"
    return path.read_text(encoding="utf-8").strip() + "\n"


def command_text(name: str, root: Path | None = None) -> str:
    """Return the file content of a command: frontmatter, setup check, then its body."""
    if name == REVIEW:
        body = nativereview.render_review(root)
    else:
        steps = "\n".join(f"   - `{point}.md`" for point in STEPS)
        body = fsutil.render_template(
            (_TEMPLATES / "step.md").read_text(encoding="utf-8"), {"steps": steps}
        )
    setup = (_TEMPLATES / "setup-check.md").read_text(encoding="utf-8").strip()
    description = json.dumps(COMMANDS[name], ensure_ascii=False)
    return f"---\ndescription: {description}\n---\n\n{setup}\n\n{body.strip()}\n"


def build(dest: Path, root: Path | None = None) -> None:
    """Write the whole package into the new directory *dest*.

    *root* is the project whose ``native_review`` settings apply to the review command;
    None builds the neutral package of the release archive. Raises
    :class:`config.ConfigError` on invalid settings.
    """
    texts = {name: command_text(name, root) for name in COMMANDS}  # validate before writing
    (dest / "commands").mkdir(parents=True)
    for name, text in texts.items():
        _write(dest / "commands" / f"{name}.md", text)
    (dest / "steps").mkdir()
    for point in STEPS:
        _write(dest / "steps" / f"{point}.md", step_text(point))
    for workflow_id in WORKFLOW_IDS:
        target = dest / "workflows" / workflow_id / "workflow.yml"
        target.parent.mkdir(parents=True)
        shutil.copyfile(_TEMPLATES / "workflows" / workflow_id / "workflow.yml", target)
    shutil.copyfile(_TEMPLATES / "extension-readme.md", dest / "README.md")
    licence = importlib.metadata.distribution(compat.PACKAGE_NAME).read_text("licenses/LICENSE")
    if licence:
        _write(dest / "LICENSE", licence)
    _write(dest / "extension.yml", manifest_text())


def _write(path: Path, text: str) -> None:
    # Same bytes on every platform, so an installed copy can be compared with a new build.
    path.write_bytes(text.encode("utf-8"))


def build_archive(dest: Path) -> None:
    """Write the neutral package as a zip Spec Kit can install from a URL (FR-028).

    ``extension.yml`` sits at the top level, where Spec Kit looks for it, and timestamps
    are fixed, so the same version always gives the same file.
    """
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / EXTENSION_ID
        build(source)
        with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as archive:
            for path in sorted(p for p in source.rglob("*") if p.is_file()):
                info = zipfile.ZipInfo(path.relative_to(source).as_posix(), (1980, 1, 1, 0, 0, 0))
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = 0o644 << 16
                archive.writestr(info, path.read_bytes())


# python -m specops.package <file.zip>      the release archive (release job)
# python -m specops.package <extension.yml> the manifest the repository must contain for
#                                           Spec Kit's community catalog
if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m specops.package <file.zip | extension.yml>")
    target = Path(sys.argv[1])
    if target.suffix == ".yml":
        _write(target, manifest_text())
    else:
        build_archive(target)
