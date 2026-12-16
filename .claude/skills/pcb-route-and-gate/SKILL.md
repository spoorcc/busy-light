---
name: pcb-route-and-gate
description: Change placement or routing of the board (hand flow), run the finishing, the strict DRC/ERC gate, the quality gate or the power check in hw/kicad/, and report the result. Not for schematic capture or the mechanical outline.
---

# Route and gate the board

Scope: `hw/kicad/`. The scripts are the source of truth; this skill gives the order of work, the layout intent and
the lessons. Rule 12 of CLAUDE.md applies: change boards only through the scripts; never hand-edit `.kicad_*`.
The stored board is hand-routed (`hw/kicad/hand/`). Freerouting (`gen/run_pcb.sh`, `run_best.sh`) did not meet the
strict rules (plan 22 S5); do not use it for the stored board without a new owner decision.

## Order of work
0. **Trace.** The work traces to an `Approved` requirement. A new rule or decision: draft it and ask the user.
1. **Read the vendor pages** for every part you place or route: reference circuit, layout example, capacitor list, pinout.
   Claims are in `hw/evidence/parts/`; the guideline numbers are in `docs/process/hw-generated-design-guardrails.md` section 3.
2. **Schematic and netlist:** `gen/run_full.sh` (see its header). Regenerate when `layout_full.py` or `lib_tables.py` changed.
3. **Place:** poses in `hand/plan.json` (`hand/hand_place.py`). One change at a time.
4. **Route:** `sh hand/run_hand.sh <work dir>` (needs pcbnew, about 30 minutes; `FROM=B` or `FROM=C` restarts). See `hand/README.md`.
5. **Finish:** `gen/run_finish.sh`. Store with `gen/store_board.sh` only on the owner's word.
6. **Gate:** `scripts/ci_hw.sh` (ERC, strict DRC, fab check, power check, quality gate; the gate is report-only unless
   `HWQ_BLOCKING=1`). Also `gen/gnd_coverage.py` (HW-025) and `gen/pcb_layout_check.py`. `NOT RUN` is not a pass.
7. **Look at the pictures.** Export each copper layer and the schematic, crop, and read them against "Layout intent".
   Do this before you report; checks alone are not enough (RV-037).
8. **Record.** Dated section in the board report in `docs/verification/reports/`, CHANGELOG entry, `scripts/check_traceability.py`,
   touched tests from `hw/kicad/` with `../../../.venv/bin/python -m pytest tests/<file>`.

## Layout intent (RV-037; not all of it is checked by a script)
- **Width:** signals 0.2 mm or wider. 0.15 mm is the floor, allowed as a short neck at a fine-pitch pad only. Module
  3V3 trunk 0.64 mm (guardrails section 3). `gen/pcb_rules.py` still defaults to 0.15 mm (plan 27 A3).
- **Decoupling:** each IC supply pin has its own capacitor. Smallest value nearest, then the bulk one.
- **ESD arrays:** route through the part (in one side, out the other). The pass-through pads must carry the net,
  or the router cannot cross them.
- **USB pair:** first fix width and gap from the fab's impedance calculator and record it. Keep the legs together over
  the whole run. Remove skew where it starts (pad exits, via order), not with bumps in a straight run.
- **Placement follows the signal:** series and pull parts in line with the track; turn two-pad parts so that equal nets
  face each other. A V-shaped detour means a part is turned or placed wrong: move the part, not the track.
- **Joints:** no 45 degree forks, no jogs next to a pad.
- **Sides and layers:** every SMD footprint on top, also DNP. Rail areas on inner layers under their loads.
- **Leftovers:** before routing a part, check that it still has a job after the latest ADRs.

## If it fails
- Report the best partial result with its counts. Do not loosen a gate, add a waiver or invent a `DEV-nnn`; ask the user.
- A tool is missing: say so and stop.
- A check passes but the picture is wrong: the check is a proxy. Say so and propose the rule (RV-037 principle P6).

## Lessons (each cost time once)
- A tool that optimises for a check games it (length-tuning bumps for RQ-06). Read the copper.
- Change one thing per run, or the result cannot be attributed. Do not edit sources while a run is going.
- `lib_footprint_issues` with about 100 false findings means the board is not next to `*.pretty` and `fp-lib-table`.
- Fab limits come only from a fab page that was read; name the fab and the date.
- Shell: `pkill -f <pattern>` can match your own shell; use `\cp -f`, never plain `cp`.
- Keep run output in the session scratchpad, not in the repo.

## Reporting and approvals
- Report counts as the logs show them. List what was not run (antenna/RF, thermal, signal integrity, fab DFM check).
- Waivers, deviations and ADR acceptance are the user's. Never set `Approved` or `Accepted` yourself; ask with short choices.
- Commit only when asked. Do not commit build output.
