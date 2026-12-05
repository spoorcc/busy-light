# SPDX-License-Identifier: Apache-2.0
"""Tests of the live sourcing check (scripts/sourcing_check.py; HW-008, plan 10 order readiness).

The page fixtures copy the structure of the LCSC and JLCPCB part pages read on 2026-11-29 (the
`__NEXT_DATA__` JSON of lcsc.com and the Next.js flight chunks of jlcpcb.com), reduced to the fields
the parser reads. No test reaches the network.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

import pytest
import sourcing_check as sc


# ---------------------------------------- fixtures
def lcsc_page(
    code: str = "C19653",
    model: str = "TPS3808G01DBVR",
    package: str = "SOT-23-6",
    stock: int = 38444,
    cycle: str = "normal",
    label: str = "EXPAND",
    ladder: tuple[tuple[int, str], ...] = ((1, "0.4053"), (10, "0.3210"), (100, "0.2416")),
) -> str:
    web = {
        "productCode": code,
        "productModel": model,
        "brandNameEn": "TI",
        "encapStandard": package,
        "stockNumber": stock,
        "domesticStockVO": {"total": 0},
        "overseasStockVO": {"total": stock},
        "productCycle": cycle,
        "smtLabel": label,
        "minBuyNumber": 1,
        "productPriceList": [{"ladder": n, "productPrice": p} for n, p in ladder],
        "pdfUrl": "https://datasheet.lcsc.com/x.pdf",
        "alternatePartList": [],
    }
    data = {"props": {"pageProps": {"webData": web}}}
    return (
        '<html><body><script id="__NEXT_DATA__" type="application/json">'
        + json.dumps(data)
        + "</script></body></html>"
    )


def jlc_page(
    code: str = "C19653",
    model: str = "TPS3808G01DBVR",
    package: str = "SOT-23-6",
    stock: int = 1,
    library: str = "expand",
) -> str:
    related = (
        '{"componentModelEn":"OTHER","componentBrandEn":"X","price":1.0,'
        '"componentCode":"C1","stockCount":900}\n'
    )
    main = json.dumps(
        {
            "componentCode": code,
            "componentModelEn": model,
            "componentBrandEn": "Texas Instruments",
            "componentSpecificationEn": package,
            "lcscComponentId": 20362,
            "overseasStockCount": stock,
            "componentLibraryType": library,
            "assemblyMode": "smtWeld",
        },
        separators=(",", ":"),
    )
    flight = related + "8d:" + main + "\n"
    chunk = json.dumps(flight)[1:-1]  # JSON string body, as in self.__next_f.push([1,"..."])
    return '<script>self.__next_f.push([1,"' + chunk + '"])</script>'


# ---------------------------------------- parsers
def test_parse_lcsc_reads_the_main_product() -> None:
    got = sc.parse_lcsc(lcsc_page(), "C19653")
    assert got is not None
    assert got.model == "TPS3808G01DBVR"
    assert got.package == "SOT-23-6"
    assert got.stock == 38444
    assert got.lifecycle == "normal"
    assert got.lcsc_class == "extended"
    assert got.ladder == ((1, 0.4053), (10, 0.321), (100, 0.2416))


def test_parse_lcsc_maps_base_to_basic() -> None:
    got = sc.parse_lcsc(lcsc_page(label="BASE"), "C19653")
    assert got is not None
    assert got.lcsc_class == "basic"


def test_parse_lcsc_refuses_another_product_code() -> None:
    assert sc.parse_lcsc(lcsc_page(code="C1"), "C19653") is None


def test_parse_lcsc_returns_none_without_next_data() -> None:
    assert sc.parse_lcsc("<html>nothing here</html>", "C19653") is None
    assert sc.parse_lcsc("", "C19653") is None


def test_parse_jlcpcb_reads_the_main_component_not_the_related_ones() -> None:
    got = sc.parse_jlcpcb(jlc_page(stock=1), "C19653")
    assert got is not None
    assert got.model == "TPS3808G01DBVR"
    assert got.stock == 1
    assert got.jlc_class == "extended"


def test_parse_jlcpcb_maps_base_to_basic() -> None:
    got = sc.parse_jlcpcb(jlc_page(library="base", stock=5000), "C19653")
    assert got is not None
    assert got.jlc_class == "basic"
    assert got.stock == 5000


def test_parse_jlcpcb_returns_none_for_a_missing_component() -> None:
    assert sc.parse_jlcpcb(jlc_page(code="C2"), "C19653") is None
    assert sc.parse_jlcpcb("", "C19653") is None


# ---------------------------------------- MPN match
@pytest.mark.parametrize(
    ("bom", "page", "ok"),
    [
        ("TPS3808G01DBVR", "TPS3808G01DBVR", True),
        ("tps3808g01dbvr", "TPS3808G01DBVR", True),
        ("PESD5V0S1BA,115", "PESD5V0S1BA,115", True),
        ("PESD5V0S1BA,115", "PESD5V0S1BA", True),  # shop drops the packing suffix
        ("TPS3808G01DBVR", "TPS3808G01QDBVRQ1", False),  # a different variant is no match
        ("WS2812B-2020", "WS2812B-2020-V6", False),  # a longer name is a different part
        ("", "X", False),
    ],
)
def test_mpn_match(bom: str, page: str, ok: bool) -> None:
    assert sc.mpn_matches(bom, page) is ok


# ---------------------------------------- assess
def offer(**kw: object) -> sc.Offer:
    base: dict[str, object] = {
        "lcsc": "C19653",
        "model": "TPS3808G01DBVR",
        "package": "SOT-23-6",
        "lifecycle": "normal",
        "lcsc_class": "extended",
        "lcsc_stock": 0,
        "jlc_stock": 50000,
        "jlc_class": "extended",
        "ladder": ((1, 0.4), (100, 0.2)),
    }
    base.update(kw)
    return sc.Offer(**base)  # type: ignore[arg-type]


ROW = {"Refs": "U5", "MPN": "TPS3808G01DBVR", "Qty": "1", "LCSC": "C19653", "Value": "x"}


def level(findings: list[sc.Finding]) -> str:
    return max((f.level for f in findings), key=sc.LEVELS.index, default="ok")


def test_assess_ok_with_ample_stock() -> None:
    assert level(sc.assess(ROW, offer(), boards=5)) == "ok"


def test_assess_blocks_on_zero_stock() -> None:
    f = sc.assess(ROW, offer(jlc_stock=0), boards=5)
    assert level(f) == "blocker"
    assert any("stock" in x.text for x in f)


def test_assess_blocks_when_stock_is_below_the_need() -> None:
    row = dict(ROW, Qty="36")
    assert level(sc.assess(row, offer(jlc_stock=100), boards=5)) == "blocker"  # need 180
    assert level(sc.assess(row, offer(jlc_stock=180), boards=5)) != "blocker"


def test_assess_warns_when_the_margin_is_thin() -> None:
    assert level(sc.assess(ROW, offer(jlc_stock=30), boards=5)) == "warn"  # need 5, 6x


def test_assess_blocks_a_discontinued_part_even_with_stock() -> None:
    assert level(sc.assess(ROW, offer(lifecycle="stop_product"), boards=5)) == "blocker"


def test_assess_blocks_an_mpn_mismatch() -> None:
    f = sc.assess(ROW, offer(model="TPS3808G01QDBVRQ1"), boards=5)
    assert level(f) == "blocker"
    assert any("MPN" in x.text for x in f)


def test_assess_blocks_when_the_shop_page_could_not_be_read() -> None:
    f = sc.assess(ROW, None, boards=5)
    assert level(f) == "blocker"
    assert any("NOT READ" in x.text for x in f)


def test_assess_notes_lcsc_zero_with_jlcpcb_stock() -> None:
    f = sc.assess(ROW, offer(lcsc_stock=0, jlc_stock=500), boards=5)
    assert any("LCSC stock 0" in x.text for x in f)


def test_assess_without_a_jlcpcb_page_uses_lcsc_stock_and_says_so() -> None:
    f = sc.assess(ROW, offer(jlc_stock=None, jlc_class=None, lcsc_stock=900), boards=5)
    assert level(f) == "ok"
    assert any("JLCPCB page not read" in x.text for x in f)


# ---------------------------------------- BOM + cost
BOM_CSV = (
    "Refs,Value,Footprint,DNP,MPN,Manufacturer,LCSC,Qty,JLCPCB library\n"
    "U5,TPS3808G01,SOT-23-6,,TPS3808G01DBVR,TI,C19653,1,not known\n"
    '"R1,R2",100k,R_0402,,0402WGF1003TCE,UNI-ROYAL,C25741,2,not known\n'
    "C4,DNP spare,C_1206,DNP,,,,1,not known\n"
    "TP1,TP,TP,excluded from BOM,,,,1,not known\n"
)


def test_read_bom_keeps_only_assembled_lines() -> None:
    rows = sc.read_bom(io.StringIO(BOM_CSV))
    assert [r["Refs"] for r in rows] == ["U5", "R1,R2"]


def test_read_bom_refuses_a_line_without_lcsc_number() -> None:
    bad = BOM_CSV.replace("C19653", "")
    with pytest.raises(sc.BomError, match="U5"):
        sc.read_bom(io.StringIO(bad))


def test_price_uses_the_ladder_step_of_the_quantity() -> None:
    o = offer(ladder=((1, 0.4), (10, 0.3), (100, 0.2)))
    assert sc.unit_price(o, 1) == 0.4
    assert sc.unit_price(o, 9) == 0.4
    assert sc.unit_price(o, 10) == 0.3
    assert sc.unit_price(o, 5000) == 0.2
    assert sc.unit_price(offer(ladder=()), 5) is None


def test_price_ladder_starting_above_one_uses_its_first_step() -> None:
    assert sc.unit_price(offer(ladder=((5, 0.09), (50, 0.07))), 1) == 0.09


def test_report_counts_extended_types_and_never_invents_a_fee(tmp_path: Path) -> None:
    rows = sc.read_bom(io.StringIO(BOM_CSV))
    offers: dict[str, sc.Offer | None] = {
        "C19653": offer(),
        "C25741": offer(lcsc="C25741", model="0402WGF1003TCE", jlc_class="basic", jlc_stock=10**6),
    }
    rows[1]["MPN"] = "0402WGF1003TCE"
    res = sc.run(rows, offers, boards=5, date="2026-11-29")
    assert res["extended_types"] == 1
    assert res["basic_types"] == 1
    assert res["blockers"] == 0
    text = sc.render_markdown(res)
    assert "2026-11-29" in text
    assert "extended-part fee" in text  # named as not included
    assert "not read" in text.lower()
    out = tmp_path / "r.json"
    out.write_text(json.dumps(res))
    assert json.loads(out.read_text())["boards"] == 5


def test_csv_module_is_used_for_quoted_refs() -> None:
    rows = list(csv.DictReader(io.StringIO(BOM_CSV)))
    assert rows[1]["Refs"] == "R1,R2"
