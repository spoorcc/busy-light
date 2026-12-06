"""Regression tests for scripts/check_part_evidence.py and scripts/part_evidence.py."""

from __future__ import annotations

import copy
import io
from contextlib import redirect_stdout
from pathlib import Path
from typing import Any

import check_part_evidence as cpe
import part_evidence as pe
import pint
import pytest
import yaml

AGENT_AI = {"kind": "ai", "name": "model-a/extractor"}
AGENT_AI_2 = {"kind": "ai", "name": "model-b/reviewer"}
AGENT_HUMAN = {"kind": "human", "name": "owner"}


def base_file() -> dict[str, Any]:
    return {
        "schema_version": 1,
        "part": {
            "key": "XPART",
            "mpn": "XPART",
            "manufacturer": "Acme",
            "selection": "chosen",
            "package": {"code": "DBV"},
            "used_in": ["U1"],
        },
        "documents": [
            {
                "id": "ds",
                "title": "t",
                "origin": "manufacturer",
                "file": "x.pdf",
                "sha256": "0" * 64,
            }
        ],
        "defaults": {
            "source_document": "ds",
            "method": "extracted",
            "extracted_by": AGENT_AI,
            "extracted_on": "2026-11-05",
            "status": "unverified",
            "package": "DBV",
        },
        "pins": [
            {
                "id": "XPART.pin.1",
                "pin": "1",
                "name": "IN",
                "pin_type": "power",
                "source": {"page": 1, "quote": "IN 1 power"},
            }
        ],
        "claims": [
            {
                "id": "XPART.vin.max",
                "parameter": "Input voltage",
                "min": 1,
                "typ": 2,
                "max": 3,
                "unit": "V",
                "source": {"page": 1, "quote": "VIN 1 2 3 V"},
            }
        ],
    }


def write_dir(tmp_path: Path, *files: dict[str, Any]) -> Path:
    folder = tmp_path / "parts"
    folder.mkdir()
    for n, data in enumerate(files):
        (folder / f"{data['part']['key'].lower()}{'' if n == 0 else n}.yaml").write_text(
            yaml.safe_dump(data, sort_keys=False), encoding="utf-8"
        )
    return folder


def run(
    folder: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, *extra: str
) -> tuple[int, str]:
    monkeypatch.setenv("BUSY_LIGHT_DATASHEETS", str(tmp_path / "no-such-folder"))
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = cpe.main(["--evidence-dir", str(folder), *extra])
    return code, buf.getvalue()


