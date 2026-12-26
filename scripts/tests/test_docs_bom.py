# SPDX-License-Identifier: Apache-2.0
"""TC-374: the parts dashboard joins every source and invents nothing (SYS-054, HW-029)."""

import copy
import csv
import io
import json
import re
from pathlib import Path
from typing import Any

import docs_bom as bom
import docs_circuits as dc
import pytest
from docs_links import evidence_key


@pytest.fixture(scope="module")
def lines() -> list[bom.Line]:
    return bom.load_lines()


@pytest.fixture(scope="module")
def fees() -> dict[str, Any]:
    return bom.load_fees()


def test_every_fitted_part_of_the_board_is_in_one_line(lines: list[bom.Line]) -> None:
    fitted = {r for r, (yes, _) in bom.board_parts().items() if yes}
    shown = [r for x in lines for r in x.refs]
    assert len(shown) == len(set(shown))
    netlist = set(dc.read_netlist(dc.NETLIST).parts)
    assert set(shown) == fitted & netlist
    assert not [r for r in fitted - netlist if not r.startswith(("H", "MK", "FID", "kibuzzard"))]


def test_a_spare_footprint_and_a_test_point_are_not_bought(lines: list[bom.Line]) -> None:
    shown = {r for x in lines for r in x.refs}
    assert not shown & {"C4", "C32", "TP1", "TP16"}


def test_a_stencil_opening_is_not_a_solder_joint() -> None:
    parts = bom.board_parts()
    assert parts["R1"] == (True, 2)
    assert parts["D1"] == (True, 4)
    assert parts["U7"][1] == 7  # six pins and the thermal pad, not its paste openings


def test_the_estimate_is_the_sum_of_its_rules(fees: dict[str, Any]) -> None:
    record = {"order_numbers": {"lcsc": "C1"}}
    jlc = {"stock": 9, "class": "extended", "hand_solder": False, "ladder": [[1, 0.5], [10, 0.4]]}
    one = bom.Line("a", record, refs=["R1", "R2"], joints=4, shops={"jlc": jlc})
    hand = {**jlc, "class": "basic", "hand_solder": True, "ladder": [[1, 2.0]]}
    two = bom.Line("b", record, refs=["J1"], joints=20, shops={"jlc": hand})
    got = bom.estimate([one, two], fees, 5)
    assert got["parts"] == pytest.approx(10 * 0.4 + 5 * 2.0)
    assert got["feeders"] == pytest.approx(3.07)
    assert got["fixed"] == pytest.approx(8.18 + 1.53 + 0.45)
    assert got["joints"] == pytest.approx(20 * 0.0016 + 100 * 0.0164 + 3.58)
    assert got["total"] == pytest.approx(sum(v for k, v in got.items() if k != "total"))


def _line(stock: int, *candidates: tuple[str, int]) -> bom.Line:
    shops = {"jlc": {"stock": stock}, "lcsc": None}
    found = [{"status": s, "shops": {"jlc": {"stock": n}, "lcsc": None}} for s, n in candidates]
    return bom.Line("x", {}, refs=["R1"], shops=shops, candidates=found)


def test_the_supply_level_follows_stock_and_candidates() -> None:
    assert bom.supply(_line(49, ("lead", 1000))) == "low"
    assert bom.supply(_line(50, ("lead", 50))) == "ok"
    assert bom.supply(_line(50, ("lead", 49))) == "single"
    assert bom.supply(_line(50, ("not-suitable", 1000))) == "single"
    assert bom.supply(_line(50)) == "single"


def test_a_part_that_is_not_in_the_snapshot_stops_the_build() -> None:
    data = copy.deepcopy(bom.newest_snapshot())
    data["parts"]["C128401"]["jlc"] = None
    with pytest.raises(ValueError, match="C128401 is not in the snapshot"):
        bom.load_lines(data)


def test_no_snapshot_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="no market snapshot"):
        bom.newest_snapshot(tmp_path)


def test_the_page_data_is_valid_and_cannot_end_its_script(
    lines: list[bom.Line], fees: dict[str, Any]
) -> None:
    changed = copy.deepcopy(lines)
    changed[0].texts = [("C1", "</script><b>x</b>")]
    page = bom.dashboard(changed, fees, bom.newest_snapshot(), "../_static/")
    block = re.search(r'id="bom-data">(.*?)</script>', page, re.S)
    assert block is not None
    data = json.loads(block.group(1))
    assert len(data["lines"]) == len(lines)
    assert "</script><b>x</b>" in json.dumps(data["lines"], ensure_ascii=False)


def test_the_board_has_one_mark_and_the_shelf_one_card_per_part(
    lines: list[bom.Line], fees: dict[str, Any]
) -> None:
    page = bom.dashboard(lines, fees, bom.newest_snapshot(), "../_static/")
    assert page.count('class="bom-mark"') == sum(len(x.refs) for x in lines)
    assert page.count('class="bom-card"') == len(lines)


def test_no_candidate_is_called_approved(lines: list[bom.Line]) -> None:
    assert {c["status"] for x in lines for c in x.candidates} <= {"lead", "not-suitable"}
    assert "Not suitable." in bom.table(lines)


def test_the_csv_holds_the_quantities_of_the_board(lines: list[bom.Line]) -> None:
    rows = list(csv.DictReader(io.StringIO(bom.bom_csv(lines, bom.newest_snapshot()))))
    assert sum(int(r["Quantity"]) for r in rows) == sum(len(x.refs) for x in lines)
    assert all(r["MPN"] and r["LCSC"] and r["Read on"] for r in rows)


def test_reference_ranges() -> None:
    assert bom.ref_list(["D3", "D1", "D2", "D5"]) == "D1 to D3, D5"
    assert bom.ref_list(["R24", "R25"]) == "R24, R25"
    assert bom.ref_list(["R_ILIM1"]) == "R_ILIM1"


def test_the_evidence_key_takes_the_longest_part_name() -> None:
    assert evidence_key("WS2812B-2020-V6") == "WS2812B-2020-V6"
    assert evidence_key("TPS25200DRVR") == "TPS25200"
    assert evidence_key("0402WGF1003TCE") == ""
