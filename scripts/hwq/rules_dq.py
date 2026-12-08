# SPDX-License-Identifier: Apache-2.0
"""Settings and DRC rules DQ-01, 02, 03, 05, 06 (plan 12, S4) and DQ-07 (plan 22 S1). DQ-04 is
`drc_strict.py` (needs kicad-cli)."""

from __future__ import annotations

import collections
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from hwq.findings import Finding, RuleNotRunError
from hwq.lint_dru import lint_file
from hwq.pcb import Board
from hwq.policy import Policy
from hwq.thresholds import Thresholds

DRC_REPORT_LISTS = ("violations", "unconnected_items", "schematic_parity")
SEVERITY_KEYS_FILE = Path(__file__).resolve().parent / "rules" / "drc_severity_keys.txt"
EVIDENCE_DIR = "docs/verification/reports/"


def required_drc_keys() -> list[str]:
    """DRC severity keys that DQ-01 requires, from `rules/drc_severity_keys.txt`."""
    lines = SEVERITY_KEYS_FILE.read_text(encoding="utf-8").splitlines()
    return [ln.strip() for ln in lines if ln.strip() and not ln.startswith("#")]


def dq01_severities(pro: dict[str, Any], required: Iterable[str] = ()) -> list[Finding]:
    """Every stated severity is `error`; every key in `required` is stated; nothing is excluded."""
    out = []
    settings = pro.get("board", {}).get("design_settings", {})
    excluded = settings.get("drc_exclusions", [])
    if excluded:
        out.append(
            Finding("DQ-01", "pcb:drc_exclusions", f"{len(excluded)} DRC finding(s) are excluded")
        )
    out.extend(
        Finding("DQ-01", f"pcb:{name}", "severity key is missing (KiCad uses a default)")
        for name in sorted(set(required) - set(settings.get("rule_severities", {})))
    )
    for area, sev in (
        ("pcb", settings.get("rule_severities", {})),
        ("erc", pro.get("erc", {}).get("rule_severities", {})),
    ):
        if not sev:
            out.append(Finding("DQ-01", area, "no rule_severities in the project file"))
        out.extend(
            Finding("DQ-01", f"{area}:{name}", f"severity is {value}, not error")
            for name, value in sorted(sev.items())
            if value != "error"
        )
    return out


def dq02_setting_floors(pro: dict[str, Any], th: Thresholds) -> list[Finding]:
    rules = pro.get("board", {}).get("design_settings", {}).get("rules", {})
    out = []
    for key, floor in sorted(th.floors.items()):
        if key not in rules:
            out.append(Finding("DQ-02", key, "setting is missing"))
        elif float(rules[key]) < floor - 1e-9:
            out.append(Finding("DQ-02", key, f"{float(rules[key]):g} is below the floor {floor:g}"))
    return out


def dq03_dru_floors(dru: Path | None, th: Thresholds) -> list[Finding]:
    if dru is None or not Path(dru).exists():
        return [Finding("DQ-03", "dru", "the board has no .kicad_dru file")]
    return [Finding("DQ-03", name, message) for name, message in lint_file(dru, th)]


def _observed(report: dict[str, Any]) -> collections.Counter[str]:
    c: collections.Counter[str] = collections.Counter()
    for key in DRC_REPORT_LISTS:
        items = report.get(key)
        if isinstance(items, list):
            c.update(str(v.get("type", "")) for v in items)
    ignored = report.get("ignored_checks", 0)
    c["ignored_checks"] += len(ignored) if isinstance(ignored, list) else int(ignored)
    return c


def dq05_waiver_ratchet(
    known_open: dict[str, Any], profile: str, drc_report: dict[str, Any] | None
) -> list[Finding]:
    if drc_report is None:
        raise RuleNotRunError("no stored DRC report to compare the waiver ceilings with")
    entry = known_open.get("drc", {}).get(profile)
    if entry is None:
        raise RuleNotRunError(f"profile {profile} is not in the waiver file")
    seen = _observed(drc_report)
    out = []
    for name, spec in sorted(entry.get("strict_allow", {}).items()):
        if int(spec["max"]) > seen.get(name, 0):
            out.append(
                Finding(
                    "DQ-05",
                    name,
                    f"ceiling {int(spec['max'])} is above the {seen.get(name, 0)} observed",
                )
            )
    return out


def dq06_layer_evidence(board: Board, policy: Policy, root: Path) -> list[Finding]:
    """Layer count equals the policy; for more than two layers a stored two-layer trial of the
    same profile exists under `docs/verification/reports/` and names the profile as a token."""
    out = []
    have = len(board.copper_layers)
    if have != policy.layers.count:
        out.append(
            Finding(
                "DQ-06",
                "layers",
                f"board has {have} copper layers, policy says {policy.layers.count}",
            )
        )
    if not list((root / "docs" / "decisions").glob(f"{policy.layers.adr}-*.md")):
        out.append(Finding("DQ-06", "adr", f"no file for {policy.layers.adr} in docs/decisions"))
    if have > 2:  # noqa: PLR2004
        ev = policy.layers.two_layer_evidence
        if ev is not None and not ev.startswith(EVIDENCE_DIR):
            out.append(
                Finding("DQ-06", "evidence", f"{ev} is not under {EVIDENCE_DIR} (report folder)")
            )
        elif ev is None or not (root / ev).is_file():
            out.append(
                Finding(
                    "DQ-06",
                    "evidence",
                    f"no stored two-layer trial for {policy.layers.board_file}",
                )
            )
        elif not re.search(
            rf"(?<![\w/.-]){re.escape(policy.layers.board_file)}(?![\w/-]|\.\w)",
            (root / ev).read_text(encoding="utf-8"),
        ):
            out.append(
                Finding(
                    "DQ-06",
                    "evidence",
                    f"{ev} does not name the board {policy.layers.board_file}",
                )
            )
    return out


def dq07_silk_refs(board: Board) -> list[Finding]:
    """No free silkscreen text equals a reference designator of the board (after trimming, case
    folding and expanding `${REFERENCE}` to the owning footprint's reference)."""
    refs = {f.ref.casefold() for f in board.footprints if f.ref}
    out = []
    for t in board.silk_texts:
        text = t.text.replace("${REFERENCE}", t.owner_ref or "").strip().casefold()
        if text in refs:
            owner = f" of {t.owner_ref}" if t.owner_ref else ""
            out.append(
                Finding(
                    "DQ-07",
                    f"{t.layer}@{t.x:.3f},{t.y:.3f}",
                    f"free text{owner} '{t.text}' equals a reference designator",
                )
            )
    return out
