"""Unit tests for the migration to the extension package."""
from __future__ import annotations

from pathlib import Path

from specops import migration


def test_strip_removes_every_block_and_keeps_the_rest(tmp_path: Path) -> None:
    host = tmp_path / "plan.md"
    host.write_text(
        "# Plan prompt\n\nBody.\n"
        "\n<!-- SPECOPS:BEGIN lite v1 -->\nA\n<!-- SPECOPS:END lite -->\n"
        "\n<!-- SPECOPS:BEGIN plan v1 -->\nB\n<!-- SPECOPS:END plan -->\n"
    )
    migration._strip_all_specops_blocks(host)
    assert host.read_text() == "# Plan prompt\n\nBody.\n"
