# SPDX-License-Identifier: Apache-2.0
"""Order-cost part swaps of 2026-12-20 (owner decision, HW-026, HW-028).

Journal: 2026-12-20-extended-part-swaps.md. Three part records moved to a basic or
preferred-extended JLCPCB part of the same value and package. The records, the stored
schematic and the stored board must agree, and the old numbers must be gone.
"""

from pathlib import Path

import avl
import pytest

ROOT = Path(__file__).resolve().parents[2]
BOARD = ROOT / "hw" / "kicad" / "board"

# key -> (MPN, manufacturer, LCSC number, old LCSC number, old MPN)
SWAPS = {
    "100n": ("CC0603KRX7R9BB104", "YAGEO", "C14663", "C1591", "CL10B104KB8NNNC"),
    "1n": (
        "0402B102K500NT",
        "FH (Guangdong Fenghua Advanced Tech)",
        "C1523",
        "C14442",
        "CL05B102KB5NNNC",
    ),
    "BZT52C5V1S": ("BZT52C5V1S", "hongjiacheng", "C19077440", "C545356", "BZT52C5V1S"),
    # owner decision of 2026-12-21 (journal D4, D5): value change of R29, part change of TVS1
    "150k": ("0402WGF1503TCE", "UNI-ROYAL", "C25755", "C25760", "0402WGF1803TCE"),
    # owner decision of 2026-12-21 (journal D6): TVS2 on a fee-free part with a known 1 A clamp
    "ESD diode": ("H3V3SD3B", "Zhuhai Hongjiacheng", "C20615802", "C51450", "PESD3V3L1BA,115"),
    "TVS": ("H5VHD3BC", "Zhuhai Hongjiacheng", "C20615804", "C19224", "PESD5V0S1BA,115"),
}


def _entry(key: str) -> dict[str, str]:
    recs = avl.load_records()
    # "100n" has a value-only record (0603, swapped) and a 0402 record (unchanged)
    rec = next(
        r for (k, fp), r in sorted(recs.items(), key=lambda kv: kv[0][1] is not None) if k == key
    )
    return avl.as_entry(rec)


@pytest.mark.parametrize("key", sorted(SWAPS))
def test_the_record_names_the_new_part(key: str) -> None:
    mpn, maker, lcsc, _old, _old_mpn = SWAPS[key]
    e = _entry(key)
    assert (e["MPN"], e["Manufacturer"], e["LCSC"]) == (mpn, maker, lcsc)


@pytest.mark.parametrize("key", sorted(SWAPS))
def test_the_stored_board_files_carry_the_new_number_only(key: str) -> None:
    _mpn, _maker, lcsc, old, _old_mpn = SWAPS[key]
    for name in ("lumnal.kicad_sch", "lumnal.kicad_pcb"):
        text = (BOARD / name).read_text(encoding="utf-8")
        assert f'"{lcsc}"' in text, f"{name} lacks {lcsc}"
        assert f'"{old}"' not in text, f"{name} still has {old}"


def test_the_decision_is_recorded() -> None:
    assert (ROOT / "docs" / "journal" / "2026-12-20-extended-part-swaps.md").is_file()


def test_the_later_decisions_are_recorded() -> None:
    journal = ROOT / "docs" / "journal" / "2026-12-20-extended-part-swaps.md"
    text = journal.read_text(encoding="utf-8")
    assert "| D4 |" in text
    assert "| D5 |" in text
    assert "| D6 |" in text


def test_r29_is_150k_in_the_generator_and_no_180k_record_remains() -> None:
    gen = (ROOT / "hw" / "kicad" / "gen" / "layout_full.py").read_text(encoding="utf-8")
    assert 'parts["R29"] = (*R0402, "150k")' in gen
    assert "180k" not in {k for (k, _fp) in avl.load_records()}
