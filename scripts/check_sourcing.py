# SPDX-License-Identifier: Apache-2.0
"""Offline sourcing check of the stored schematic against the part records (plan 26 S3, ADR-0037).

Errors (exit 1):
  SC-01 a populated symbol has no part record (populated: not a power symbol or flag, in the BOM,
        reference not starting with `#`, not do-not-populate)
  SC-02 the MPN, Manufacturer or LCSC field of a populated symbol differs from its record
  SC-03 a part record is used by no populated symbol
  SC-04 a shop record or part record does not follow its format (`scripts/avl.py`, fails closed)
  SC-05 a record with lifecycle `nrnd` or `eol` names no existing owner decision (an ADR whose first
        `**Status:**` line starts with `Accepted`, or a journal file with exactly one row `| Dn |`)
  SC-06 a source named by a record, or by a shop fact, is a path that does not exist
  SC-07 a ref of `sourcing/waivers/fab_missing_lcsc.txt` whose record has an LCSC number
Warning (exit unchanged): SC-08, one summary line: lifecycle `unknown` or `checked_on` over 90 days.

Usage: python3 -I scripts/check_sourcing.py [--today YYYY-MM-DD]
Exit: 0 no error; 1 errors; 2 input error, or PyYAML missing (NOT RUN).
"""

from __future__ import annotations

import argparse
import importlib
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
_missing = ""
avl: Any = None  # scripts/avl.py (needs PyYAML)
hsch: Any = None  # hwq schematic loader
try:
    avl = importlib.import_module("avl")
    hsch = importlib.import_module("hwq.sch")
except ImportError as exc:
    _missing = str(exc)

SCHEMATIC = ROOT / "hw" / "kicad" / "board" / "lumnal.kicad_sch"
DECISIONS = ROOT / "docs" / "decisions"
STALE_DAYS = 90
NEEDS_DECISION = frozenset({"nrnd", "eol"})
URL = re.compile(r"^[a-z]+://")
Records = dict[tuple[str, str | None], dict[str, Any]]


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def error(self, code: str, where: str, msg: str) -> None:
        self.errors.append(f"{code} {where}: {msg}")


def populated(sch: Any) -> list[Any]:
    """Symbols that go to the BOM (plan 26 A3): the SQ-19 predicate and not do-not-populate."""
    return [
        s
        for s in sch.symbols
        if not (s.is_power or s.is_flag or not s.in_bom or s.ref.startswith("#") or s.dnp)
    ]


def footprint_name(sym: Any) -> str:
    fp = sym.fields.get("Footprint")
    return fp.value.split(":", 1)[-1] if fp is not None else ""


def read_waiver_refs(path: Path) -> list[str]:
    """The refs of the waiver list: one ref per line, then the reason; `#` starts a comment."""
    if not path.exists():
        return []
    refs = []
    for line in path.read_text(encoding="utf-8").splitlines():
        text = line.split("#", 1)[0].strip()
        if text:
            refs.append(text.split(None, 1)[0])
    return refs


def adr_is_accepted(path: Path) -> bool:
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("- **Status:**"):
            return line[len("- **Status:**") :].strip().startswith("Accepted")
    return False


def decision_exists(decision: str, root: Path = ROOT) -> bool:
    """SC-05: an accepted ADR (first Status line), or a journal file with one row `| Dn |`."""
    if decision.startswith("ADR-"):
        matches = sorted((root / "docs" / "decisions").glob(f"{decision}-*.md"))
        return len(matches) == 1 and adr_is_accepted(matches[0])
    path_text, _, row = decision.partition("#")
    journal = root / path_text
    if not row or not journal.is_file():
        return False
    rows = re.findall(rf"^\|\s*{re.escape(row)}\s*\|", journal.read_text(encoding="utf-8"), re.M)
    return len(rows) == 1


def _is_stale(life: dict[str, Any], today: date) -> bool:
    checked = (
        datetime.strptime(life["checked_on"], "%Y-%m-%d").date() if life["checked_on"] else today
    )
    return (today - checked).days > STALE_DAYS


def label(ident: tuple[str, str | None]) -> str:
    key, fp = ident
    return f"{key!r} {fp}" if fp else f"{key!r}"


