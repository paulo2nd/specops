"""SpecOps against the real Spec Kit engine (Feature 029).

Every test runs the real `specify` executable in a throwaway project. CI runs the module
at the 0.15.1 floor and at the latest release; `SPECOPS_REQUIRE_SPECKIT=1` there turns a
missing `specify` into a failure, so none of this can be skipped silently.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from specops import specifycli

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
