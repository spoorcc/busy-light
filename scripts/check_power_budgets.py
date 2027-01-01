#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Fail when the firmware budgets differ from the owner-approved table (plan 13 S2, SW-011 (9)).

The table is docs/verification/power-budgets.json (written by hw/sim/scripts/power_budget.py). The
Kconfig defaults of sw/app/Kconfig.lumnal and every LUMNAL value in sw/app/prj.conf must
equal it. The script never changes a file and never approves anything.

Usage: check_power_budgets.py [--root DIR] [--budgets FILE] [--kconfig FILE] [--prj FILE]
                              [--report FILE] [--require-approved]
Exit: 0 all values equal, 1 a difference, a hash mismatch or a schema error, 2 a missing file.

Schema read here (version 2): "status" begins with "Approved" or "Proposed"; "chips" has one entry
for each chip, for example "esp32c6", with its own "status" and "budget_ua" {DEFAULT, HIGH_LOCKED,
HIGH}; "led_model" {n_led, i_ch_ua [r, g, b], i_dark_ua} is the same for all chips. In Kconfig a
default can have the condition `if SOC_SERIES_<CHIP>`; each chip gets the first default that fits.
Optional keys of plan 13 section 4: "high_unlocked" (bool, default false), "report_sha256" (checked
against the report when present, a note is printed when absent), "approval_note" (a path; when
absent the path named in "status" is used). --require-approved also needs the status "Approved" and
an existing approval note file, for the table and for each chip.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BUDGETS = "docs/verification/power-budgets.json"
KCONFIG = "sw/app/Kconfig.lumnal"
PRJ = "sw/app/prj.conf"
REPORT = "docs/verification/reports/power-budget-no-gate.md"

EXIT_OK = 0
EXIT_DIFF = 1
EXIT_MISSING = 2

LEVELS = ("DEFAULT", "HIGH_LOCKED", "HIGH")
SYMBOL_PREFIX = "LUMNAL_"
NOTE_RE = re.compile(r"docs/[A-Za-z0-9_./-]+\.md")
CHIP_RE = re.compile(r"[a-z0-9]+")
SERIES_PREFIX = "SOC_SERIES_"


class SchemaError(Exception):
    """The budget table does not have the expected shape."""


def expect_int(value: object, where: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool):
        raise SchemaError(f"{where} is not an integer: {value!r}")
    return value


def chips_of(table: dict[str, Any]) -> dict[str, dict[str, Any]]:
    chips = table.get("chips")
    if not isinstance(chips, dict) or not chips:
        raise SchemaError('"chips" must be an object with at least one chip')
    for name, chip in chips.items():
        if CHIP_RE.fullmatch(name) is None or not isinstance(chip, dict):
            raise SchemaError(f'"chips.{name}" must be a lower-case name with an object')
        status_word(chip)
    return chips


def expected_symbols(table: dict[str, Any], chip: dict[str, Any]) -> dict[str, str]:
    """The Kconfig symbols (without prefix) and their approved values for one chip, as text."""
    out: dict[str, str] = {}
    budget = chip.get("budget_ua")
    led = table.get("led_model")
    if not isinstance(budget, dict) or not isinstance(led, dict):
        raise SchemaError('"budget_ua" and "led_model" must be objects')
    for level in LEVELS:
        if level not in budget:
            raise SchemaError(f'"budget_ua" has no row {level}')
        out[f"BUDGET_{level}_UA"] = str(expect_int(budget[level], f"budget_ua.{level}"))
    out["LED_COUNT"] = str(expect_int(led.get("n_led"), "led_model.n_led"))
    ch = led.get("i_ch_ua")
    if not isinstance(ch, list) or len(ch) != len("RGB"):
        raise SchemaError('"led_model.i_ch_ua" must be a list of three integers')
    for name, value in zip("RGB", ch, strict=True):
        out[f"LED_I_CH_UA_{name}"] = str(expect_int(value, f"led_model.i_ch_ua[{name}]"))
    out["LED_I_DARK_UA"] = str(expect_int(led.get("i_dark_ua"), "led_model.i_dark_ua"))
    unlocked = table.get("high_unlocked", False)
    if not isinstance(unlocked, bool):
        raise SchemaError('"high_unlocked" must be true or false')
    out["HIGH_UNLOCKED"] = "y" if unlocked else "n"
    return out


def status_word(table: dict[str, Any]) -> str:
    status = table.get("status")
    if not isinstance(status, str):
        raise SchemaError('"status" must be a string')
    match = re.match(r"(Approved|Proposed)\b", status, re.IGNORECASE)
    if match is None:
        raise SchemaError('"status" must begin with Approved or Proposed')
    return match.group(1).lower()


def kconfig_defaults(text: str, series: str) -> dict[str, str]:
    """The `default` of every `config LUMNAL_*` entry (symbol name without prefix) for one chip.

    As Kconfig does: the first default that applies. A condition on another chip series is skipped.
    The script cannot evaluate any other condition, so that text stays in the value and the
    comparison fails."""
    out: dict[str, str] = {}
    current: str | None = None
    for line in text.splitlines():
        stripped = line.strip()
        entry = re.match(rf"config\s+{SYMBOL_PREFIX}(\w+)\s*$", stripped)
        if entry is not None:
            current = entry.group(1)
            continue
        if re.match(r"(config|menuconfig|menu|endmenu|choice|endchoice|if|endif)\b", stripped):
            current = None
            continue
        value = re.match(r"default\s+(\S+)(?:\s+(if\s+(\S+).*))?$", stripped)
        if value is None or current is None or current in out:
            continue
        word, clause, symbol = value.groups()
        if clause is not None and re.fullmatch(rf"if\s+{SERIES_PREFIX}\w+", clause):
            if symbol == SERIES_PREFIX + series.upper():
                out[current] = word
        else:
            out[current] = word if clause is None else f"{word} {clause}"
    return out


