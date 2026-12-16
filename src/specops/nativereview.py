"""Native code review per integration (Feature 028).

Holds the built-in map from a Spec Kit integration id to that tool's native
code-review command, and renders Step 3a of the ``speckit.specops.review`` command.

Spec Kit installs one command text for every integration and rewrites it whenever the
active integration changes, so nothing can be edited per integration afterwards (Feature
029 research R4). Step 3a therefore names the integration through ``__AGENT__``, which Spec
Kit replaces with the integration id, followed by one section per integration that differs.

The map only lists reviewers that are built in, invocable by the agent itself
mid-session, and targetable to the round's ``reviewed_range`` — see
``specs/028-native-code-review/research.md`` R1 for the per-integration evidence.
Adding an entry means updating that research and ``tests/unit/test_nativereview.py``.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from specops import config, fsutil, speckit

_TEMPLATE = Path(__file__).parent / "templates" / "review.md"


@dataclass(frozen=True)
class Entry:
    """One integration's native reviewer (data-model Entity 1)."""

    command: str
    mechanism: str
    invocation: str  # the exact call; ``{effort}`` is filled at render time
    efforts: tuple[str, ...]
    default_effort: str
    caution: str = ""


BUILTIN: dict[str, Entry] = {
    "claude": Entry(
        command="/code-review",
        mechanism="the Skill tool",
        invocation='Skill(skill: "code-review", args: "{effort} <from>...<head>")',
        # ``ultra`` is a user-launched, separately billed cloud review (research R2).
        efforts=("low", "medium", "high", "xhigh", "max"),
        default_effort="high",
        caution=(
            "Always pass the level explicitly (with no level, `/code-review` reuses the "
            "last level the user typed), and never pass `ultra`, `--fix`, `--comment` "
            "or `--post`."
        ),
    ),
}

_FINDINGS = (
    "Carry every confirmed finding into Step 4 as a structured finding: record defects "
    "that gate approval individually with `specops handoff finding add --severity "
    "blocking …`; JSON/SARIF output may be bulk-imported with `specops handoff finding "
    "import-json` / `import-sarif` (imported findings are always advisory). The native "
    "reviewer complements your own review pass — it never replaces it, and it never "
    "records the verdict."
)


def _required(command: str, invoke: str, mechanism: str) -> str:
    """The mandatory-native paragraph shared by built-in and overridden reviewers."""
    # The command lands inside a double-quoted shell argument: escape what the shell
    # would still interpret there (a project `command` is free text).
    quoted = "".join("\\" + c if c in '\\"$`' else c for c in command)
    return (
        f"**Native code review (mandatory).** {invoke} Wait for its report before "
        "continuing.\n\n"
        "**Run it from the main session, not from a delegated subagent.** A subagent may "
        f"lack {mechanism}; even with it, the native reviewer can run in the background "
        "and report only after the subagent has returned, so its findings never reach the "
        "verdict. If you are a delegated subagent, do not invoke it: record it as "
        "**native review not run** (reason: `delegated subagent`) and say in your report "
        "that the main session must run it over the round's `reviewed_range`. Never "
        "substitute a manual pass silently.\n\n"
        f"{_FINDINGS}\n\n"
        "If the native reviewer did not run — the invocation mechanism was unavailable, "
        "you are a delegated subagent, the invocation was refused or blocked, the tool "
        "errored, or you skipped it deliberately — record it and continue with your own "
        "review:\n\n"
        "```\n"
        'specops handoff finding add --severity advisory --rule "native-review-not-run" \\\n'
        f'  --file . --action "Native review not run: {quoted} (<reason>)"\n'
        "```\n\n"
        "**Close earlier gaps.** On a corrective round, if an earlier round's "
        "`native-review-not-run` finding is still open, also run the native reviewer over "
        "that round's range (the **Range:** line of its `revisions/revision-<N>.md`), not "
        "only over this round's `reviewed_range`. Dismiss that finding only once a native "
        "review has covered its range, citing the range in `--reason` — never as belonging "
        "to a superseded round."
    )


def _builtin(entry: Entry, effort: str) -> str:
    call = entry.invocation.format(effort=effort)
    invoke = (
        f"This integration's native reviewer is `{entry.command}`. Invoke it through "
        f"{entry.mechanism} before your own pass: `{call}`, where `<from>..<head>` is the "
        "`reviewed_range` printed by `specops handoff record-scope` (write it with three "
        f"dots). {entry.caution}".rstrip()
    )
    return _required(entry.command, invoke, entry.mechanism)


