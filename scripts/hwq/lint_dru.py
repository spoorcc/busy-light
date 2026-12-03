# SPDX-License-Identifier: Apache-2.0
"""Linter for KiCad custom-rule files (`.kicad_dru`) against the quality floors (plan 12, S4).

A rule file that KiCad rejects can look like a clean DRC run (guardrails rule 4). This linter
checks what it can read as text: balanced syntax, a name on every rule, only constraint names
from the KiCad custom-rule documentation, units on every value and no minimum below its floor.
It does not prove that KiCad loads the file.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from hwq.sexpr import SexprError, as_str, child, children, parse
from hwq.thresholds import Thresholds

KNOWN_CONSTRAINTS = frozenset(
    {
        "annular_width",
        "assertion",
        "clearance",
        "connection_width",
        "courtyard_clearance",
        "diff_pair_gap",
        "diff_pair_uncoupled",
        "disallow",
        "edge_clearance",
        "hole_clearance",
        "hole_size",
        "hole_to_hole",
        "length",
        "min_resolved_spokes",
        "physical_clearance",
        "physical_hole_clearance",
        "silk_clearance",
        "skew",
        "text_height",
        "text_thickness",
        "thermal_relief_gap",
        "thermal_spoke_width",
        "track_width",
        "via_count",
        "via_diameter",
        "zone_connection",
    }
)
# constraint name -> key of Thresholds.floors
FLOOR_KEY = {
    "clearance": "min_clearance",
    "track_width": "min_track_width",
    "via_diameter": "min_via_diameter",
    "annular_width": "min_via_annular_width",
    "hole_to_hole": "min_hole_to_hole",
    "hole_clearance": "min_hole_clearance",
    "edge_clearance": "min_copper_edge_clearance",
    "silk_clearance": "min_silk_clearance",
    "text_height": "min_text_height",
    "text_thickness": "min_text_thickness",
    "hole_size": "min_through_hole_diameter",
}
VALUE_RE = re.compile(r"^(-?\d+(?:\.\d+)?)(mm|mil|in)$")
UNIT_TO_MM = {"mm": 1.0, "mil": 0.0254, "in": 25.4}


@dataclass(frozen=True)
class Constraint:
    name: str
    minimum: float | None
    unit_error: str | None


@dataclass(frozen=True)
class DruRule:
    name: str
    condition: str | None
    constraints: list[Constraint]


def parse_dru(text: str) -> list[DruRule]:
    """Parse the rules of a `.kicad_dru` text (a `(version 1)` list and `(rule ...)` lists)."""
    root = parse(f"(dru {text})")
    rules = []
    for r in children(root, "rule"):
        name = as_str(r[1]) if len(r) > 1 and not isinstance(r[1], list) else ""
        cond = child(r, "condition")
        constraints = []
        for c in children(r, "constraint"):
            cname = as_str(c[1]) if len(c) > 1 else ""
            minimum: float | None = None
            unit_error: str | None = None
            m = child(c, "min")
            if m is not None and len(m) > 1:
                raw = as_str(m[1])
                match = VALUE_RE.match(raw)
                if match is None:
                    unit_error = raw
                else:
                    minimum = float(match.group(1)) * UNIT_TO_MM[match.group(2)]
            constraints.append(Constraint(cname, minimum, unit_error))
        rules.append(
            DruRule(name, as_str(cond[1]) if cond and len(cond) > 1 else None, constraints)
        )
    return rules


def lint(rules: list[DruRule], th: Thresholds) -> list[tuple[str, str]]:
    """One (rule name, message) per problem."""
    out: list[tuple[str, str]] = []
    for r in rules:
        label = r.name or "(unnamed)"
        if not r.name:
            out.append((label, "a rule has no name"))
        for c in r.constraints:
            if c.name not in KNOWN_CONSTRAINTS:
                out.append((label, f"unknown constraint {c.name!r}"))
            if c.unit_error is not None:
                out.append((label, f"value {c.unit_error!r} has no valid unit (mm, mil or in)"))
            key = FLOOR_KEY.get(c.name)
            if key is not None and c.minimum is not None and c.minimum < th.floors[key] - 1e-9:
                out.append(
                    (
                        label,
                        f"{c.name} minimum {c.minimum:g} mm is below the floor "
                        f"{th.floors[key]:g} mm",
                    )
                )
    return out


def lint_file(path: Path, th: Thresholds) -> list[tuple[str, str]]:
    """Lint a file. A missing or unreadable file or a syntax error is one (path, message)."""
    try:
        text = Path(path).read_text(encoding="utf-8")
        return lint(parse_dru(text), th)
    except (OSError, SexprError) as exc:
        return [(str(path), f"cannot read: {exc}")]
