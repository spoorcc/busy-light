# SPDX-License-Identifier: Apache-2.0
"""Strict DRC run with `rules/strict.kicad_dru` instead of the board's rule file (plan 12, DQ-04).

Usage: drc_strict.py <board.kicad_pcb> [--dru FILE] [--allow known-open.json --drc-profile NAME]
                     [--out report.json]

The board's folder is copied to a temporary directory (project file, library table, `*.pretty`,
schematic). The strict rule file is written as `<stem>.kicad_dru` there, and the run is
`kicad-cli pcb drc --format json --severity-all --exit-code-violations --schematic-parity
--refill-zones`. Every violation, unconnected item, parity item and ignored check counts.
With `--allow`, the `strict_allow` ceilings of the DRC profile are tolerated (DQ-05 keeps them at
or below the observed counts); without it nothing is tolerated.

Exit codes: 0 pass, 1 findings, 2 not run (no kicad-cli, no report, bad input, or a clean run
while the rule file load is not proven).

A rule file that KiCad rejects can look like a clean run. The canary (plan 22 S1b, report
`docs/verification/reports/plan-22-canary.md`) shows that KiCad loads `strict.kicad_dru`, and the
sentinel below checks it again on every run. `LOAD_PROVEN` is True since gate G1; with it False a
clean run would exit 2 (NOT RUN) with a line that says why. Findings exit 1 in both cases.

KiCad 10.0.8 ignores a rule file it rejects (a bad constraint name or a syntax error) without a
message and with the same exit code as a normal run (plan 22 S1b canary). The runner therefore
appends a sentinel rule to its temporary copy of the rule file (the approved file is not changed):
an assertion that is false for every footprint. A loaded rule file makes KiCad report one
`assertion_failure` per footprint; a report without one means the file was not loaded and the run
is NOT RUN, whatever else the report says. The sentinel findings are removed before the tally and
from the report that `--out` writes (which gets the key `load_sentinel_findings` instead).
"""

from __future__ import annotations

import argparse
import collections
import fnmatch
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

VIOLATION_EXIT = 5
DEFAULT_DRU = Path(__file__).resolve().parent / "rules" / "strict.kicad_dru"
REPORT_LISTS = ("violations", "unconnected_items", "schematic_parity")
# Plan 22 gate G1: set on the owner's word, canary report hash in the S1b journal.
LOAD_PROVEN = True
SENTINEL_NAME = "load_sentinel"
SENTINEL_TYPE = "assertion_failure"
SENTINEL_RULE = (
    f'(rule "{SENTINEL_NAME}"\n'
    '\t(constraint assertion "false")\n'
    "\t(condition \"A.Type == 'Footprint'\"))\n"
)
NOT_PROVEN_LINE = "DQ-04 NOT RUN: rule file load not proven (plan 12 S6); the report has no finding"


class NotRunError(Exception):
    """The run could not be done; the message says why (exit code 2)."""


def tally(report: dict[str, Any]) -> collections.Counter[tuple[str, str]]:
    """Count (severity, type) over every finding list; ignored checks count as one class."""
    c: collections.Counter[tuple[str, str]] = collections.Counter()
    for key in REPORT_LISTS:
        items = report.get(key)
        if isinstance(items, list):
            c.update((str(v.get("severity", "")), str(v.get("type", ""))) for v in items)
    ignored = report.get("ignored_checks", 0)
    n = len(ignored) if isinstance(ignored, list) else int(ignored)
    if n:
        c[("ignored", "ignored_checks")] = n
    return c


def judge(counts: collections.Counter[tuple[str, str]], allowed: dict[str, int]) -> list[str]:
    """FAIL lines for classes above their allowance."""
    lines = []
    for (sev, typ), n in sorted(counts.items()):
        limit = allowed.get(typ, 0)
        if n > limit:
            lines.append(f"FAIL {sev} {typ}: {n} > allowed {limit}")
    return lines


def _is_sentinel(finding: Any) -> bool:
    return (
        isinstance(finding, dict)
        and finding.get("type") == SENTINEL_TYPE
        and f"rule '{SENTINEL_NAME}'" in str(finding.get("description", ""))
    )


def strip_sentinel(report: dict[str, Any]) -> tuple[dict[str, Any], int]:
    """The report without the sentinel findings, and how many there were."""
    cleaned = dict(report)
    n = 0
    for key in REPORT_LISTS:
        items = report.get(key)
        if isinstance(items, list):
            kept = [v for v in items if not _is_sentinel(v)]
            n += len(items) - len(kept)
            cleaned[key] = kept
    return cleaned, n


def _load_allowance(path: Path | None, profile: str) -> dict[str, dict[str, Any]]:
    """Entries of `strict_allow` per class: `max` as int, and `refs` / `refs_any` when present."""
    if path is None:
        return {}
    try:
        entry = json.loads(path.read_text(encoding="utf-8"))["drc"][profile]["strict_allow"]
        out: dict[str, dict[str, Any]] = {}
        for k, v in entry.items():
            item: dict[str, Any] = {"max": int(v["max"])}
            for key in ("refs", "refs_any"):
                if key in v:
                    item[key] = [str(r) for r in v[key]]
            out[k] = item
        return out
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise NotRunError(f"waiver file unusable ({exc})") from exc


def _ref_ok(ref: str, patterns: list[str]) -> bool:
    return any(ref == p or (p.endswith("*") and fnmatch.fnmatchcase(ref, p)) for p in patterns)