_NONE = (
    "**Native code review.** This integration has no native code-review command in use — "
    "perform the code review yourself directly on the diff. A project can declare one in "
    "`specops.json` → `native_review`."
)


# Spec Kit rewrites relative references to these folders in a command text, as if they
# belonged to the package: `scripts/x` becomes `.specify/extensions/specops/scripts/x`.
_REWRITTEN_RE = re.compile(
    r"""((?:\.\./){2,}|(?:^|[\s`"'(\[{<=])(?:\.?/)?)(?=(?:scripts|memory|templates|workflows)/)"""
)


def _keep_paths(command: str) -> str:
    """Spell the project's own paths so that Spec Kit leaves them alone (`././scripts/x`)."""
    return _REWRITTEN_RE.sub(
        lambda m: m[0] + ("./" if m[0].endswith("/") else "././"), command
    )


def _override(command: str) -> str:
    command = _keep_paths(command)
    invoke = (
        f"This project's native reviewer for this integration is `{command}` (configured "
        "in `specops.json`). Invoke it with your integration's own mechanism (tool, skill "
        "or shell) before your own pass, scoped to the round's `reviewed_range` from "
        "`specops handoff record-scope`."
    )
    return _required(command, invoke, "the mechanism to invoke it")


def _fail(key: str, problem: str) -> config.ConfigError:
    return config.ConfigError(f"{config.CONFIG_FILENAME}: native_review{key} {problem}")


def _project_block(root: Path) -> dict[str, Any]:
    """Return the project's ``native_review`` object, or {} when there is none.

    ``specops.json`` is optional here: a first install has none yet.
    """
    if not config.config_path(root).is_file():
        return {}
    cfg = config.load(root)
    if not isinstance(cfg, dict):
        raise config.ConfigError(f"{config.CONFIG_FILENAME}: must be a JSON object")
    block = cfg.get("native_review")
    if block is None:
        return {}
    if not isinstance(block, dict):
        raise _fail("", "must be an object keyed by integration id")
    return block


def _section(integration: str, project: Any) -> str:
    """Render one integration's paragraphs from its optional ``native_review`` entry.

    Raises :class:`config.ConfigError` on an invalid entry.
    """
    key = f".{integration}"
    if project is None:
        project = {}
    if not isinstance(project, dict):
        raise _fail(key, "must be an object with optional 'command' and 'effort'")
    unknown = sorted(set(project) - {"command", "effort"})
    if unknown:
        raise _fail(key, f"has unknown key(s) {', '.join(unknown)} (allowed: command, effort)")
    command = project.get("command")
    if command is not None and (not isinstance(command, str) or not command.strip()):
        raise _fail(f"{key}.command", "must be a non-empty string or null")
    # A project `command` (string or null) replaces the built-in entry outright.
    resolved = project["command"] if "command" in project else BUILTIN.get(integration)
    if "effort" in project and not isinstance(resolved, Entry):
        raise _fail(
            f"{key}.effort",
            "only applies to a built-in reviewer; put arguments in 'command'",
        )
    if resolved is None:
        return _NONE
    if isinstance(resolved, str):
        return _override(resolved)
    effort = project.get("effort", resolved.default_effort)
    if effort not in resolved.efforts:
        raise _fail(f"{key}.effort", f"must be one of {', '.join(resolved.efforts)}")
    return _builtin(resolved, effort)


def step_3a(root: Path | None) -> str:
    """Render the native-review part of Step 3a for every integration at once.

    With *root* None only the built-in map applies. An invalid ``native_review`` entry
    raises for an installed integration and is ignored for any other (Feature 028).
    """
    block = _project_block(root) if root else {}
    installed = speckit.installed_integrations(root) if root and block else []
    sections = []
    for integration in sorted(set(BUILTIN) | set(block)):
        try:
            text = _section(integration, block.get(integration))
        except config.ConfigError:
            if integration in installed:
                raise
            continue
        if text != _NONE or integration in BUILTIN:
            sections.append(f"#### If your integration is `{integration}`\n\n{text}")
    return "\n\n".join([
        "Your integration is `__AGENT__`. Follow only the section below that names it, or "
        "the last one if none does.",
        *sections,
        f"#### Any other integration\n\n{_NONE}",
    ])


def render_review(root: Path | None = None) -> str:
    """Return the full review command text, with *root*'s ``native_review`` settings."""
    text = _TEMPLATE.read_text(encoding="utf-8")
    return fsutil.render_template(text, {"native_review": step_3a(root)})
