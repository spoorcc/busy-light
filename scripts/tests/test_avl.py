# SPDX-License-Identifier: Apache-2.0
"""Plan 26 S1: the shop-record loader fails closed (ADR-0037, HW-029) and reads the repository."""

from pathlib import Path

import avl
import pytest

GOOD = """\
schema_version: "1"
name: "{name}"
roles: ["distributor"]
status: "candidate"
facts:
  - text: "A fact."
    source: "sourcing/snapshots/sourcing-check-2026-12-12.md"
    read_on: "2026-12-12"
    verified: "true"
not_read: ["shipping"]
"""


BASE = GOOD.format(name="mouser")


def _folder(tmp_path: Path, name: str = "mouser", text: str | None = None) -> Path:
    folder = tmp_path / "suppliers"
    folder.mkdir()
    body = text if text is not None else GOOD.format(name=name)
    (folder / f"{name}.yaml").write_text(body, encoding="utf-8")
    return folder


def test_repository_records_load() -> None:
    shops = avl.load_suppliers()
    assert set(shops) == {"jlcpcb", "lcsc", "mouser", "digikey", "pcbway"}
    assert shops["jlcpcb"]["status"] == "used"
    assert shops["digikey"]["facts"][0]["verified"] == "false"


def test_valid_record_loads(tmp_path: Path) -> None:
    assert set(avl.load_suppliers(_folder(tmp_path))) == {"mouser"}


def test_missing_folder_fails(tmp_path: Path) -> None:
    with pytest.raises(avl.AvlError, match="missing"):
        avl.load_suppliers(tmp_path / "nope")