def check_symbols(report: Report, sch: Any, records: Records) -> set[tuple[str, str | None]]:
    """SC-01 and SC-02 for every populated symbol; returns the records that are used."""
    used: set[tuple[str, str | None]] = set()
    for sym in populated(sch):
        rec = avl.resolve(sym.value, footprint_name(sym), records)
        where = f"{sym.ref} ({sym.value})"
        if rec is None:
            report.error("SC-01", where, "no part record")
            continue
        used.add((rec["key"], rec["footprint"]))
        want = {
            "MPN": rec["part"]["mpn"],
            "Manufacturer": rec["part"]["manufacturer"],
            "LCSC": rec["order_numbers"].get("lcsc", ""),
        }
        for name, expected in want.items():
            got = sym.fields[name].value if name in sym.fields else ""
            if got != expected:
                report.error("SC-02", where, f"{name} is {got!r}, the record says {expected!r}")
    return used


def check_records(
    report: Report, root: Path, records: Records, used: set[tuple[str, str | None]], today: date
) -> None:
    """SC-03, SC-05, SC-06 for every record, and the SC-08 summary."""
    stale_or_unknown = 0
    for ident in sorted(records, key=str):
        rec = records[ident]
        life = rec["lifecycle"]
        where = label(ident)
        if ident not in used:
            report.error("SC-03", where, "no populated symbol uses this record")
        if life["state"] in NEEDS_DECISION and not (
            life["decision"] is not None and decision_exists(life["decision"], root)
        ):
            report.error(
                "SC-05",
                where,
                f"state {life['state']} needs an existing decision, has {life['decision']!r}",
            )
        source = life["source"]
        if source is not None and not URL.match(source) and not (root / source).exists():
            report.error("SC-06", where, f"source {source} does not exist")
        if life["state"] == "unknown" or _is_stale(life, today):
            stale_or_unknown += 1
    if stale_or_unknown:
        report.warnings.append(
            f"SC-08 {stale_or_unknown} part record(s): lifecycle unknown or check older than "
            f"{STALE_DAYS} days"
        )


def check_shops(report: Report, root: Path, suppliers: dict[str, dict[str, Any]]) -> None:
    for name, shop in suppliers.items():
        for i, fact in enumerate(shop["facts"]):
            source = fact["source"]
            if not URL.match(source) and not (root / source).exists():
                report.error("SC-06", f"shop {name} fact {i}", f"source {source} does not exist")


def check_waivers(report: Report, root: Path, sch: Any, records: Records) -> None:
    by_ref = {sym.ref: sym for sym in sch.symbols}
    for ref in read_waiver_refs(root / "sourcing" / "waivers" / "fab_missing_lcsc.txt"):
        sym = by_ref.get(ref)
        if sym is None:
            continue
        rec = avl.resolve(sym.value, footprint_name(sym), records)
        if rec is not None and rec["order_numbers"].get("lcsc"):
            report.error("SC-07", ref, "waived as missing an LCSC number, but its record has one")


def check(root: Path = ROOT, schematic: Path = SCHEMATIC, today: date | None = None) -> Report:
    """Every rule of the module docstring. Raises on an input problem (main() gives exit 2)."""
    report = Report()
    suppliers = avl.load_suppliers(root / "sourcing" / "suppliers")
    records = avl.load_records(root / "sourcing" / "avl", suppliers)
    sch = hsch.load(schematic)
    used = check_symbols(report, sch, records)
    check_records(report, root, records, used, today or date.today())
    check_shops(report, root, suppliers)
    check_waivers(report, root, sch, records)
    return report


def main(argv: list[str] | None = None) -> int:
    if avl is None:
        print(f"check_sourcing: a module is missing ({_missing}); NOT RUN", file=sys.stderr)
        return 2
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument(
        "--today", type=date.fromisoformat, default=None, help="date for the age checks"
    )
    a = ap.parse_args(argv)
    try:
        report = check(today=a.today)
    except Exception as exc:  # any input problem stops the check with exit 2 (fail closed)
        print(f"check_sourcing: input error: {exc}", file=sys.stderr)
        return 2
    for line in report.errors:
        print(f"ERROR {line}")
    for line in report.warnings:
        print(f"WARN {line}")
    print(f"check_sourcing: {len(report.errors)} error(s), {len(report.warnings)} warning line(s)")
    return 1 if report.errors else 0


if __name__ == "__main__":
    sys.exit(main())