def unknown_series(text: str, chips: set[str]) -> list[str]:
    """Chips that have a default in Kconfig and no row in the table: nobody approved them."""
    found = set(re.findall(rf"^\s*default\s.*\bif\b.*?{SERIES_PREFIX}(\w+)", text, re.MULTILINE))
    return sorted(name for name in found if name.lower() not in chips)


def prj_values(text: str) -> dict[str, str]:
    """Every CONFIG_LUMNAL_* assignment of a .conf file (name without prefix)."""
    out: dict[str, str] = {}
    for line in text.splitlines():
        match = re.match(rf"\s*CONFIG_{SYMBOL_PREFIX}(\w+)\s*=\s*(\S+)\s*$", line)
        if match is not None:
            out[match.group(1)] = match.group(2)
    return out


def compare(
    chip: str, expected: dict[str, str], defaults: dict[str, str], prj: dict[str, str]
) -> list[str]:
    problems: list[str] = []
    for name, want in expected.items():
        have = defaults.get(name)
        if have is None:
            problems.append(
                f"{chip}: Kconfig has no default for {SYMBOL_PREFIX}{name} (approved: {want})"
            )
        elif have != want:
            problems.append(
                f"{chip}: Kconfig {SYMBOL_PREFIX}{name} default {have}, approved {want}"
            )
        override = prj.get(name)
        if override is not None and override != want:
            problems.append(f"{chip}: prj.conf {SYMBOL_PREFIX}{name}={override}, approved {want}")
    return problems


def report_problem(table: dict[str, Any], report: Path) -> tuple[str | None, str | None]:
    """Returns (problem, note): a hash mismatch, or a note that no hash is recorded."""
    want = table.get("report_sha256")
    if want is None:
        return None, '"report_sha256" is absent: the S1 report is not pinned by a hash'
    if not isinstance(want, str):
        raise SchemaError('"report_sha256" must be a string')
    have = hashlib.sha256(report.read_bytes()).hexdigest()
    if have != want.lower():
        return f"report_sha256 {want} differs from {report.name} ({have})", None
    return None, None


def approval_problem(table: dict[str, Any], root: Path) -> str | None:
    if status_word(table) != "approved":
        return f'status is "{table["status"]}", not Approved'
    note = table.get("approval_note")
    if note is None:
        found = NOTE_RE.search(str(table["status"]))
        note = found.group(0) if found is not None else None
    if not isinstance(note, str) or not note:
        return "no approval note named in approval_note or in status"
    if not (root / note).is_file():
        return f"approval note {note} does not exist"
    return None


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        print(f"MISSING: {path}", file=sys.stderr)
        raise


def run(args: argparse.Namespace) -> int:
    root = Path(args.root)
    budgets = Path(args.budgets) if args.budgets else root / BUDGETS
    kconfig = Path(args.kconfig) if args.kconfig else root / KCONFIG
    prj = Path(args.prj) if args.prj else root / PRJ
    report = Path(args.report) if args.report else root / REPORT
    try:
        raw = read_text(budgets)
        kconfig_text = read_text(kconfig)
        prj_text = read_text(prj)
        read_text(report)
    except FileNotFoundError:
        return EXIT_MISSING
    problems: list[str] = []
    try:
        table = json.loads(raw)
        if not isinstance(table, dict):
            raise SchemaError("the table is not a JSON object")
        status_word(table)
        chips = chips_of(table)
        for name, chip in chips.items():
            problems += compare(
                name,
                expected_symbols(table, chip),
                kconfig_defaults(kconfig_text, name),
                prj_values(prj_text),
            )
        for name in unknown_series(kconfig_text, set(chips)):
            problems.append(f"Kconfig has a default for {name}, which is not in the table")
        hash_problem, note = report_problem(table, report)
        if note is not None:
            print(f"NOTE: {note}")
        if hash_problem is not None:
            problems.append(hash_problem)
        if args.require_approved:
            for where, entry in (("table", table), *chips.items()):
                gate = approval_problem(entry, root)
                if gate is not None:
                    problems.append(f"{where}: {gate}")
    except (json.JSONDecodeError, SchemaError) as err:
        print(f"SCHEMA ERROR: {err}", file=sys.stderr)
        return EXIT_DIFF
    for problem in problems:
        print(f"FAIL: {problem}", file=sys.stderr)
    if problems:
        return EXIT_DIFF
    print(f"power budgets: Kconfig defaults and prj.conf equal {budgets.name}")
    return EXIT_OK


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("--root", default=str(ROOT), help="repository root (default: this one)")
    parser.add_argument("--budgets", help=f"approved table (default: {BUDGETS})")
    parser.add_argument("--kconfig", help=f"Kconfig file (default: {KCONFIG})")
    parser.add_argument("--prj", help=f"prj.conf (default: {PRJ})")
    parser.add_argument("--report", help=f"S1 report (default: {REPORT})")
    parser.add_argument(
        "--require-approved", action="store_true", help="release job: need approval"
    )
    return run(parser.parse_args(argv))


if __name__ == "__main__":
    sys.exit(main())
