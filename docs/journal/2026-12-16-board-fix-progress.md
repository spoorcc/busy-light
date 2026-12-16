# 2026-12-16: board fix for the design-review checks, state at the end of the session

Work by the assistant on branch `design-review-rules`. At the time of this first part the stored board was unchanged.

## Measured on the last routed trial (hand flow, not stored, not finished)

| Check | Result |
|-------|--------|
| Schematic quality gate, ERC | 13 of 13 pass, 0 findings |
| Board quality gate | 10 rules pass; RQ-03 (2), RQ-05 (1), RQ-12 (2), RQ-13 (7) fail |
| Copper check (`kicad-cli pcb drc`, project rules) | no short, no clearance error; 4 courtyard overlaps and 1 keep-out item as on the stored board; 1 starved thermal (J1 B1) |
| Open connections | 3: GND at R11 pad 2, GND at U1 pad 4, CC1 |
| Firmware (Twister, native_sim, host compiler) | 96 of 96 cases pass; ESP32-C3 build not run |
| Strict DRC, power check, layout check, fab check, ground coverage | not run on the trial |

The strict gate and the finishing passes wait for a board without open connections.

## One finding that routing cannot remove

RQ-13, CC2 from J1 pad B5 to U16 pad 6 (12.3 mm for 3.9 mm): B5 is in the far pin row of the receptacle. The pads of
the near row are 0.7 mm at a 0.85 mm pitch, so no 0.2 mm track passes between them. The track goes around the row.
A waiver is the owner's decision.

## Corrections to earlier statements in this session

The routed trials before the last fix had shorts (the hand-drawn pair against a ground via and the pad of C54) and
clearance errors (C60, and tracks widened to 0.2 mm beside LED pads). The quality-gate summary does not run the copper
check, so the earlier "10 of 14 rules pass" did not cover them. All are fixed.

## Open for the owner

- ADR-0036 and the proposed changes of HW-021 and SW-009.
- `pcb_power_check.py` (hash-controlled) still lists U10 as a report-only load; the report case gives no value. Removing
  it needs an approved new hash.

## Later on 2026-12-16: routed, finished and stored

- All connections made. The links that the search did not find are fixed tracks (`hw/kicad/hand/fixed_tracks.py`).
- Found on the way: a track across a via without a joint hid a detour from the gate; the flow wrote default project files,
  so its DRC ran with softer settings; a part label took the place of the board name text; test points move between runs;
  the CI fab check found vias in solder pads that no trial check looked for. Each has a fix and, where it is code, a test.
- Lesson: run the whole CI hardware script (`scripts/ci_hw.sh`) on a trial board, not only the gate and the DRC.
- Stored (D88). Waiver DEV-012 (D87). Open: the items of `hw/kicad/board/README.md` (ADR-0036 is Accepted, D89;
  the amendments of HW-021 and SW-009 are Approved, D90), the report list of `pcb_power_check.py` that still names U10.

