# SPDX-License-Identifier: Apache-2.0
"""Quality gate of the KiCad files (plan 12, S5; plan 21).

Groups: schematic (SQ), routing (RQ), settings (DQ), identity (ID).

Usage: python3 scripts/hwq/gate.py --policy P.json [--sch F] [--pcb F] [--pro F] [--dru F]
           [--netlist F] [--known-open F --drc-profile NAME --drc-report F]
           [--only sch|pcb|dq|id ...] [--root DIR] [--out report.json]

Prints one line per rule and writes a JSON report.
Exit 0: every rule passes. 1: at least one rule has a finding, or a waiver matched no finding.
2: nothing failed, but a rule could not run (missing or unreadable input, unsupported file
version or element, bad policy). A failure outranks a rule that did not run. A missing input is
never a pass. `--only` runs a subset; the report records `groups_run`, and a subset run is not the
acceptance run of HW-019.
The script puts its package root on `sys.path` itself, so `python3 -I` works.
"""

from __future__ import annotations

import argparse
import dataclasses
import hashlib
import json
import re
import sys
from pathlib import Path
from typing import Any

PACKAGE_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PACKAGE_ROOT))

from hwq import netlist, pcb, rules_dq, rules_id, rules_pcb, rules_sch, sch  # noqa: E402
from hwq import thresholds as thresholds_module  # noqa: E402
from hwq.boardlayers import profile_name  # noqa: E402
from hwq.findings import (  # noqa: E402
    FAIL,
    NOT_RUN,
    PASS,
    Finding,
    RuleNotRunError,
    RuleResult,
    Waiver,
    WaiverError,
    apply_waivers,
)
from hwq.policy import Policy, PolicyError, load_policy  # noqa: E402
from hwq.sexpr import SexprError, UnsupportedConstructError  # noqa: E402
from hwq.thresholds import DEFAULT, Thresholds  # noqa: E402

EXAMPLES = 3
GROUPS = ("sch", "pcb", "dq", "id")
KNOWN_RULES = (
    "SQ-00",
    *rules_sch.RULES,
    *rules_pcb.RULES,
    "DQ-01",
    "DQ-02",
    "DQ-03",
    "DQ-05",
    "DQ-06",
    "DQ-07",
    *rules_id.RULES,
)
DEV_RE = re.compile(r"^#{2,4}\s+(DEV-\d{3})\b")
STATUS_RE = re.compile(
    r"^- \*\*Status:\*\*\s*\**\s*(?:Approved|Accepted)\b", re.IGNORECASE | re.MULTILINE
)
INTERNAL_ERRORS = (KeyError, IndexError, TypeError, AttributeError, ZeroDivisionError)


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def approved_deviation_texts(text: str) -> dict[str, str]:
    """DEV-nnn entries whose Status line begins `Approved` or `Accepted` (the owner's decision),
    each with the text of its entry.

    An entry that is Proposed, Withdrawn or has no Status line is not a basis for a waiver.
    """
    out: dict[str, str] = {}
    for part in re.split(r"^(?=#{2,4}\s+DEV-\d{3}\b)", text, flags=re.MULTILINE):
        m = DEV_RE.match(part)
        if m and STATUS_RE.search(part):
            out[m.group(1)] = part
    return out


def approved_deviations(text: str) -> set[str]:
    """The ids of `approved_deviation_texts`."""
    return set(approved_deviation_texts(text))


def _run(rule: str, fn: Any) -> RuleResult:
    try:
        findings: list[Finding] = fn()
    except RuleNotRunError as exc:
        return RuleResult(rule, NOT_RUN, note=str(exc))
    except INTERNAL_ERRORS as exc:  # a checker bug is "not run", never a pass and never a finding
        return RuleResult(rule, NOT_RUN, note=f"internal error: {exc!r}")
    return RuleResult(rule, FAIL if findings else PASS, findings)


def _not_run(rule: str, why: str) -> RuleResult:
    return RuleResult(rule, NOT_RUN, note=why)


