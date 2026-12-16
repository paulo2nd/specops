"""Build the SpecOps extension package that Spec Kit installs (Feature 029).

The package is the delivery vehicle of the Principle IV directives: one registered command
per directive, plus the review command, and one lifecycle hook per directive that names its
command. Layout and contents: ``specs/029-speckit-extension-package/contracts/``.
"""
from __future__ import annotations

import importlib.metadata
import json
import shutil
import sys
import tempfile
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from specops import __version__, compat, nativereview, specifycli

EXTENSION_ID = "specops"
WORKFLOW_IDS = ("specops", "specops-lite")

_TEMPLATES = Path(__file__).parent / "templates"
_REPOSITORY = "https://github.com/paulo2nd/specops"
_DESCRIPTION = (
    "Auditable execution ledger, deterministic gates and a structured review cycle "
    "for the Spec Kit lifecycle."
)


@dataclass(frozen=True)
class Command:
    """One command of the package and, for a directive, the hook that invokes it."""

    stem: str
    description: str
    hook: str | None = None
    optional: bool = False

    @property
    def name(self) -> str:
        return f"speckit.{EXTENSION_ID}.{self.stem}"


# `/speckit.taskstoissues` deliberately has NO entry: it is verified read-only with respect
# to ledger state (Feature 022, US3) — guarded by test_taskstoissues_readonly.
COMMANDS: tuple[Command, ...] = (
    Command("lite", "SpecOps lightweight-lane recognition (propose the lite lane for small "
                    "reversible changes)", "before_specify", optional=True),
    Command("specify", "SpecOps specification directives", "after_specify", optional=True),
    Command("clarify", "SpecOps optional-step decision recording (clarify ran)",
            "after_clarify"),
    Command("checklist", "SpecOps optional-step decision recording (checklist ran)",
            "after_checklist"),
    Command("plan", "SpecOps planning directives (consistency gate)", "before_plan"),
    Command("tasks", "SpecOps task-generation directives (ledger creation seam)", "after_tasks"),
    Command("analyze", "SpecOps optional-step decision recording (analyze ran)",
            "after_analyze"),
    Command("converge-pre", "SpecOps converge recording-path precondition (fail closed before "
                            "mutation)", "before_converge"),
    Command("converge", "SpecOps converge recording directives (deterministic ledger append)",
            "after_converge"),
    # Before, not after: these rules govern how every task is done.
    Command("implement", "SpecOps implementation directives (ledger loop, stop-and-ask gates)",
            "before_implement"),
    Command("implement-done", "SpecOps implementation hand-off (opens the review cycle)",
            "after_implement"),
    Command("review", "SpecOps semantic review — deterministic gate audit plus a mandatory "
                      "code review of the effective diff"),
)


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
                {"name": c.name, "file": f"commands/{c.name}.md", "description": c.description}
                for c in COMMANDS
            ],
        },
        "hooks": {
            c.hook: {"command": c.name, "optional": c.optional, "description": c.description}
            for c in COMMANDS if c.hook
        },
        "tags": ["workflow", "governance", "review", "traceability"],
    }


def manifest_text() -> str:
    """Return ``extension.yml`` as YAML."""
    return yaml.safe_dump(manifest(), sort_keys=False, allow_unicode=True, width=100)


def directive(stem: str) -> str:
    """Return the text of one directive template."""
    return (_TEMPLATES / "directives" / f"{stem}.md").read_text(encoding="utf-8").strip()


def command_text(command: Command, root: Path | None = None) -> str:
    """Return the file content of *command*: frontmatter, setup check, then the directive."""
    body = directive(command.stem) if command.hook else nativereview.render_review(root).strip()
    setup = (_TEMPLATES / "setup-check.md").read_text(encoding="utf-8").strip()
    description = json.dumps(command.description, ensure_ascii=False)
    return f"---\ndescription: {description}\n---\n\n{setup}\n\n{body}\n"


def build(dest: Path, root: Path | None = None) -> None:
    """Write the whole package into the new directory *dest*.

    *root* is the project whose ``native_review`` settings apply to the review command;
    None builds the neutral package of the release archive. Raises
    :class:`config.ConfigError` on invalid settings.
    """
    texts = {c.name: command_text(c, root) for c in COMMANDS}  # validate before writing
    (dest / "commands").mkdir(parents=True)
    for name, text in texts.items():
        _write(dest / "commands" / f"{name}.md", text)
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