def _item_refs(violation: dict[str, Any]) -> set[str]:
    """Reference designators named by the items of one finding (`Footprint U1`, `Pad 1 of U1`)."""
    refs: set[str] = set()
    for it in violation.get("items", []):
        desc = str(it.get("description", ""))
        m = re.match(r"Footprint (\S+)", desc) or re.search(r" of (\S+)", desc)
        if m:
            refs.add(m.group(1))
    return refs


def foreign_refs(report: dict[str, Any], entries: dict[str, dict[str, Any]]) -> dict[str, set[str]]:
    """Refs that fail an allowance with `refs` (every ref listed) or `refs_any` (one is enough)."""
    bad: dict[str, set[str]] = {}
    for key in REPORT_LISTS:
        items = report.get(key)
        if not isinstance(items, list):
            continue
        for v in items:
            entry = entries.get(str(v.get("type", "")))
            if entry is None or not ("refs" in entry or "refs_any" in entry):
                continue
            found = _item_refs(v)
            if "refs_any" in entry:
                extra = set() if any(_ref_ok(r, entry["refs_any"]) for r in found) else found
            else:
                extra = {r for r in found if not _ref_ok(r, entry.get("refs", []))}
            if extra:
                bad.setdefault(str(v["type"]), set()).update(extra)
    return bad


def _run_cli(exe: str, board: Path, dru: Path, out: Path | None) -> tuple[int, dict[str, Any]]:
    """Run kicad-cli on a temporary copy of the board folder; return its exit code and report."""
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp) / "board"
        shutil.copytree(board.parent, work)
        (work / (board.stem + ".kicad_dru")).write_text(
            dru.read_text(encoding="utf-8").rstrip("\n") + "\n" + SENTINEL_RULE, encoding="utf-8"
        )
        report_path = Path(tmp) / "drc.json"
        cmd = [
            exe, "pcb", "drc", "--format", "json", "--severity-all", "--exit-code-violations",
            "--schematic-parity", "--refill-zones", "-o", str(report_path), str(work / board.name),
        ]  # fmt: skip
        rc = subprocess.run(cmd, capture_output=True, text=True, check=False).returncode  # noqa: S603
        if rc not in (0, VIOLATION_EXIT) or not report_path.is_file():
            raise NotRunError(f"kicad-cli exit {rc} or no report")
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise NotRunError(f"report unusable ({exc})") from exc
    if not isinstance(report, dict):
        raise NotRunError("report unusable (not an object)")
    report, sentinel_n = strip_sentinel(report)
    if sentinel_n == 0:
        raise NotRunError(
            "the sentinel rule did not fire: the rule file was not loaded (KiCad ignores a rule "
            "file it rejects)"
        )
    if rc != VIOLATION_EXIT:
        raise NotRunError(f"kicad-cli exit {rc} and the report disagree (the sentinel fired)")
    report["load_sentinel_findings"] = sentinel_n
    if out is not None:
        out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return rc, report


def _judge_run(rc: int, report: dict[str, Any], entries: dict[str, dict[str, Any]]) -> list[str]:
    try:
        counts = tally(report)
    except (AttributeError, TypeError, ValueError) as exc:
        raise NotRunError(f"report unusable ({exc})") from exc
    total = sum(counts.values())
    lines = judge(counts, {k: int(v["max"]) for k, v in entries.items()})
    for typ, refs in sorted(foreign_refs(report, entries).items()):
        lines.append(f"FAIL {typ}: refs not in the allow-list: {', '.join(sorted(refs))}")
    print(f"DQ-04 {'FAIL' if lines else 'PASS'} {total} finding(s) in the report")
    return lines


def _profile_of(board: Path) -> str:
    """stitched-<n>l from the copper layers of the board file (plan 22 S3 item 8)."""
    from hwq.boardlayers import SUPPORTED, copper_layers, profile_name  # noqa: PLC0415

    try:
        n = copper_layers(board.read_text(encoding="utf-8"))
    except OSError as exc:
        raise NotRunError(f"cannot read the board: {exc}") from exc
    if n not in SUPPORTED:
        raise NotRunError(f"the board has {n} copper layers (2 or 4 expected)")
    return profile_name(n)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description="Strict DRC run (plan 12, DQ-04).")
    ap.add_argument("board", type=Path)
    ap.add_argument("--dru", type=Path, default=DEFAULT_DRU)
    ap.add_argument("--allow", type=Path)
    ap.add_argument(
        "--drc-profile",
        default=None,
        help="waiver profile; default stitched-<n>l, n = the copper layers of the board file",
    )
    ap.add_argument("--out", type=Path)
    args = ap.parse_args(argv)
    try:
        if args.drc_profile is None:
            args.drc_profile = _profile_of(args.board)
        exe = shutil.which("kicad-cli")
        if exe is None:
            raise NotRunError("kicad-cli not found")
        if not args.board.is_file() or not args.dru.is_file():
            raise NotRunError("board or rule file missing")
        allowed = _load_allowance(args.allow, args.drc_profile)
        rc, report = _run_cli(exe, args.board, args.dru, args.out)
        lines = _judge_run(rc, report, allowed)
    except NotRunError as exc:
        print(f"DQ-04 NOT RUN: {exc}")
        return 2
    for line in lines:
        print("  " + line)
    if lines:
        return 1
    if not LOAD_PROVEN:
        print(NOT_PROVEN_LINE)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
