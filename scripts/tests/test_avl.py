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
