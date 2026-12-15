"""Unit tests for finding and removing the directive blocks older versions injected."""
from pathlib import Path

import pytest

from specops.initializer import InjectionError, remove_block, scan_markers


def _write(tmp_path: Path, name: str, content: str) -> Path:
    p = tmp_path / name
    p.write_text(content, encoding="utf-8")
    return p


# ---------------------------------------------------------------------------
# scan_markers
# ---------------------------------------------------------------------------

def test_scan_markers_empty_file() -> None:
    assert scan_markers("") == []


def test_scan_markers_clean_block() -> None:
    text = "# header\n\n<!-- SPECOPS:BEGIN plan v1 -->\ncontent\n<!-- SPECOPS:END plan -->\n"
    regions = scan_markers(text)
    assert len(regions) == 1
    assert regions[0][0] == "plan"


def test_scan_markers_begin_without_end_raises() -> None:
    text = "<!-- SPECOPS:BEGIN plan v1 -->\ncontent without end\n"
    with pytest.raises(InjectionError, match="without matching END"):
        scan_markers(text)


def test_scan_markers_end_without_begin_raises() -> None:
    text = "<!-- SPECOPS:END plan -->\n"
    with pytest.raises(InjectionError, match="without matching BEGIN"):
        scan_markers(text)


def test_scan_markers_duplicate_begin_raises() -> None:
    text = (
        "<!-- SPECOPS:BEGIN plan v1 -->\n"
        "<!-- SPECOPS:BEGIN plan v1 -->\n"
        "<!-- SPECOPS:END plan -->\n"
    )
    with pytest.raises(InjectionError, match="duplicate BEGIN"):
        scan_markers(text)


def test_scan_markers_nested_raises() -> None:
    text = (
        "<!-- SPECOPS:BEGIN plan v1 -->\n"
        "<!-- SPECOPS:BEGIN implement v1 -->\n"
        "<!-- SPECOPS:END plan -->\n"
        "<!-- SPECOPS:END implement -->\n"
    )
    with pytest.raises(InjectionError, match="nested BEGIN"):
        scan_markers(text)


# ---------------------------------------------------------------------------
# remove_block — undoes what `specops init` injected until 0.14.x
# ---------------------------------------------------------------------------

def _with_blocks(original: str, *block_ids: str) -> str:
    """*original* as 0.14.x left it: each block after one blank line."""
    return original + "".join(
        f"\n<!-- SPECOPS:BEGIN {b} v1 -->\n{b} directive\n<!-- SPECOPS:END {b} -->\n"
        for b in block_ids
    )


@pytest.mark.parametrize("block_id", ["lite", "specify", "plan", "tasks", "implement"])
def test_remove_block_restores_original_bytes(tmp_path: Path, block_id: str) -> None:
    original = "# original prompt\n"
    p = _write(tmp_path, "SKILL.md", _with_blocks(original, block_id))
    assert remove_block(p, block_id) is True
    assert p.read_text() == original


def test_remove_block_not_present_returns_false(tmp_path: Path) -> None:
    p = _write(tmp_path, "SKILL.md", "# header\n")
    assert remove_block(p, "plan") is False


def test_remove_block_second_block_unaffected(tmp_path: Path) -> None:
    p = _write(tmp_path, "SKILL.md", _with_blocks("# header\n", "plan", "implement"))
    remove_block(p, "plan")
    assert p.read_text() == _with_blocks("# header\n", "implement")


@pytest.mark.parametrize("ending", ["\n", "\r\n"])
def test_remove_block_keeps_line_endings(tmp_path: Path, ending: str) -> None:
    original = "# prompt\nbody\n".replace("\n", ending).encode()
    block = _with_blocks("", "plan").replace("\n", ending).encode()
    p = tmp_path / "SKILL.md"
    p.write_bytes(original + block)
    remove_block(p, "plan")
    assert p.read_bytes() == original
