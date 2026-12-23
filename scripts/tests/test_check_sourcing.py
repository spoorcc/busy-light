# SPDX-License-Identifier: Apache-2.0
"""Plan 26 S3 (TC-330 to TC-333): the offline sourcing check on fixture trees and the repo."""

from datetime import date
from pathlib import Path
from typing import Any

import avl
import check_sourcing as cs
import pytest
from hwq_fixtures import Field, SchBuilder

ROOT = Path(__file__).resolve().parents[2]
TODAY = date(2026, 12, 18)
EXPECTED_RECORDS = 33  # used keys of the stored schematic (plan 26 S2.0); 34 before 2026-12-23
R0402 = "Resistor_SMD:R_0402_1005Metric"


def quoted(value: object) -> str:
    return "null" if value is None else f'"{value}"'


RECORD_DEFAULTS: dict[str, Any] = {
    "mpn": "0402WGF1002TCE",
    "lcsc": "C25744",
    "state": "unknown",
    "checked": None,
    "source": None,
    "decision": None,
}


def _record(key: str, fp: str | None, **over: Any) -> str:
    """A part record as text; `over` sets mpn, lcsc (None: none), state, checked, source."""
    v = {**RECORD_DEFAULTS, **over}
    lines = [
        'schema_version: "1"',
        f'key: "{key}"',
        f"footprint: {quoted(fp)}",
        "part:",
        '  manufacturer: "UNI-ROYAL"',
        f'  mpn: "{v["mpn"]}"',
    ]
    if v["lcsc"]:
        lines += ["order_numbers:", f'  lcsc: "{v["lcsc"]}"', "no_order_number_reason: null"]
    else:
        lines += ["order_numbers: {}", 'no_order_number_reason: "none in the fixture"']
    lines += [
        "lifecycle:",
        f'  state: "{v["state"]}"',
        f"  checked_on: {quoted(v['checked'])}",
        f"  source: {quoted(v['source'])}",
        f"  decision: {quoted(v['decision'])}",
        'provenance: "fixture"',
    ]
    return "\n".join(lines) + "\n"


