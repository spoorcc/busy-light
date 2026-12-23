#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Order and check the bench steps of the stored board and write them as cards (TC-206, TC-213, TC-217, TC-219; HW-006, HW-020, HW-021).

The method follows the bench planner of PCBUnit (arXiv 2612.27211, section 4.4): fixed safety phases, a rail is safe
to power when its resistance to ground is at least the supply voltage over the current limit, stress steps last and only
after a person confirms, one card per step with probe points from the layout. Data: hw/sim/bench_steps.yaml.

Usage: python3 bench_plan.py            check the steps and print the plan
       python3 bench_plan.py --write    also write docs/verification/bench-plan.md
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(Path(__file__).parent))
import parasitics  # noqa: E402
import pin_limits  # noqa: E402
import worst_case as wc  # noqa: E402

STEPS = ROOT / "hw/sim/bench_steps.yaml"
PLAN = ROOT / "docs/verification/bench-plan.md"
PHASES = ("unpowered", "power_up", "dc", "dynamic", "rf", "thermal", "stress")
FIRST_POWER_A = 0.1  # current limit of the first power-up
MAX_SUPPLY_A = 2.0
STEP_MIN, SETUP_MIN = (
    1,
    5,
)  # person-minutes per step and per change of set-up (the paper's estimate)
TC219_ROWS = range(1, 25)


class Layout:
    """Pads of the stored board: net and position of `REF.PAD`."""

    def __init__(self) -> None:
        board = parasitics.Board(wc.BOARD)
        self.pads = {f"{p.ref}.{p.num}": p for p in board.pads if p.ref not in board.unfitted}

    def net(self, probe: str) -> str:
        return self.pads[probe].net.lstrip("/")


def load(path: Path = STEPS) -> dict:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["steps"] = ordered(data["steps"])
    return data


def setup(step: dict) -> tuple:
    supply = step.get("supply", {})
    return (
        step["instrument"],
        step.get("state"),
        supply.get("source"),
        supply.get("volts"),
        supply.get("amps"),
    )


def ordered(steps: list[dict]) -> list[dict]:
    """Phase first; inside a phase equal set-ups stand together, in the order in which they first appear."""
    seen: dict[tuple, int] = {}
    for step in steps:
        seen.setdefault((step["phase"], *setup(step)), len(seen))
    return sorted(steps, key=lambda s: (PHASES.index(s["phase"]), seen[(s["phase"], *setup(s))]))


def rail_floor(data: dict, rail: str) -> float:
    """Lowest resistance to ground at which the rail may be powered: volts over the first current limit."""
    return data["rails"][rail]["volts"] / FIRST_POWER_A


def band(data: dict, step: dict) -> tuple[float | None, float | None, str, str]:
    """Expected reading: low, high, unit and the reason."""
    if "rail" in step:
        floor = rail_floor(data, step["rail"])
        return (
            floor,
            None,
            "ohm",
            "a lower value points to a short; the reading rises while capacitors charge",
        )
    expect = step.get("expect")
    if not expect:
        return None, None, "", ""
    if "calc" in expect:
        row = calc_row(expect["calc"])
        return row.low, row.high, row.unit, f"worst_case.py, row {row.key}"
    return expect["low"], expect["high"], expect["unit"], expect["why"]


def limits(data: dict, step: dict) -> tuple[float | None, float | None, str]:
    if "rail" in step:
        return (
            rail_floor(data, step["rail"]),
            None,
            "volts of the rail over the current limit of this step",
        )
    if "calc" in step.get("expect", {}):
        row = calc_row(step["expect"]["calc"])
        return row.lo_limit, row.hi_limit, row.trace
    limit = step.get("limit", {})
    return limit.get("low"), limit.get("high"), limit.get("source", "")


def calc_row(key: str) -> wc.Row:
    return next(r for r in wc.rows() if r.key == key)


def risk(data: dict, step: dict) -> float:
    """Severity times the share of the expected band beyond the limit; the full severity when there is no band."""
    low, high, _, _ = band(data, step)
    floor, ceiling, _ = limits(data, step)
    if low is None or high is None or (floor is None and ceiling is None):
        return float(step["severity"])
    if high <= low:
        out = (ceiling is not None and high > ceiling) or (floor is not None and low < floor)
        return float(step["severity"]) * out
    good = min(high, ceiling if ceiling is not None else high) - max(
        low, floor if floor is not None else low
    )
    return step["severity"] * (1 - max(0.0, good) / (high - low))


