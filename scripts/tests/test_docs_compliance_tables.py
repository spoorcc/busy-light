# SPDX-License-Identifier: Apache-2.0
"""The ID tables of the safety, radio, EMC, privacy and material assessments fit each other."""

from __future__ import annotations

import dataclasses
import math
import re

import docs_compliance_art as draw
import docs_compliance_data as dc
import docs_compliance_tables as tab
import pytest

MODEL = dc.load()
RECORDS = [p.stem for p in sorted((dc.ROOT / "sourcing" / "avl").glob("*.yaml"))]


def _with(lid: str, **cells: str) -> tab.Lines:
    """The real tables with other words in one line; "_" in a name stands for a space."""
    lines = {k: dict(v) for k, v in MODEL.lines.items()}
    old = lines[lid[0]][lid]
    new = {k.replace("_", " "): v for k, v in cells.items()}
    assert set(new) <= set(old.cells)
    lines[lid[0]][lid] = dataclasses.replace(old, cells={**old.cells, **new})
    return lines


def _faults(lines: tab.Lines) -> str:
    return "; ".join(tab.faults(lines, MODEL.hazards, RECORDS))


def test_the_real_tables_have_no_fault() -> None:
    assert _faults(MODEL.lines) == ""
    assert {k: len(v) for k, v in MODEL.lines.items()}["G"] == 19


@pytest.mark.parametrize(
    ("lid", "cells", "says"),
    [
        ("G-13", {"Works_against": "H-04"}, "no safeguard works against H-09|H-09"),
        ("G-01", {"Kind": "Magic"}, "G-01: unknown kind"),
        ("G-01", {"State": "Done"}, "G-01: unknown state"),
        ("G-01", {"Requirements": "none"}, "G-01 names no requirement"),
        ("S-09", {"Hazards": "H-01"}, "no energy source leads to H-09"),
        ("F-09", {"Safeguards_that_act": "G-01"}, "F-09: no named safeguard works against H-13"),
        ("N-04", {"Measures": "B-01"}, "N-04 and B-07 do not name each other"),
        ("R-03", {"Applies": "Yes"}, "R-03: a clause that applies needs a lock"),
        ("R-08", {"How_the_product_meets_it": "L-01"}, ""),
        ("P-08", {"Records_or_items": "none"}, "part record b3u-1000p is in no material group"),
        ("P-08", {"Records_or_items": "`b3u-1000p`, `tvs`"}, "tvs is in two material groups"),
        ("P-08", {"Records_or_items": "`b3u-1000p`, `x9`"}, "x9 is not a part record"),
    ],
)
def test_a_line_that_fits_nothing_is_a_fault(lid: str, cells: dict[str, str], says: str) -> None:
    if lid == "G-13":  # the words still name the hazard, so take them away also
        lines = _with(lid, **cells)
        words = lines["G"]["G-18"]
        lines["G"]["G-18"] = dataclasses.replace(
            words, cells={**words.cells, "Works against": "H-02"}
        )
        assert "no safeguard works against H-09" in _faults(lines)
        return
    found = _faults(_with(lid, **cells))
    assert says in found if says else found == ""


def test_an_id_without_a_line_is_found() -> None:
    known = list(MODEL.lines["G"])
    assert tab.lost_ids({"x.md": "G-01 and G-77, not TPS-G-78"}, known, "G") == [
        "x.md names G-77, which no table defines"
    ]


def test_the_state_of_a_measure_follows_its_requirements() -> None:
    """ "Approved" stands if, and only if, each requirement in the line is Approved."""
    status = {}
    for path in (dc.ROOT / "docs" / "requirements").glob("*.md"):
        for entry in re.split(r"(?m)^(?=### )", path.read_text(encoding="utf-8"))[1:]:
            if found := re.search(r"(?m)^- \*\*Status:\*\* *(\w+)", entry):
                status[entry[4:].split()[0]] = found[1]
    for letter in tab.STATED:
        for line in MODEL.lines[letter].values():
            late = [i for i in line.needs if status[i] != "Approved"]
            state = line.cells["State"]
            assert (state == "Approved") == (bool(line.needs) and not late), f"{line.lid} {late}"


def test_the_text_and_the_figure_name_the_same_bare_hazards() -> None:
    bare = tab.bare_hazards(MODEL.lines, MODEL.hazards)
    text = MODEL.docs[tab.SAFE_DOC].text
    named = re.search(r"\*\*(.+?) have only firmware and words\.\*\*", text)
    assert named and tuple(re.findall(r"H-\d\d", named[1])) == bare
    svg = draw.barriers(MODEL, lambda h: h)
    assert svg.count('class="weak"') == len(bare) + 1  # one more in the legend


def test_the_proposed_radio_step_is_inside_the_limit_and_the_certificate() -> None:
    rows = dc.table(MODEL.docs[tab.RADIO_DOC], "3")[1]
    sent = {dc.plain(r[0]): float(r[3].split()[0]) for r in rows}
    proposed = sent['Vendor step "14"']
    certified = [v for k, v in sent.items() if k.startswith("Module certificate")]
    assert len(certified) == 2
    assert proposed <= min(certified) <= 20
    assert sent['Vendor step "16"'] > 20
    assert "2 of them are above it" in draw.power(MODEL)


def test_the_radio_limit_as_a_field_strength() -> None:
    """-57 dBm e.r.p. in free space at 10 m; the EMC assessment rounds it to 30 dBuV/m."""
    watts = 10 ** ((-57 - 30) / 10)
    field = 20 * math.log10((30 * 1.64 * watts) ** 0.5 / 10 * 1e6)
    rows = dc.table(MODEL.docs[tab.EMC_DOC], "4")[1]
    assert round(field) == draw._number(rows[0][1]) == draw._number(rows[1][1])
