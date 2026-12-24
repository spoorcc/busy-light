#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The ID tables of the safety, radio, EMC, privacy and material assessments (plan 33, SYS-054).

Each letter has one home: the document and the section whose table defines its lines. faults()
checks the tables against each other, as the security tables are checked in docs_compliance_data.
A new table needs one line in TABLES, and a rule in faults() if its lines must fit another table.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

SAFE_DOC = "safety-safeguards"
EMC_DOC = "emc-assessment"
RADIO_DOC = "radio-assessment"
DATA_DOC = "personal-data"
STUFF_DOC = "material-assessment"

TABLES = {
    "S": (SAFE_DOC, "2"),  # energy sources
    "G": (SAFE_DOC, "3"),  # safeguards
    "F": (SAFE_DOC, "5"),  # single faults
    "N": (EMC_DOC, "3"),  # noise that leaves the unit
    "I": (EMC_DOC, "5"),  # disturbances that enter it
    "B": (EMC_DOC, "6"),  # measures
    "R": (RADIO_DOC, "4"),  # clauses of EN 300 328
    "L": (RADIO_DOC, "5"),  # locks
    "D": (DATA_DOC, "1"),  # data inventory
    "P": (STUFF_DOC, "2"),  # material groups
}
HOME = {letter: doc for letter, (doc, _) in TABLES.items()}

KINDS = ("Design", "Hardware", "Firmware", "Supply", "Words")
STATES = ("Approved", "Draft", "Open")
STATED = "GBL"  # the tables with a state per line
WEAK = {"Firmware", "Words"}  # what a fault, an update or an attack can remove


@dataclass(frozen=True)
class Line:
    """One table line with its cells by column name."""

    lid: str
    cells: Mapping[str, str]

    def ids(self, letters: str, *columns: str) -> tuple[str, ...]:
        """The IDs with these letters in the named columns, or in all columns."""
        text = " ".join(self.cells[c] for c in columns or self.cells)
        return tuple(dict.fromkeys(re.findall(rf"\b[{letters}]-\d\d\b", text)))

    @property
    def needs(self) -> tuple[str, ...]:
        """The requirements that carry this line."""
        return tuple(re.findall(r"\b(?:SYS|SW|HW|MECH)-\d{3}\b", self.cells["Requirements"]))


Lines = dict[str, dict[str, Line]]


def by_letter(tables: Mapping[str, tuple[list[str], list[list[str]]]]) -> Lines:
    """The lines per letter, from the (column names, rows) of each table."""
    return {
        letter: {r[0]: Line(r[0], dict(zip(names, r, strict=True))) for r in rows}
        for letter, (names, rows) in tables.items()
    }


def bare_hazards(lines: Lines, hazards: Iterable[str]) -> tuple[str, ...]:
    """The hazards that only firmware and words hold back: nothing is left when the code fails."""
    return tuple(h for h in hazards if kinds_against(lines, h) <= WEAK)


def kinds_against(lines: Lines, hazard: str) -> set[str]:
    return {g.cells["Kind"] for g in lines["G"].values() if hazard in g.ids("H", "Works against")}


def faults(lines: Lines, hazards: Iterable[str], parts: Iterable[str]) -> list[str]:
    """What an assessor would find: a line that fits nothing, or a hazard without a barrier."""
    hazards = list(hazards)
    return [
        *_shape(lines),
        *_safety(lines, hazards),
        *_emc(lines),
        *_unused(lines),
        *_materials(lines, list(parts)),
    ]


def _shape(lines: Lines) -> list[str]:
    out = []
    for letter, table in lines.items():
        want = [f"{letter}-{n:02d}" for n in range(1, len(table) + 1)]
        if list(table) != want:
            out.append(f"the lines of table {letter} are not numbered from 01 without a gap")
    for letter in STATED:
        for g in lines[letter].values():
            state = g.cells["State"]
            if state not in STATES:
                out.append(f"{g.lid}: unknown state {state!r}")
            if not g.needs and state != "Open":
                out.append(f"{g.lid} names no requirement and is not Open")
    return out


def _safety(lines: Lines, hazards: list[str]) -> list[str]:
    out = [
        f"{g.lid}: unknown kind {g.cells['Kind']!r}"
        for g in lines["G"].values()
        if g.cells["Kind"] not in KINDS
    ]
    sources = {h for s in lines["S"].values() for h in s.ids("H", "Hazards")}
    out += [f"no energy source leads to {h}" for h in hazards if h not in sources | {"H-15"}]
    out += [f"no safeguard works against {h}" for h in hazards if not kinds_against(lines, h)]
    for f in lines["F"].values():
        acts = f.ids("G", "Safeguards that act")
        held = {h for g in acts if g in lines["G"] for h in lines["G"][g].ids("H", "Works against")}
        out += [
            f"{f.lid}: no named safeguard works against {h}"
            for h in f.ids("H", "Hazards")
            if h not in held
        ]
    return out


def _emc(lines: Lines) -> list[str]:
    """A measure and its noise or disturbance name each other."""
    there = {(x.lid, b) for k in "NI" for x in lines[k].values() for b in x.ids("B", "Measures")}
    back = {(x, b.lid) for b in lines["B"].values() for x in b.ids("NI", "Works against")}
    return [f"{x} and {b} do not name each other" for x, b in sorted(there ^ back)]


def _unused(lines: Lines) -> list[str]:
    used = {i for r in lines["R"].values() for i in r.ids("L", "How the product meets it")}
    out = [f"no clause needs {i}" for i in lines["L"] if i not in used]
    for r in lines["R"].values():
        meets = bool(r.ids("L", "How the product meets it"))
        if meets != (r.cells["Applies"] == "Yes"):
            out.append(f"{r.lid}: a clause that applies needs a lock, and only then")
    return out


def _materials(lines: Lines, parts: list[str]) -> list[str]:
    """Each part record of sourcing/avl/ is in exactly one material group."""
    named = [
        n
        for p in lines["P"].values()
        for n in re.findall(r"`([^`]+)`", p.cells["Records or items"])
    ]
    out = [f"part record {n} is in no material group" for n in parts if n not in named]
    out += [
        f"{n} is in two material groups" for n in sorted({n for n in named if named.count(n) > 1})
    ]
    return out + [f"{n} is not a part record" for n in named if n not in parts]


def lost_ids(texts: Mapping[str, str], known: Iterable[str], letters: str) -> list[str]:
    """IDs in a document that no table defines."""
    have = set(known)
    return [
        f"{name} names {i}, which no table defines"
        for name, text in texts.items()
        for i in sorted(set(re.findall(rf"(?<![\w-])[{letters}]-\d\d(?![\w-])", text)) - have)
    ]