def open_items() -> set[str]:
    """What the analyses leave open: rows of worst_case.py, parts of pin_limits.py, rows of TC-219."""
    out = {f"wc:{r.key}" for r in wc.rows() if r.verdict != "PASS"}
    bad = {c.ref for c in pin_limits.checks() if c.verdict in ("FAIL", "BENCH")}
    out |= {f"pin:{ref}" for ref in bad if not re.fullmatch(r"D\d+", ref)}
    out |= {"pin:D1"} if any(re.fullmatch(r"D\d+", ref) for ref in bad) else set()
    return out | {f"tc219:{n}" for n in TC219_ROWS}


def problems(data: dict, layout: Layout) -> list[str]:  # noqa: PLR0912
    """Every broken safety or completeness rule, as text."""
    out, done = [], set()
    checked_rails = {}
    for step in data["steps"]:
        sid, phase, supply = step["id"], step["phase"], step.get("supply")
        if sid in done:
            out.append(f"{sid}: used twice")
        out += [f"{sid}: must come after {a}" for a in step.get("after", []) if a not in done]
        if phase == "unpowered" and supply:
            out.append(f"{sid}: an unpowered step has a supply")
        if phase != "unpowered":
            if not supply or not supply.get("amps"):
                out.append(f"{sid}: no current limit")
            elif supply["amps"] > MAX_SUPPLY_A:
                out.append(f"{sid}: current limit above {MAX_SUPPLY_A} A")
            missing = [r for r, v in data["rails"].items() if checked_rails.get(r) != v["step"]]
            out += [f"{sid}: powered before the resistance check of {r}" for r in missing]
        if phase == "stress" and not step.get("confirm"):
            out.append(f"{sid}: stress step without a confirmation")
        for probe in (step.get("plus"), step.get("minus")):
            if probe is None:
                continue
            if probe not in layout.pads:
                out.append(f"{sid}: {probe} is not a fitted pad")
            elif phase != "unpowered" and re.match(r"[UJ]\d", probe):
                out.append(
                    f"{sid}: {probe} is an IC or connector pin; probe a test point or a two-pad part"
                )
        if step.get("minus") and "rail" in step and layout.net(step["minus"]) != "GND":
            out.append(f"{sid}: a rail is measured against ground")
        if "rail" in step:
            if layout.net(step["plus"]) != step["rail"]:
                out.append(f"{sid}: {step['plus']} is not on {step['rail']}")
            checked_rails[step["rail"]] = sid
        if not (step.get("pass") or step.get("limit") or step.get("rail") or step.get("expect")):
            out.append(f"{sid}: no pass criterion")
        if not step.get("trace"):
            out.append(f"{sid}: no trace")
        done.add(sid)
    first = next((s for s in data["steps"] if s["phase"] != "unpowered"), None)
    if first and first["supply"]["amps"] > FIRST_POWER_A:
        out.append(f"{first['id']}: the first power-up must be limited to {FIRST_POWER_A} A")
    settled = {i for s in data["steps"] for i in s.get("settles", [])}
    skipped = set(data.get("not_here", {}))
    out += [f"{i}: open, but no step settles it" for i in sorted(open_items() - settled - skipped)]
    out += [
        f"{i}: settled by a step, but not open" for i in sorted((settled | skipped) - open_items())
    ]
    return out


def minutes(steps: list[dict]) -> tuple[int, int]:
    """Set-up changes and estimated person-minutes, without soak times."""
    changes = sum(1 for i, s in enumerate(steps) if i == 0 or setup(s) != setup(steps[i - 1]))
    return changes, len(steps) * STEP_MIN + changes * SETUP_MIN


def span(low: float | None, high: float | None, unit: str) -> str:
    if low is None and high is None:
        return "-"
    if high is None:
        return f"at least {low:.4g} {unit}"
    if low is None:
        return f"at most {high:.4g} {unit}"
    return f"{low:.4g} to {high:.4g} {unit}" if high != low else f"{low:.4g} {unit}"


def probe_text(layout: Layout, probe: str) -> str:
    pad = layout.pads[probe]
    return f"{probe.replace('.', ' pad ')} ({layout.net(probe)}; x {pad.x:.1f}, y {pad.y:.1f})"