def check(data: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[int, str]:
    return run(write_dir(tmp_path, data), monkeypatch, tmp_path)


def test_valid_file_passes_and_skips_datasheet_checks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    code, out = check(base_file(), monkeypatch, tmp_path)
    assert code == 0, out
    assert "NOT RUN: sha256 and quote-on-page checks" in out


def test_missing_required_field_is_reported(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    del data["claims"][0]["parameter"]
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "'parameter' is a required property" in out


def test_quantity_claim_needs_a_unit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    del data["claims"][0]["unit"]
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "XPART.vin.max" in out


def test_duplicate_id_is_reported(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"].append(copy.deepcopy(data["claims"][0]))
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "duplicate id XPART.vin.max" in out


def test_duplicate_id_across_files_is_reported(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    one = base_file()
    two = base_file()
    two["part"]["key"] = "XPART"
    code, out = run(write_dir(tmp_path, one, two), monkeypatch, tmp_path)
    assert code == 1 and "duplicate id" in out


def test_id_prefix_must_match_part_key(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0]["id"] = "OTHER.vin.max"
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "must start with 'XPART.'" in out


def test_unparseable_unit_is_reported(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0]["unit"] = "furlongs_per_fortnight_x"
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "not parseable by pint" in out


@pytest.mark.parametrize(
    "unit", ["V", "mA", "kohm", "uF", "ns", "degC", "K/W", "percent", "dimensionless"]
)
def test_units_used_in_the_repository_parse(unit: str) -> None:
    assert cpe.check_unit(pint.UnitRegistry(), unit) is None


def test_min_typ_max_order_is_checked(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0].update({"min": 5, "typ": 2, "max": 3})
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "min <= typ <= max violated" in out


def test_verified_needs_verifier_and_date(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0]["status"] = "verified"
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "'verified_by' is a required property" in out


def test_verified_by_the_extractor_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    data["claims"][0].update(
        {"status": "verified", "verified_by": AGENT_AI, "verified_on": "2026-11-06"}
    )
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "verified_by equals extracted_by" in out


def test_verified_by_a_different_ai_name_is_accepted(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    data["claims"][0].update(
        {"status": "verified", "verified_by": AGENT_AI_2, "verified_on": "2026-11-06"}
    )
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 0, out


def test_a_human_may_verify_their_own_extraction(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    data["claims"][0].update(
        {
            "method": "human-read",
            "extracted_by": AGENT_HUMAN,
            "status": "verified",
            "verified_by": AGENT_HUMAN,
            "verified_on": "2026-11-06",
        }
    )
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 0, out


def test_same_ai_name_with_other_session_is_still_the_extractor(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    other = {**AGENT_AI, "session": "later"}
    data["claims"][0].update(
        {"status": "verified", "verified_by": other, "verified_on": "2026-11-06"}
    )
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "different name" in out


def test_source_missing_must_not_hold_a_number(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    data["claims"] = [
        {
            "id": "XPART.vin.max",
            "parameter": "p",
            "status": "source-missing",
            "notes": "n",
            "max": 5,
        }
    ]
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1


def test_source_missing_needs_notes(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"] = [{"id": "XPART.vin.max", "parameter": "p", "status": "source-missing"}]
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "'notes' is a required property" in out


def test_long_quote_is_refused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0]["source"]["quote"] = "word " * 80
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "quote" in out


def test_two_sentence_quote_is_refused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0]["source"]["quote"] = "The first sentence. The second sentence."
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "more than one sentence" in out


def test_value_must_occur_in_the_quote(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0]["max"] = 30
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "max 30 does not occur as a number in the quote" in out


def test_unknown_document_is_reported(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0]["source"]["document"] = "other"
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "is not in documents" in out


def test_computed_from_needs_derived_from(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0]["method"] = "computed-from"
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "derived_from" in out


def test_derived_from_must_exist(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["claims"][0].update({"method": "computed-from", "derived_from": ["XPART.nothing.here"]})
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "does not exist" in out


def test_formula_with_undeclared_variable_is_refused(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    claim = data["claims"][0]
    for key in ("min", "typ", "max", "unit"):
        del claim[key]
    claim["formula"] = {"expression": "2 * R + q", "variables": {"R": "ohm"}, "unit": "V"}
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "undeclared variable 'q'" in out


def test_formula_with_a_call_is_refused(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    claim = data["claims"][0]
    for key in ("min", "typ", "max", "unit"):
        del claim[key]
    claim["formula"] = {"expression": "__import__('os')", "variables": {}, "unit": "V"}
    code, out = check(data, monkeypatch, tmp_path)
    assert code == 1 and "only ln, log, exp and sqrt" in out


NETLIST = """(export (components
 (comp (ref "U1") (value "X"))
 (comp (ref "U2") (value "Y")))
 (nets
  (net (code "1") (name "A")
   (node (ref "U1") (pin "1") (pinfunction "IN") (pintype "passive"))
   (node (ref "U1") (pin "7") (pinfunction "OOPS") (pintype "passive"))
   (node (ref "U2") (pin "1") (pintype "passive")))))
"""


def test_used_in_must_exist_in_the_netlist(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    data = base_file()
    data["part"]["used_in"] = ["U1", "U9"]
    net = tmp_path / "x.net"
    net.write_text(NETLIST, encoding="utf-8")
    code, out = run(write_dir(tmp_path, data), monkeypatch, tmp_path, "--netlist", str(net))
    assert code == 1 and "used_in 'U9' is not in the netlist" in out


def test_subset_netlist_turns_absent_refs_into_a_note(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    data["part"]["used_in"] = ["U1", "U9"]
    net = tmp_path / "x.net"
    net.write_text(NETLIST, encoding="utf-8")
    code, out = run(
        write_dir(tmp_path, data), monkeypatch, tmp_path, "--netlist", str(net), "--subset-netlist"
    )
    assert code == 0 and "not in the subset netlist" in out


def test_pin_mismatch_is_reported_and_can_fail(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    net = tmp_path / "x.net"
    net.write_text(NETLIST, encoding="utf-8")
    folder = write_dir(tmp_path, data)
    code, out = run(folder, monkeypatch, tmp_path, "--netlist", str(net))
    assert code == 0 and "netlist pin '7' (OOPS) is not in the XPART table" in out
    code, out = run(folder, monkeypatch, tmp_path, "--netlist", str(net), "--fail-on-pin-mismatch")
    assert code == 1


def test_parse_netlist_reads_refs_and_pins(tmp_path: Path) -> None:
    net = tmp_path / "x.net"
    net.write_text(NETLIST, encoding="utf-8")
    pins = cpe.parse_netlist(net)
    assert set(pins) == {"U1", "U2"} and ("1", "IN") in pins["U1"]


def test_normalise_unifies_dashes_spaces_and_micro() -> None:
    assert cpe.normalise("–0.3  µA\n x") == cpe.normalise("-0.3 μA x")


# -- the consumer function -------------------------------------------------------------------


def consumer_dir(tmp_path: Path, status: str) -> Path:
    data = base_file()
    if status == "verified":
        data["claims"][0].update(
            {"status": "verified", "verified_by": AGENT_AI_2, "verified_on": "x"}
        )
    elif status == "source-missing":
        data["claims"] = [{"id": "XPART.vin.max", "parameter": "p", "status": status, "notes": "n"}]
    return write_dir(tmp_path, data)


def test_load_claim_returns_a_verified_value(tmp_path: Path) -> None:
    value = pe.load_claim("XPART.vin.max", evidence_dir=consumer_dir(tmp_path, "verified"))
    assert (value.min, value.typ, value.max, value.unit) == (1, 2, 3, "V")
    assert value.quantity("max").to("mV").magnitude == pytest.approx(3000)


def test_load_claim_refuses_an_unverified_value(tmp_path: Path) -> None:
    folder = consumer_dir(tmp_path, "unverified")
    with pytest.raises(pe.UnverifiedClaimError):
        pe.load_claim("XPART.vin.max", evidence_dir=folder)
    assert (
        pe.load_claim("XPART.vin.max", allow_unverified=True, evidence_dir=folder).status
        == "unverified"
    )


def test_load_claim_never_returns_a_source_missing_claim(tmp_path: Path) -> None:
    folder = consumer_dir(tmp_path, "source-missing")
    with pytest.raises(pe.UnverifiedClaimError):
        pe.load_claim("XPART.vin.max", allow_unverified=True, evidence_dir=folder)


def test_load_claim_unknown_id(tmp_path: Path) -> None:
    with pytest.raises(pe.ClaimNotFoundError):
        pe.load_claim("XPART.nope", evidence_dir=consumer_dir(tmp_path, "verified"))


def test_load_claim_applies_file_defaults(tmp_path: Path) -> None:
    folder = consumer_dir(tmp_path, "unverified")
    item = pe.load_claim("XPART.vin.max", allow_unverified=True, evidence_dir=folder)
    assert item.status == "unverified"


def footprint_netlist(*comps: tuple[str, str]) -> str:
    """A netlist whose components carry a footprint: (reference, footprint) pairs."""
    body = "\n".join(f'  (comp (ref "{r}") (value "v") (footprint "{f}"))' for r, f in comps)
    return f"(export (components\n{body})\n (nets))\n"


LED_2020 = "LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm"
CAP_0603 = "Capacitor_SMD:C_0603_1608Metric"
CAP_0402 = "Capacitor_SMD:C_0402_1005Metric"


def netlist_run(
    comps: list[tuple[str, str]], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> tuple[int, str]:
    data = base_file()
    data["part"]["used_in"] = ["U1"]
    net = tmp_path / "x.net"
    net.write_text(
        footprint_netlist(("U1", "Package_TO_SOT_SMD:SOT-23-5"), *comps), encoding="utf-8"
    )
    return run(write_dir(tmp_path, data), monkeypatch, tmp_path, "--netlist", str(net))


def test_an_unlisted_0603_capacitor_in_the_netlist_is_an_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    code, out = netlist_run([("C99", CAP_0603)], monkeypatch, tmp_path)
    assert code == 1 and "C99" in out and "is in no used_in" in out


def test_an_unlisted_led_in_the_netlist_is_an_error(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    code, out = netlist_run([("D77", LED_2020)], monkeypatch, tmp_path)
    assert code == 1 and "D77" in out and "is in no used_in" in out


def test_an_unlisted_0402_capacitor_is_a_note(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    code, out = netlist_run([("C98", CAP_0402)], monkeypatch, tmp_path)
    assert code == 0 and "C98" in out and "in no used_in" in out and "ERROR" not in out


def test_a_listed_led_and_capacitor_pass_the_reverse_check(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    data = base_file()
    data["part"]["used_in"] = ["U1", "D1", "C8"]
    net = tmp_path / "x.net"
    net.write_text(
        footprint_netlist(("U1", "X"), ("D1", LED_2020), ("C8", CAP_0603)), encoding="utf-8"
    )
    code, out = run(write_dir(tmp_path, data), monkeypatch, tmp_path, "--netlist", str(net))
    assert code == 0 and "is in no used_in" not in out


def test_parse_footprints_reads_the_footprint_of_each_component(tmp_path: Path) -> None:
    net = tmp_path / "x.net"
    net.write_text(footprint_netlist(("D1", LED_2020), ("C8", CAP_0603)), encoding="utf-8")
    assert cpe.parse_footprints(net) == {"D1": LED_2020, "C8": CAP_0603}


STALE_USED_IN = ("Q2", "Q3", "U13", "D_Z1", "D_Z2", "D_Z3", "C27", "R7", "R13", "U12")
R58_NETLIST = Path(__file__).parent.parent / "hw/kicad/spike-gate/tests/data/full-r58.net"


def committed_used_in() -> set[str]:
    refs: set[str] = set()
    for path in sorted(pe.PARTS_DIR.glob("*.yaml")):
        refs |= set(yaml.safe_load(path.read_text(encoding="utf-8"))["part"]["used_in"])
    return refs


def test_committed_used_in_has_no_stale_reference() -> None:
    assert not set(STALE_USED_IN) & committed_used_in()


def test_committed_evidence_lists_the_r58_leds_and_capacitors() -> None:
    refs = committed_used_in()
    assert {f"D{i}" for i in range(1, 37)} <= refs
    assert {f"C{i}" for i in (*range(8, 24), *range(35, 55))} <= refs


def test_committed_evidence_checks_against_the_r58_netlist(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    code, out = run(pe.PARTS_DIR, monkeypatch, tmp_path, "--netlist", str(R58_NETLIST))
    assert code == 0, out


def test_the_r58_netlist_outside_the_footprint_rule_is_a_note(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    code, out = run(pe.PARTS_DIR, monkeypatch, tmp_path, "--netlist", str(R58_NETLIST))
    assert code == 0
    for ref in ("C24", "C25", "C26", "C32", "C33", "C34", "DZ1", "DZ14", "DZ15"):
        assert ref in out, ref


# -- the committed evidence ------------------------------------------------------------------


def test_committed_evidence_files_pass_the_schema_checks(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    code, out = run(pe.PARTS_DIR, monkeypatch, tmp_path)
    assert code == 0, out


# ------------------------------------------------------------------ profile r58r8 (plan 13 S4)
REPO = Path(__file__).resolve().parents[1]
REV8_NETLIST = REPO / "hw" / "kicad" / "spike-gate" / "tests" / "data" / "full-r58r8.net"
# The 20 gate parts that the profile r58r8 removes (layout_full.GATE_PARTS) and R_ILIM2/R_ILIM3 sit
# in `used_in` lines that stay on r58 until plan 11 S6.
REV8_REMOVED = [
    "U3",
    "U4",
    "U14",
    "U15",
    "DZ14",
    "DZ15",
    "R_SU14",
    "R_SU15",
    "R_ILIM2",
    "R_ILIM3",
    "R2",
    "R3",
    "R4",
    "R5",
    "R18",
    "R19",
    "R14",
    "R15",
    "C24",
    "C25",
]


def copy_evidence_without(tmp_path: Path, refs: set[str]) -> Path:
    """Copy hw/evidence/parts to a temp folder; drop `- REF` items from every `used_in` list."""
    folder = tmp_path / "parts-copy"
    folder.mkdir()
    for src in sorted((REPO / "hw" / "evidence" / "parts").glob("*.yaml")):
        out: list[str] = []
        in_list = False
        for line in src.read_text(encoding="utf-8").splitlines(keepends=True):
            if line.strip() == "used_in:":
                in_list = True
            elif in_list and line.lstrip().startswith("- "):
                if line.strip()[2:].strip() in refs:
                    continue
            else:
                in_list = False
            out.append(line)
        (folder / src.name).write_text("".join(out), encoding="utf-8")
    return folder


def used_in_errors(out: str) -> set[str]:
    return {
        line.split("used_in '")[1].split("'")[0]
        for line in out.splitlines()
        if "used_in '" in line and "is not in the netlist" in line
    }


def test_r58r8_netlist_names_only_the_removed_refs_as_stale_used_in(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Stored evidence files keep the gate refs until S6: the r58r8 netlist rejects only those."""
    folder = copy_evidence_without(tmp_path, set())
    _code, out = run(folder, monkeypatch, tmp_path, "--netlist", str(REV8_NETLIST))
    stale = used_in_errors(out)
    assert stale
    assert stale <= set(REV8_REMOVED), sorted(stale - set(REV8_REMOVED))


def test_r58r8_netlist_passes_the_used_in_check_once_the_removed_refs_are_dropped(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    folder = copy_evidence_without(tmp_path, set(REV8_REMOVED))
    _code, out = run(folder, monkeypatch, tmp_path, "--netlist", str(REV8_NETLIST))
    assert used_in_errors(out) == set()
    assert "netlist full-r58r8.net: used_in checked" in out
    # the stored evidence files themselves are not touched by this test
    stored_file = REPO / "hw" / "evidence" / "parts" / "ilim-resistors.yaml"
    stored = stored_file.read_text(encoding="utf-8")
    assert "- R_ILIM2" in stored