def run_schematic(args: argparse.Namespace, policy: Policy, th: Thresholds) -> list[RuleResult]:
    names = ["SQ-00", *rules_sch.RULES]
    if args.sch is None:
        return [_not_run(r, "no --sch") for r in names]
    try:
        s = sch.load(args.sch)
    except (sch.UnsupportedVersionError, UnsupportedConstructError) as exc:
        return [_not_run(r, str(exc)) for r in names]
    nets = sch.Nets(s)
    out = []
    if args.netlist is not None:
        diff = netlist.compare(nets, netlist.load_netlist(args.netlist))
        out.append(
            RuleResult(
                "SQ-00", FAIL if diff else PASS, [Finding("SQ-00", "netlist", d) for d in diff]
            )
        )
    else:
        out.append(_not_run("SQ-00", "no --netlist"))
    out.extend(
        _run(rule, lambda fn=fn: fn(s, nets, policy, th)) for rule, fn in rules_sch.RULES.items()
    )
    return out


def run_board(args: argparse.Namespace, policy: Policy, th: Thresholds) -> list[RuleResult]:
    if args.pcb is None:
        return [_not_run(r, "no --pcb") for r in rules_pcb.RULES]
    try:
        b = pcb.load(args.pcb)
    except (pcb.UnsupportedVersionError, UnsupportedConstructError) as exc:
        return [_not_run(r, str(exc)) for r in rules_pcb.RULES]
    return [_run(rule, lambda fn=fn: fn(b, policy, th)) for rule, fn in rules_pcb.RULES.items()]


def run_settings(args: argparse.Namespace, policy: Policy, th: Thresholds) -> list[RuleResult]:
    out = []
    pro: dict[str, Any] | None = (
        json.loads(args.pro.read_text(encoding="utf-8")) if args.pro is not None else None
    )
    for rule, fn in (
        ("DQ-01", lambda p: rules_dq.dq01_severities(p, rules_dq.required_drc_keys())),
        ("DQ-02", lambda p: rules_dq.dq02_setting_floors(p, th)),
    ):
        out.append(
            _run(rule, lambda fn=fn: fn(pro)) if pro is not None else _not_run(rule, "no --pro")
        )
    out.append(
        _run("DQ-03", lambda: rules_dq.dq03_dru_floors(args.dru, th))
        if args.dru is not None
        else _not_run("DQ-03", "no --dru")
    )
    if args.known_open is not None and args.drc_report is not None:
        ko = json.loads(args.known_open.read_text(encoding="utf-8"))
        rep = json.loads(args.drc_report.read_text(encoding="utf-8"))
        out.append(_run("DQ-05", lambda: rules_dq.dq05_waiver_ratchet(ko, args.drc_profile, rep)))
    else:
        out.append(_not_run("DQ-05", "no --known-open or --drc-report"))
    if args.pcb is None:
        out += [_not_run("DQ-06", "no --pcb"), _not_run("DQ-07", "no --pcb")]
        return out
    try:
        b = pcb.load(args.pcb)
    except (pcb.UnsupportedVersionError, UnsupportedConstructError) as exc:
        out += [_not_run("DQ-06", str(exc)), _not_run("DQ-07", str(exc))]
        return out
    out.append(_run("DQ-06", lambda: rules_dq.dq06_layer_evidence(b, policy, args.root)))
    out.append(_run("DQ-07", lambda: rules_dq.dq07_silk_refs(b)))
    return out


def run_identity(args: argparse.Namespace) -> list[RuleResult]:
    """ID-01 needs the schematic, board and project file; ID-02 only the board (plan 21 s.4.4)."""
    out = []
    for rule, fn in rules_id.RULES.items():
        needs = ("pcb",) if rule == "ID-02" else ("sch", "pcb", "pro")
        missing = [n for n in needs if getattr(args, n) is None]
        if missing:
            out.append(_not_run(rule, f"no --{missing[0]}"))
            continue
        out.append(_run(rule, lambda fn=fn: fn(args.sch or Path(), args.pcb, args.pro or Path())))
    return out


def _unused_waivers(policy: Policy, results: list[RuleResult]) -> list[Waiver]:
    """Waivers of a rule that ran and matched no finding (a stale one can hide a later one)."""
    ran = {r.rule for r in results if r.status != NOT_RUN}
    used = {(f.rule, f.where) for r in results for f in r.waived}
    return [w for w in policy.waivers if w.rule in ran and (w.rule, w.where) not in used]


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Hardware quality gate (plan 12).")
    ap.add_argument("--policy", type=Path, required=True)
    for name in ("sch", "pcb", "pro", "dru", "netlist", "known_open", "drc_report", "out"):
        ap.add_argument("--" + name.replace("_", "-"), type=Path, dest=name)
    ap.add_argument(
        "--drc-profile",
        default=None,
        help="waiver profile of the strict DRC; default stitched-<n>l (n: policy layers.count)",
    )
    ap.add_argument("--deviations", type=Path)
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--only", action="append", choices=GROUPS)
    return ap


