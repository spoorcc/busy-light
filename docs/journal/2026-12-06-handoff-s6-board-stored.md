# Hand-off 2026-12-06: plan 11 S6, revision 8 board stored (B3U centre button)

Supersedes `2026-12-06-handoff-orderable-pcb-route.md` for "next".

## Done
- SW1 changed to the B3U-1000P in the generator (`layout_full.REV8_SW1`), netlist `full-r58r8.net` regenerated.
- Batch d1 (seed offset 0): no usable board (best: VBUS at U6 pad 5 open; `pcb_fix.py auto` failed on runs 1, 2, 3).
- Batch e1 (seed offset 64): run 2 clean (0 unconnected, 0 strict FAIL, 0 copper-check fail, 0 rule misses, 0 power FAIL). `pcb_fix.py auto` once, finish with `BOARD_ID="busy-light P1 f2abd32"`, stored by `store_p1.sh`.
- Records: `board-p1/README.md`, `p1-board.md` (Revision 8), root README Hardware row, `order-readiness-p1.md` section 7, CHANGELOG.

## Observed
Strict ERC 0; strict DRC 5 tolerated findings, 0 unconnected; fabcheck PASS; 21/21 rules, copper 2/2; power gates pass (report-only +3V3:U2 53.3 mV); test points PASS. `test_board_p1` has 1 host-only failure (no KiKit).

## CI on 233e9ff
`ci` (run 47650672293) and `fab-release` (run 47650672315) succeeded. Order package: `fab_p1.sh` exit 0, order checks PASS (R_ILIM1 16.2k, 0 missing LCSC numbers, bottom paste empty, no waivers), panel 58.50 x 72.46 mm, BOM 34 lines, CPL 118 parts. Gerbers and panel not opened or inspected.

## Next
Live sourcing check (`scripts/sourcing_check.py`, network) for R_ILIM1 and SW1, then the owner items below; refresh `p1-placement-r58-rev8.md`, `p1-routing-r58-rev8.md`, compliance matrix, README images (`readme-refresh`).

## Not done
Order package (CI builds it), image re-render, live sourcing check, `p1-placement-r58-rev8.md` / `p1-routing-r58-rev8.md` / compliance matrix rows not refreshed, deletion of the old r58 profile (owner decides), owner items listed in the board README.
