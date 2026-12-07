# Routing and finishing result: revision 8 board, profile `r58r8` (plan 11 S5, record written after S6)

- **Date:** 2026-12-06. **Author:** assistant. **Status:** Draft record for the owner.
- **Asked by:** plan 11 step S5 (HW-018, HW-008, HW-006, HW-017, HW-020; ADR-0028). Acceptance checks R4 (a) to (i) of plan 11.
- **What this is:** the routing and finishing of the **stored** board `board-p1/` (batch e1, run 2, 2026-12-06), with the checks run again on the stored file on 2026-12-06 (host KiCad 10.0.8). The batch table of d1 and e1 per run (other than the facts below) was not kept; the tool wrote `run_meta.json` for the chosen run only.
- **Tools:** `run_best.sh`, `pcb_pick.py`, `pcb_fix.py auto`, `pcb_finish.py`; Freerouting 2.5.0 (jar sha256 `f6f51bb0...3c7`), KiCad 10.0.8, **OpenJDK 27.0.1** (deviation from the planned Java 25: the host folder of Java 25 was empty), 60 router passes, 1 thread, 257 s wall for the chosen run (`run_meta.json`). Environment: `P1_PROFILE=r58r8 P1=1 PLACE_RULE_PEN=3000 PLACE_GRID=1.0 PLACE_ANT_KEEPOUT=1 PLACE_BLOCKS=3 PLACE_ORIENT=1.5 KEYFIRST=1 PRESTITCH=1 FR_THREADS=1 SPIKE_ALLOW_KNOWN_OPEN=0`, netlist `tests/data/full-r58r8.net` (133 parts, 70 nets).

## 1. Batches (what is recorded)
| Batch | Seed offset | Result |
|---|---|---|
| c1 to c3 | | netlist with the old button SW1 (TL3342); not the stored board |
| d1 | 0 | no usable board: best 1 unconnected item (VBUS at U6 pad 5); `pcb_fix.py auto` failed on runs 1, 2 and 3 (run 4 not tried) |
| e1 | 64 | run 2 picked: 0 unconnected, 0 strict FAIL, 0 hard findings, 0 copper-check failures, 0 rule misses, 0 power FAIL; the other three runs had 1 to 3 unconnected items or failed a check |

Two batches (d1, e1) of the four allowed by the plan were used for the revision 8 netlist. After the router, `pcb_fix.py auto` ran once on run 2: 13 segments removed, 4 pairs routed with 26 new segments and vias, 0 failed. Finishing: three passes, `BOARD_ID="busy-light P1 f2abd32"`, 78 designators on the silkscreen (55 of 133 parts without room), fiducials FID1 to FID3 top and FID4 to FID6 bottom.

## 2. R4 checks on the stored file (re-run 2026-12-06)
| Check | Result |
|---|---|
| Strict ERC | 0 findings (record of S6; not re-run for this record) |
| Strict DRC `stitched-4l` | 5 tolerated findings: `courtyards_overlap` 4, `items_not_allowed` 1 (DEV-004); 0 unconnected (S6 record; not re-run for this record) |
| `pcb_fabcheck.py --no-via-in-pad` | PASS, 0 vias in an SMD pad (re-run today) |
| `pcb_layout_check.py` | 21 of 21 rules, copper 2 of 2 (re-run today; see `p1-placement-r58-rev8.md`) |
| `pcb_power_check.py` | `+3V3` 5.7 mV, `+5V` 7.9 mV, `VBUS` 6.1 mV, `VBUS_IC` 6.6 mV, with the 0.6 mm main path nominal; ring cases at 1.72 A at most 25.7 mV (`+5V:D1`); report only: `+3V3:U2` **53.3 mV** over 62.2 mm of trunk (above the 50 mV screening target, not a gate), `+3V3:U10` 19.4 mV (re-run today) |
| `pcb_testpoints.py` | PASS (S6 record; the script needs the netlist as a second argument, so it was not re-run for this record) |
| Order package `fab_p1.sh` | CI `fab-release` run 47650672315 on `233e9ff`: exit 0, order checks PASS, panel 58.50 x 72.46 mm, BOM 34 lines, CPL 118 parts. Gerbers and panel not opened |

## 3. Thin spots
- `+3V3:U2` 53.3 mV is above the 50 mV target; it is report only.
- `items_not_allowed` is at its maximum of 1.
- Annular ring 0.15 mm is the absolute minimum (ADR-0020 is Proposed).
- One winner of a non-deterministic router, not a recipe.

## 4. Not done
No bench test, no housing fit, no JLCPCB DFM check, no thermal or EMC statement, no goldfish review of this record. Live sourcing: `sourcing-check-2026-12-06.md` (U5 blocks).
