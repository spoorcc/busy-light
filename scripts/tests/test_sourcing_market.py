# SPDX-License-Identifier: Apache-2.0
"""TC-375: the market snapshot and the candidate list (HW-029, HW-008). No network."""

import json
from pathlib import Path
from typing import Any

import avl
import pytest
import sourcing_check as sc
import sourcing_market as sm
import yaml

ITEM = {"mpn": "X1", "lcsc": "C1", "relation": "similar", "status": "lead", "check": "Read it."}


def _file(tmp_path: Path, **change: object) -> Path:
    data = {"schema_version": "1", "checked_on": "2026-12-25", "no_candidate": {"b": "none"}}
    data["alternates"] = {"a": [{**ITEM, **change}]}
    path = tmp_path / "alternates.yaml"
    path.write_text(yaml.safe_dump(data), encoding="utf-8")
    return path


def test_a_valid_list_loads(tmp_path: Path) -> None:
    assert sm.load_alternates(_file(tmp_path))["alternates"]["a"][0]["mpn"] == "X1"


@pytest.mark.parametrize(
    "change",
    [{"status": "approved"}, {"relation": "drop-in"}, {"lcsc": "1"}, {"check": " "}, {"more": 1}],
)
def test_a_bad_candidate_is_refused(tmp_path: Path, change: dict[str, Any]) -> None:
    with pytest.raises(avl.AvlError):
        sm.load_alternates(_file(tmp_path, **change))


def test_coverage_names_a_part_without_a_word_and_an_unknown_part() -> None:
    known = {"alternates": {"a": []}, "no_candidate": {"b": ""}}
    assert sm.coverage({"a", "c"}, known) == [
        "c: no candidate and no reason",
        "b: names no part record",
    ]


def _jlc_page(mode: str) -> str:
    own = (
        '{"componentCode":"C5","componentModelEn":"M5","overseasStockCount":7,'
        f'"componentLibraryType":"expand","assemblyMode":"{mode}"}}'
        '{"componentCode":"C5","startNumber":10,"endNumber":-1,"productPrice":0.4}'
        '{"componentCode":"C5","startNumber":1,"endNumber":9,"productPrice":0.5}'
        '{"componentCode":"C6","startNumber":1,"endNumber":9,"productPrice":0.1}'
    )
    return f"<script>self.__next_f.push([1,{json.dumps(own)}])</script>"


def test_the_jlcpcb_page_gives_its_own_price_steps_only() -> None:
    entry = sm.jlc_entry(_jlc_page("manualWeld"), "C5")
    assert entry == {
        "model": "M5",
        "stock": 7,
        "class": "extended",
        "hand_solder": True,
        "ladder": [[1, 0.5], [10, 0.4]],
    }
    smt = sm.jlc_entry(_jlc_page("smtWeld"), "C5")
    assert smt is not None
    assert smt["hand_solder"] is False
    assert sm.jlc_entry("<html></html>", "C5") is None


def test_the_lcsc_page_gives_the_rohs_mark_only_when_shown() -> None:
    web = {"productCode": "C5", "productModel": "M5", "stockNumber": 3, "productCycle": "normal"}
    web |= {"productPriceList": [{"ladder": 1, "productPrice": 0.2}], "brandNameEn": "Maker"}

    def page(**more: object) -> str:
        data = {"props": {"pageProps": {"webData": {**web, **more}}}}
        return f'<script id="__NEXT_DATA__" type="x">{json.dumps(data)}</script>'

    plain = sm.lcsc_entry(page(), "C5")
    assert plain is not None
    assert plain["rohs"] is None
    marked = sm.lcsc_entry(page(isRohsCert=True, rohsCertType="ROHS3"), "C5")
    assert marked is not None
    assert marked["rohs"] == "ROHS3"


def test_offline_without_pages_writes_null_and_fails(tmp_path: Path) -> None:
    code = sm.main(
        ["--offline", "--pages-dir", str(tmp_path / "none"), "--out-dir", str(tmp_path)]
        + ["--date", "2026-01-02"]
    )
    data = json.loads((tmp_path / "market-2026-01-02.json").read_text(encoding="utf-8"))
    assert code == 1
    assert all(p == {"lcsc": None, "jlc": None} for p in data["parts"].values())


def test_the_stored_list_covers_every_part_record() -> None:
    stems = {avl.record_file_name(k, f)[:-5] for k, f in avl.load_records()}
    assert sm.coverage(stems, sm.load_alternates()) == []


def test_each_stored_candidate_is_the_part_that_the_shop_sells_under_its_number() -> None:
    newest = sorted(sm.SNAPSHOTS.glob("market-*.json"))[-1]
    parts = json.loads(newest.read_text(encoding="utf-8"))["parts"]
    wrong = []
    for items in sm.load_alternates()["alternates"].values():
        for c in items:
            shop = parts[c["lcsc"]]["lcsc"] or parts[c["lcsc"]]["jlc"]
            if not sc.mpn_matches(c["mpn"], shop["model"]):
                wrong.append((c["mpn"], shop["model"]))
    assert wrong == []