def card(data: dict, step: dict, layout: Layout) -> str:
    low, high, unit, why = band(data, step)
    floor, ceiling, source = limits(data, step)
    out = [f"### {step['id']} {step['title']}", ""]
    if step.get("confirm"):
        out += [f"> **WARNING:** {step['confirm']}", ""]
    if step.get("supply"):
        s = step["supply"]
        out.append(f"- **Supply:** {s['source']}, {s['volts']} V, limit {s['amps']} A")
    else:
        out.append("- **Supply:** none; nothing is connected to J1")
    if step.get("state"):
        out.append(f"- **State:** {step['state']}")
    if step.get("firmware"):
        out.append(f"- **Firmware needed:** {step['firmware']}")
    out.append(f"- **Instrument:** {step['instrument']}")
    if step.get("plus"):
        out.append(f"- **Probe +:** {probe_text(layout, step['plus'])}")
        out.append(f"- **Probe -:** {probe_text(layout, step['minus'])}")
    if step.get("quantity"):
        out.append(f"- **Read:** {step['quantity']}")
    if step.get("do"):
        out.append(f"- **Do:** {step['do'].strip()}")
    if low is not None or high is not None:
        out.append(f"- **Expected:** {span(low, high, unit)} ({why})")
        out.append(f"- **Limit:** {span(floor, ceiling, unit)} ({source})")
    if step.get("pass"):
        out.append(f"- **Pass:** {step['pass']}")
    if step.get("note"):
        out.append(f"- **Note:** {step['note'].strip()}")
    settles = step.get("settles", [])
    out.append(
        f"- **Trace:** {', '.join(step['trace'])}"
        + (f"; settles {', '.join(settles)}" if settles else "")
    )
    out.append("- **Reading, date, person:**")
    return "\n".join(out)


def render(data: dict, layout: Layout) -> str:
    steps = data["steps"]
    changes, total = minutes(steps)
    firmware = [s["id"] for s in steps if s.get("firmware")]
    out = [
        "# Bench plan for the stored board",
        "",
        "- **Status:** Draft (assistant; the owner has not approved it; **no step was run**, no board exists)",
        "- **Trace:** HW-006, HW-013, HW-017, HW-020, HW-021; test cases TC-206, TC-213, TC-217, TC-219",
        "- **Generated:** by `hw/sim/scripts/bench_plan.py --write` from `hw/sim/bench_steps.yaml` and the stored board. "
        "Change the data file, not this page.",
        "- **Replaces:** nothing yet. The earlier bring-up procedure describes a gate that is gone and stays as history in git.",
        "",
        "## Rules",
        "",
        "1. Work in the order of this page. Do not start a phase while a step of an earlier phase is open or failed.",
        "2. Write the reading on the card. Do not change the expected band after the reading.",
        "3. A reading inside the limit but outside the expected band is a finding: the analysis is wrong.",
        "4. Coordinates are those of the KiCad board file, in mm, y downwards. All probe points are on the top side.",
        f"5. A rail may be powered when its resistance to ground is at least its voltage over {FIRST_POWER_A} A.",
        "",
        f"{len(steps)} steps, {changes} changes of set-up, about {total} person-minutes at 1 minute per step and 5 per "
        "change. Soak times, the 1 h short and the scratch-board work come on top.",
        f"These steps wait for firmware that does not exist yet: {', '.join(firmware)}.",
        "",
        "## Order",
        "",
        "| Step | Phase | What | Expected | Limit | Risk |",
        "|---|---|---|---|---|---|",
    ]
    for step in steps:
        low, high, unit, _ = band(data, step)
        floor, ceiling, _ = limits(data, step)
        out.append(
            f"| {step['id']} | {step['phase'].replace('_', '-')} | {step['title']} | {span(low, high, unit)} | "
            f"{span(floor, ceiling, unit)} | {risk(data, step):.1f} |"
        )
    out += [
        "",
        "Risk is the severity (3 damage, 2 does not work, 1 degraded) times the share of the expected band beyond the "
        "limit. Without a band it is the severity. It orders attention; it is not the score of the risk register.",
        "",
    ]
    for phase in PHASES:
        out += [f"## Phase: {phase.replace('_', '-')}", ""]
        out += [card(data, s, layout) + "\n" for s in steps if s["phase"] == phase]
    out += ["## Not on the bench", ""]
    out += [f"- {item}: {why}." for item, why in data.get("not_here", {}).items()]
    return "\n".join(out) + "\n"


def main() -> int:
    data, layout = load(), Layout()
    bad = problems(data, layout)
    for line in bad:
        print("PROBLEM", line, file=sys.stderr)
    text = render(data, layout)
    if "--write" in sys.argv[1:] and not bad:
        PLAN.write_text(text, encoding="utf-8")
    print(text)
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
