# SPDX-License-Identifier: Apache-2.0
"""Sourcing fields (MPN, manufacturer, supplier number) for the schematic BOM (HW-008, HW-010, HW-026, HW-027).

The fields come from the part records of `sourcing/avl/` (plan 26, ADR-0037), loaded and checked by
`scripts/avl.py`, which fails closed. A part that has no record gets empty fields, and `pcb_fabreview.py`
reports it as missing an MPN. Never add a number from memory: a record names its provenance and its
source. Key: the part Value text of the netlist, with the footprint name for a value-and-footprint record.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))
import avl  # noqa: E402

_RECORDS = avl.load_records()

# Value-only records (footprint null), keyed by the Value text.
SOURCING = {key: avl.as_entry(rec) for (key, fp), rec in _RECORDS.items() if fp is None}
# Value-and-footprint records, keyed by (Value text, footprint name without the library).
SOURCING_BY_FP = {(key, fp): avl.as_entry(rec) for (key, fp), rec in _RECORDS.items() if fp is not None}

FIELDS = ("MPN", "Manufacturer", "LCSC")


def sourcing_fields(value: str, footprint: str = "") -> dict[str, str]:
    """Return the three BOM fields of a part value (and footprint, for package-specific parts); empty when it has no
    record."""
    rec = avl.resolve(value, footprint, _RECORDS)
    entry = avl.as_entry(rec) if rec is not None else {}
    return {k: entry.get(k, "") for k in FIELDS}