def write(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """A repository skeleton: the real shop records, empty part records, decisions and waivers."""
    root = tmp_path / "repo"
    suppliers = root / "sourcing" / "suppliers"
    suppliers.mkdir(parents=True)
    (suppliers / "lcsc.yaml").write_text(
        'schema_version: "1"\nname: "lcsc"\nroles: ["distributor"]\nstatus: "used"\n'
        'facts:\n  - text: "fixture"\n    source: "docs/journal/2026-12-18-fixture.md"\n'
        '    read_on: "2026-12-18"\n    verified: "true"\nnot_read: ["shipping"]\n',
        encoding="utf-8",
    )
    (root / "sourcing" / "avl").mkdir(parents=True)
    (root / "sourcing" / "waivers").mkdir(parents=True)
    (root / "sourcing" / "waivers" / "fab_missing_lcsc.txt").write_text("", encoding="utf-8")
    (root / "docs" / "decisions").mkdir(parents=True)
    (root / "docs" / "journal").mkdir(parents=True)
    (root / "docs" / "journal" / "2026-12-18-fixture.md").write_text("x\n", encoding="utf-8")
    return root


def _avl(root: Path, name: str, text: str) -> None:
    write(root / "sourcing" / "avl" / name, text)


def _sch(root: Path, symbols: list[tuple[str, str, dict[str, str], dict[str, object]]]) -> Path:
    b = SchBuilder()
    for i, (ref, value, fields, extra) in enumerate(symbols):
        fs = {name: Field(v) for name, v in fields.items()}
        b.symbol("Device:R", ref, value, 20 + 40 * i, 50, fields=fs, **extra)  # type: ignore[arg-type]
    return write(root / "lumnal.kicad_sch", b.text())


def _good_fields(
    value_fp: str = R0402, mpn: str = "0402WGF1002TCE", lcsc: str = "C25744"
) -> dict[str, str]:
    return {"Footprint": value_fp, "MPN": mpn, "Manufacturer": "UNI-ROYAL", "LCSC": lcsc}


def _codes(report: cs.Report) -> list[str]:
    return [e.split()[0] for e in report.errors]


def test_a_clean_tree_has_no_errors(tree: Path) -> None:
    _avl(tree, "10k--r-0402-1005metric.yaml", _record("10k", "R_0402_1005Metric"))
    sch = _sch(tree, [("R1", "10k", _good_fields(), {})])
    report = cs.check(tree, sch, TODAY)
    assert report.errors == []


def test_sc01_a_populated_symbol_without_record(tree: Path) -> None:
    _avl(tree, "10k--r-0402-1005metric.yaml", _record("10k", "R_0402_1005Metric"))
    sch = _sch(tree, [("R1", "10k", _good_fields(), {}), ("R2", "47k", _good_fields(R0402), {})])
    assert _codes(cs.check(tree, sch, TODAY)) == ["SC-01"]


def test_sc02_a_field_that_differs_from_its_record(tree: Path) -> None:
    _avl(tree, "10k--r-0402-1005metric.yaml", _record("10k", "R_0402_1005Metric"))
    sch = _sch(tree, [("R1", "10k", _good_fields(mpn="HAND-EDIT"), {})])
    report = cs.check(tree, sch, TODAY)
    assert _codes(report) == ["SC-02"]
    assert "MPN" in report.errors[0]


def test_sc02_an_edited_lcsc_field_fails_and_a_missing_one_is_empty(tree: Path) -> None:
    _avl(tree, "10k--r-0402-1005metric.yaml", _record("10k", "R_0402_1005Metric"))
    assert _codes(
        cs.check(tree, _sch(tree, [("R1", "10k", _good_fields(lcsc="C1"), {})]), TODAY)
    ) == ["SC-02"]
    no_lcsc = {k: v for k, v in _good_fields().items() if k != "LCSC"}
    assert _codes(cs.check(tree, _sch(tree, [("R1", "10k", no_lcsc, {})]), TODAY)) == ["SC-02"]


def test_sc03_a_record_no_symbol_uses(tree: Path) -> None:
    _avl(tree, "10k--r-0402-1005metric.yaml", _record("10k", "R_0402_1005Metric"))
    _avl(tree, "100n.yaml", _record("100n", None, mpn="CL10B104KB8NNNC", lcsc="C1591"))
    sch = _sch(tree, [("R1", "10k", _good_fields(), {})])
    assert _codes(cs.check(tree, sch, TODAY)) == ["SC-03"]


def test_do_not_populate_and_references_with_hash_are_not_counted(tree: Path) -> None:
    _avl(tree, "10k--r-0402-1005metric.yaml", _record("10k", "R_0402_1005Metric"))
    sch = _sch(
        tree,
        [
            ("R1", "10k", _good_fields(), {}),
            ("R9", "unknown part", {}, {"dnp": True}),
            ("#X1", "unknown part", {}, {}),
            ("R8", "unknown part", {}, {"in_bom": False}),
        ],
    )
    assert cs.check(tree, sch, TODAY).errors == []


def test_the_footprint_record_comes_first_and_the_value_record_is_the_fallback(tree: Path) -> None:
    _avl(tree, "10k--r-0402-1005metric.yaml", _record("10k", "R_0402_1005Metric"))
    _avl(tree, "10k.yaml", _record("10k", None, mpn="ANY-10K", lcsc=None))
    fallback = {"Footprint": R0603, "MPN": "ANY-10K", "Manufacturer": "UNI-ROYAL", "LCSC": ""}
    sch = _sch(tree, [("R1", "10k", _good_fields(), {}), ("R2", "10k", fallback, {})])
    assert cs.check(tree, sch, TODAY).errors == []


R0603 = "Resistor_SMD:R_0603_1608Metric"


def test_sc04_a_broken_record_stops_the_check(tree: Path) -> None:
    _avl(
        tree,
        "10k--r-0402-1005metric.yaml",
        _record("10k", "R_0402_1005Metric").replace('lcsc: "C25744"', "lcsc: 1"),
    )
    with pytest.raises(avl.AvlError):
        cs.check(tree, _sch(tree, [("R1", "10k", _good_fields(), {})]), TODAY)


def test_sc05_nrnd_needs_an_accepted_decision(tree: Path) -> None:
    decisions = tree / "docs" / "decisions"
    (decisions / "ADR-0901-accepted.md").write_text(
        "# x\n\n- **Status:** Accepted (owner)\n", encoding="utf-8"
    )
    (decisions / "ADR-0902-proposed.md").write_text(
        "# x\n\n- **Status:** Proposed\n", encoding="utf-8"
    )
    (tree / "docs" / "journal" / "2026-12-18-fixture.md").write_text(
        "| # | Decision |\n|---|---|\n| D7 | keep the part |\n", encoding="utf-8"
    )
    sch = _sch(tree, [("R1", "10k", _good_fields(), {})])
    cases = {
        "ADR-0901": [],
        "ADR-0902": ["SC-05"],
        "ADR-0903": ["SC-05"],
        "docs/journal/2026-12-18-fixture.md#D7": [],
        "docs/journal/2026-12-18-fixture.md#D8": ["SC-05"],
    }
    for decision, want in cases.items():
        _avl(
            tree,
            "10k--r-0402-1005metric.yaml",
            _record(
                "10k",
                "R_0402_1005Metric",
                state="nrnd",
                checked="2026-12-18",
                source="docs/journal/2026-12-18-fixture.md",
                decision=decision,
            ),
        )
        assert _codes(cs.check(tree, sch, TODAY)) == want, decision
    _avl(
        tree,
        "10k--r-0402-1005metric.yaml",
        _record(
            "10k",
            "R_0402_1005Metric",
            state="nrnd",
            checked="2026-12-18",
            source="docs/journal/2026-12-18-fixture.md",
            decision=None,
        ),
    )
    assert _codes(cs.check(tree, sch, TODAY)) == ["SC-05"]


def test_sc06_a_named_source_must_exist(tree: Path) -> None:
    _avl(
        tree,
        "10k--r-0402-1005metric.yaml",
        _record(
            "10k",
            "R_0402_1005Metric",
            state="active",
            checked="2026-12-18",
            source="sourcing/snapshots/missing.md",
        ),
    )
    assert _codes(cs.check(tree, _sch(tree, [("R1", "10k", _good_fields(), {})]), TODAY)) == [
        "SC-06"
    ]


def test_sc07_a_waived_ref_with_an_lcsc_number_fails(tree: Path) -> None:
    _avl(tree, "10k--r-0402-1005metric.yaml", _record("10k", "R_0402_1005Metric"))
    write(tree / "sourcing" / "waivers" / "fab_missing_lcsc.txt", "R1 reason of the waiver\n")
    assert _codes(cs.check(tree, _sch(tree, [("R1", "10k", _good_fields(), {})]), TODAY)) == [
        "SC-07"
    ]


def test_sc08_unknown_and_stale_records_are_one_warning_line(tree: Path) -> None:
    _avl(tree, "10k--r-0402-1005metric.yaml", _record("10k", "R_0402_1005Metric"))
    _avl(
        tree,
        "100n.yaml",
        _record(
            "100n",
            None,
            mpn="CL10B104KB8NNNC",
            lcsc="C1591",
            state="active",
            checked="2026-01-01",
            source="docs/journal/2026-12-18-fixture.md",
        ),
    )
    (tree / "docs" / "journal" / "2026-12-18-fixture.md").write_text("x\n", encoding="utf-8")
    sch = _sch(
        tree,
        [
            ("R1", "10k", _good_fields(), {}),
            (
                "C1",
                "100n",
                {"MPN": "CL10B104KB8NNNC", "Manufacturer": "UNI-ROYAL", "LCSC": "C1591"},
                {},
            ),
        ],
    )
    report = cs.check(tree, sch, TODAY)
    assert report.errors == []
    assert len(report.warnings) == 1 and report.warnings[0].startswith("SC-08 2 part record(s)")


def test_the_repository_passes_and_lists_its_warnings() -> None:
    report = cs.check(today=TODAY)
    assert report.errors == []
    assert report.warnings == []  # every record has a dated lifecycle (snapshot of 2026-12-18)
    assert cs.main(["--today", "2026-12-18"]) == 0


def test_the_repository_has_one_record_per_used_key() -> None:
    records = avl.load_records()
    assert len(records) == EXPECTED_RECORDS
