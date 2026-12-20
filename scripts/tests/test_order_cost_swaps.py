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