def test_empty_folder_fails(tmp_path: Path) -> None:
    (tmp_path / "suppliers").mkdir()
    with pytest.raises(avl.AvlError, match="no shop record"):
        avl.load_suppliers(tmp_path / "suppliers")


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("schema_version: [\n", "cannot parse"),
        ("- just a list\n", "mapping"),
        (BASE.replace('schema_version: "1"', "schema_version: 1"), "schema_version"),
        (BASE.replace('name: "mouser"', 'name: "digikey"'), "file name"),
        (BASE.replace('roles: ["distributor"]', 'roles: ["retailer"]'), "roles"),
        (BASE.replace('status: "candidate"', 'status: "maybe"'), "status"),
        (BASE + "extra: 1\n", "unknown field"),
        (BASE.replace('not_read: ["shipping"]\n', ""), "missing field"),
        (BASE.replace('verified: "true"', "verified: true"), "quoted string"),
        (BASE.replace('read_on: "2026-12-12"', 'read_on: "12 Dec"'), "read_on"),
        (
            BASE.replace('    source: "sourcing/snapshots/sourcing-check-2026-12-12.md"\n', ""),
            "without",
        ),
        (BASE.replace('text: "A fact."', 'text: "A fact."\n    note: "x"'), "unknown fact"),
    ],
)
def test_each_failure_case_raises(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(avl.AvlError, match=message):
        avl.load_suppliers(_folder(tmp_path, text=text))


def test_duplicate_shop_name_fails(tmp_path: Path) -> None:
    folder = _folder(tmp_path)
    (folder / "mouser2.yaml").write_text(GOOD.format(name="mouser"), encoding="utf-8")
    with pytest.raises(avl.AvlError, match="file name"):
        avl.load_suppliers(folder)


# ------------------------------------------------------------------------ part records (plan 26 S2)
PART = """\
schema_version: "1"
key: "10k"
footprint: "R_0402_1005Metric"
part:
  manufacturer: "UNI-ROYAL"
  mpn: "0402WGF1002TCE"
order_numbers:
  lcsc: "C25744"
no_order_number_reason: null
lifecycle:
  state: "unknown"
  checked_on: null
  source: null
  decision: null
provenance: "a provenance text"
"""
RECORD_NAME = "10k--r-0402-1005metric.yaml"
EXPECTED_RECORDS = 33  # used keys of the stored schematic (plan 26 S2.0); 34 before 2026-12-23
SHOPS = {"lcsc": {"name": "lcsc"}}


def _records(tmp_path: Path, text: str = PART, name: str = RECORD_NAME) -> Path:
    folder = tmp_path / "avl"
    folder.mkdir()
    (folder / name).write_text(text, encoding="utf-8")
    return folder


def test_repository_part_records_load() -> None:
    records = avl.load_records()
    assert len(records) == EXPECTED_RECORDS
    esp = records[("ESP32-C3-MINI-1", None)]
    assert esp["lifecycle"]["state"] == "active"
    assert esp["order_numbers"]["lcsc"] == "C41349510"  # ESP32-C3-MINI-1-H4X, decision D102
    rec = avl.resolve("10k", "Resistor_SMD:R_0402_1005Metric", records)
    assert rec is not None
    assert rec["part"]["mpn"] == "0402WGF1002TCE"


def test_resolution_prefers_the_footprint_record_then_the_value_record() -> None:
    records = avl.load_records()
    assert avl.resolve("10k", "Resistor_SMD:R_0603_1608Metric", records) is None
    led = avl.resolve("WS2812B", "LED_SMD:LED_WS2812B-2020", records)
    assert led is not None
    assert led["part"]["mpn"] == "WS2812B-2020-V6"


def test_valid_part_record_loads(tmp_path: Path) -> None:
    assert set(avl.load_records(_records(tmp_path), SHOPS)) == {("10k", "R_0402_1005Metric")}


def test_file_names_follow_the_slug_rule() -> None:
    assert avl.record_file_name("16.2k 0.1%", None) == "16-2k-0-1.yaml"
    assert avl.record_file_name("10k", "R_0402_1005Metric") == "10k--r-0402-1005metric.yaml"
    with pytest.raises(avl.AvlError):
        avl.record_file_name("%%", None)


def test_part_record_folder_missing_or_empty_fails(tmp_path: Path) -> None:
    with pytest.raises(avl.AvlError, match="missing"):
        avl.load_records(tmp_path / "nope", SHOPS)
    (tmp_path / "avl").mkdir()
    with pytest.raises(avl.AvlError, match="no part record"):
        avl.load_records(tmp_path / "avl", SHOPS)


@pytest.mark.parametrize(
    ("text", "message"),
    [
        (PART.replace('key: "10k"', "key: 100"), "key"),
        (PART.replace('footprint: "R_0402_1005Metric"', "footprint: 1"), "footprint"),
        (PART.replace('footprint: "R_0402_1005Metric"', "footprint: null"), "file name"),
        (PART.replace('schema_version: "1"', "schema_version: 1"), "schema_version"),
        (PART + "extra: 1\n", "unknown field"),
        (PART.replace("no_order_number_reason: null\n", ""), "missing field"),
        (PART.replace('  mpn: "0402WGF1002TCE"', ""), "mpn"),
        (
            PART.replace('  mpn: "0402WGF1002TCE"', '  mpn: "0402WGF1002TCE"\n  note: "x"'),
            "exactly",
        ),
        (PART.replace('lcsc: "C25744"', 'arrow: "A1"'), "no shop record"),
        (PART.replace('lcsc: "C25744"', "lcsc: {}"), "order number"),
        (
            PART.replace('order_numbers:\n  lcsc: "C25744"', "order_numbers: {}"),
            "no_order_number_reason",
        ),
        (PART.replace('state: "unknown"', 'state: "maybe"'), "state"),
        (PART.replace('state: "unknown"', 'state: "eol"'), "checked_on"),
        (
            PART.replace('state: "unknown"', 'state: "eol"').replace(
                "checked_on: null", 'checked_on: "2026-12-18"'
            ),
            "source",
        ),
        (
            PART.replace('state: "unknown"', 'state: "eol"')
            .replace("checked_on: null", "checked_on: 2026-12-18")
            .replace("source: null", 'source: "x.md"'),
            "checked_on",
        ),
        (PART.replace("decision: null", 'decision: "maybe"'), "decision"),
        (PART.replace('provenance: "a provenance text"', "provenance: "), "provenance"),
    ],
)
def test_each_part_record_failure_raises(tmp_path: Path, text: str, message: str) -> None:
    with pytest.raises(avl.AvlError, match=message):
        avl.load_records(_records(tmp_path, text=text, name=RECORD_NAME), SHOPS)


def test_duplicate_key_and_footprint_fails(tmp_path: Path) -> None:
    folder = _records(tmp_path)
    (folder / "10k--r-0402-1005metric-b.yaml").write_text(PART, encoding="utf-8")
    with pytest.raises(avl.AvlError, match="duplicate|file name"):
        avl.load_records(folder, SHOPS)
