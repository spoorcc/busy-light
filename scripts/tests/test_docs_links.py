# SPDX-License-Identifier: Apache-2.0
"""TC-380: the links between a part and the project records are made, not typed (SYS-054)."""

from pathlib import Path

import docs_bom
import docs_links as links
import docs_registers as registers
import pytest

LINES = docs_bom.netlist_lines()


def test_every_chip_has_datasheet_facts() -> None:
    assert links.missing((x.stem, x.refs, x.mpn) for x in LINES.values()) == []


def test_a_chip_without_an_evidence_file_is_found_and_a_resistor_is_not() -> None:
    assert links.missing([("new", ["U20"], "XYZ123"), ("10k", ["R1"], "XYZ124")]) == [
        "new: XYZ123 has no file in hw/evidence/parts"
    ]


def test_two_evidence_files_with_the_same_part_number_are_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    info = registers.part_infos()["TPS25200"]
    twin = registers.PartInfo("B", info.mpn, info.manufacturer, info.package, info.documents)
    monkeypatch.setattr(links.registers, "part_infos", lambda: {"A": info, "B": twin})
    with pytest.raises(ValueError, match="more than one evidence file"):
        links.evidence_key("TPS25200DRVR")


def test_the_records_of_a_part_name_it() -> None:
    found = links.records("TPS25200DRVR")
    assert "HW-020" in [e.id for e in found["requirements"]]
    assert "ADR-0043" in [e.id for e in found["decisions"]]
    assert all("TPS25200" in e.text for kind in found.values() for e in kind)


def test_a_superseded_entry_is_not_shown() -> None:
    decisions = [e.id for e in links.entries()["decisions"]]
    assert "ADR-0043" in decisions
    assert "ADR-0009" not in decisions


def test_a_longer_part_number_is_not_the_same_part() -> None:
    names = {"TPS2553": "x"}
    assert links.link_parts("TPS25531 and `TPS2553`", names, ".") == "TPS25531 and `TPS2553`"
    assert links.link_parts("The TPS2553.", names, "..") == (
        "The [TPS2553](evidence:../parts.html#part-x)."
    )


def test_the_generated_copies_link_back_to_the_part(tmp_path: Path) -> None:
    for folder in ("requirements", "tests", "registers"):
        (tmp_path / folder).mkdir()
    (tmp_path / "requirements" / "hardware.md").write_text("Use TPS25200.", encoding="utf-8")
    (tmp_path / "registers" / "risk-register.md").write_text("The TPS25200.", encoding="utf-8")
    links.link_generated(docs_bom.part_index(list(LINES.values())), tmp_path)
    assert "](evidence:../parts.html#part-tps25200)" in (
        tmp_path / "requirements" / "hardware.md"
    ).read_text(encoding="utf-8")
    assert "](evidence:./parts.html#part-tps25200)" in (
        tmp_path / "registers" / "risk-register.md"
    ).read_text(encoding="utf-8")


def test_the_evidence_register_takes_the_place_on_the_board_from_the_parts_list() -> None:
    page = registers.evidence_page(fitted=docs_bom.fitted(list(LINES.values())))
    assert "On the board: [U7](evidence:parts.html#part-tps25200)." in page
    block = page[page.index("### TPS2553") :].split("\n### ", 1)[0]
    assert "Not on the board." in block
