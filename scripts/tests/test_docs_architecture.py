# SPDX-License-Identifier: Apache-2.0
"""Tests of scripts/docs_architecture.py (documentation site, plan 28)."""

import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location("docs_architecture", ROOT / "scripts" / "docs_architecture.py")
mod = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mod)

BLOCKS = """# Architecture blocks

### ARCH-001 Power and USB-C input

- **Domain:** HW
- **Related:** SYS-020, ADR-0004
- **Description:** USB-C 5 V input | with a pipe.

### ARCH-011 Core runtime

- **Domain:** SW
- **Related:** ADR-0040, ADR-9999
- **Description:** Pure logic.
"""


def test_blocks_are_parsed_with_their_fields():
    blocks = mod.parse_blocks(BLOCKS)
    assert [b["id"] for b in blocks] == ["ARCH-001", "ARCH-011"]
    assert blocks[0]["title"] == "Power and USB-C input"
    assert blocks[1]["Domain"] == "SW"


def test_related_adrs_link_only_when_the_record_exists():
    files = {"0004": "ADR-0004-led-type-and-drive.md", "0040": "ADR-0040-firmware-ports-and-adapters.md"}
    text = mod.link_adrs("SYS-020, ADR-0004, ADR-0040, ADR-9999", files)
    assert "[ADR-0004](repo:docs/decisions/ADR-0004-led-type-and-drive.md)" in text
    assert "[ADR-0040](repo:docs/decisions/ADR-0040-firmware-ports-and-adapters.md)" in text
    assert "[ADR-9999]" not in text
    assert "ADR-9999" in text


def test_table_cells_escape_the_column_separator():
    page = mod.blocks_page(mod.parse_blocks(BLOCKS), {"0004": "ADR-0004-led-type-and-drive.md"})
    assert "with a pipe" in page
    assert "\\|" in page
    assert page.count("\n| ARCH-") == 2


def test_missing_sources_exit_with_two(tmp_path):
    assert mod.main(["--root", str(tmp_path)]) == mod.EXIT_MISSING


def test_the_committed_pages_have_one_row_per_arch_entry():
    """The generated table has one row per ARCH heading of the source (the committed page is current)."""
    source = (ROOT / "docs" / "architecture" / "blocks.md").read_text(encoding="utf-8")
    headings = sum(1 for line in source.splitlines() if mod.BLOCK_RE.match(line))
    assert mod.main(["--root", str(ROOT)]) == 0
    gen = ROOT / "docs" / "site" / "_generated" / "architecture-blocks.md"
    assert gen.read_text(encoding="utf-8").count("\n| ARCH-") == headings


@pytest.mark.parametrize("name", ["architecture-blocks.md", "architecture-decisions.md"])
def test_generated_pages_are_not_empty(name):
    mod.generate(ROOT)
    assert (ROOT / "docs" / "site" / "_generated" / name).stat().st_size > 100