def main(argv: list[str]) -> int:
    args = build_parser().parse_args(argv)
    th = DEFAULT
    try:
        policy = load_policy(args.policy)
        if args.drc_profile is None:
            args.drc_profile = profile_name(policy.layers.count)
        groups = set(args.only or GROUPS)
        results: list[RuleResult] = []
        if "sch" in groups:
            results += run_schematic(args, policy, th)
        if "pcb" in groups:
            results += run_board(args, policy, th)
        if "dq" in groups:
            results += run_settings(args, policy, th)
        if "id" in groups:
            results += run_identity(args)
        dev_path = args.deviations or (args.root / "docs" / "standards" / "deviations.md")
        unknown_rules = sorted({w.rule for w in policy.waivers} - set(KNOWN_RULES))
        if unknown_rules:
            raise WaiverError(f"waiver names a rule that does not exist: {unknown_rules}")
        known = (
            approved_deviation_texts(dev_path.read_text(encoding="utf-8"))
            if dev_path.is_file()
            else {}
        )
        for r in results:
            r.findings, r.waived = apply_waivers(
                r.findings, [w for w in policy.waivers if w.rule == r.rule], known
            )
            if r.status == FAIL and not r.findings:
                r.status = PASS
    except (
        PolicyError,
        WaiverError,
        pcb.UnsupportedVersionError,
        sch.UnsupportedVersionError,
        UnsupportedConstructError,
        SexprError,
        OSError,
        ValueError,
    ) as exc:
        print(f"NOT RUN: {exc}")
        return 2
    print(
        f"policy: sha256 {_sha(args.policy)[:16]}, {len(policy.diff_pairs)} diff pair(s), "
        f"{len(policy.mcu.debug_pins)} debug pin(s), {len(policy.exposed_nets)} exposed net(s), "
        f"{len(policy.waivers)} waiver(s); groups run: {', '.join(sorted(groups))}"
    )
    unused = _unused_waivers(policy, results)
    for w in unused:
        print(f"waiver unused: {w.rule} at {w.where} ({w.dev}); delete it or fix its `where`")
    for r in results:
        first = "; ".join(f"{f.where}: {f.message}" for f in r.findings[:EXAMPLES])
        waived = f" ({len(r.waived)} waived)" if r.waived else ""
        print(f"{r.rule:<6} {r.status:<7} {r.count:>4}  {first or r.note}{waived}")
    failed = [r for r in results if r.status == FAIL]
    not_run = [r for r in results if r.status == NOT_RUN]
    passed = len(results) - len(failed) - len(not_run)
    print(f"gate: {len(failed)} rule(s) fail, {len(not_run)} not run, {passed} pass")
    if args.out is not None:
        inputs = {
            str(p): _sha(p)
            for p in (
                args.sch,
                args.pcb,
                args.pro,
                args.dru,
                args.netlist,
                args.policy,
                args.known_open,
                args.drc_report,
            )
            if p is not None and p.is_file()
        }
        # Files that decide the result but are not board inputs: the thresholds, the strict
        # rule file, the deviation register (waiver validity) and the DQ-06 evidence file.
        evidence = policy.layers.two_layer_evidence
        tool_files = {
            str(p): _sha(p)
            for p in (
                Path(thresholds_module.__file__),
                PACKAGE_ROOT / "hwq" / "rules" / "strict.kicad_dru",
                dev_path,
                args.root / evidence if evidence else None,
            )
            if p is not None and p.is_file()
        }
        report = {
            "gate": "hwq",
            "groups_run": sorted(groups),
            "policy_sha256": _sha(args.policy),
            "inputs": inputs,
            "tool_files": tool_files,
            "thresholds": dataclasses.asdict(th),
            "rules": {
                r.rule: {
                    "status": r.status,
                    "count": r.count,
                    "note": r.note,
                    "findings": [dataclasses.asdict(f) for f in r.findings],
                    "waived": [dataclasses.asdict(f) for f in r.waived],
                }
                for r in results
            },
        }
        args.out.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")
    return 1 if failed or unused else 2 if not_run else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
