# Review Record RV-047

- **Subject:** new board of plan 34 (hand-flow run a6), schematic, netlist and trial order package. The stored board of 2026-12-25 is run a7: run a6 with the correction of finding 5.
- **Type:** Design
- **Date:** 2026-12-25  **Reviewer(s):** a stateless reviewer agent (desk review); check of the findings by the assistant  **Independent?** yes for the findings; no for the check. No human reviewed the board.
- **Plan:** `docs/plans/34-board-changes-before-order.md` step 9

## Findings
"Confirmed" means that the assistant read the value in the board file or the document. It does not mean a bench test.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 1 | Blocker (package) | The trial package is not a release | Expected: `fab.sh` marks it NOT-FOR-ORDER until a release tag exists (HW-024) | No change |
| 2 | High | The placement point of J1 is pad A1, 3.8 mm from the centre of its pads | Confirmed. The origin that the shop uses is not known. Check added to `scripts/order_notes.txt` | Open (order day) |
| 3 | High | The CPL has raw KiCad rotations and no current document asks for a check | Confirmed. Check added to the order notes and to the bring-up procedure | Open (order day) |
| 4 | Medium | No note about LED moisture, finish and stackup | Bake remark and finish added to the order notes. The finish and the stackup are a choice of the owner | Open (owner) |
| 5 | Medium | The LED data track to D1 lies on the top, below the metal shell of J1 | Confirmed (x = 65.51 mm). The track now crosses J1 on the bottom (`hand/fixed_tracks.py`) | Corrected |
| 6 | Medium | U1 has little supply margin at full load and a low input | Known: open point M4 of plan 34. Bench test | Open (bench) |
| 7 | Medium | U8 can become hot; there is no copper area on the top | Known: RV-045 no. 7. The vias are there. Measure on the first board | Open (bench) |
| 8 | Medium | No fitted bulk capacitor near the output of U7 | Confirmed: C4 and C32 are spares (HW-014, HW-016). Loose-plug test on one board before the others get power | Open (bench) |
| 9 | Low | An LED dot is between two LEDs | Confirmed: the nearest pad is correct. Remark added to the order notes | Corrected |
| 10 | Low | The LED data track to D17 runs beside the antenna area | The rule area is met. Range test with the LEDs on (SYS-038) | Open (bench) |
| 11 | Low | 21 signal vias have no GND via within 2 mm | `hand/edge_ground.py` reports them in the run log | Accepted for the prototype (assistant) |
| 12 | Low | C34 is about 5 mm from pin 5 of U5 | Next route | Open |
| 13 | Low | J1 extends 2.4 mm past the edge, on a side without a rail | Remark added to the order notes | Open (order day) |
| 14 | Low | HW-008 still says that J1 is soldered by hand | HW-008 amended (owner, D106) | Corrected |
| 15 | Low | The test pads show numbers, not functions | The bring-up procedure names the function with each number | No change |

The reviewer found no wrong pinout and no wrong net. The reviewer compared the pins of U7, U1 and the LEDs with the datasheets.

## Not checked by the reviewer
Shop preview and design check, stock and price, the drawing of the connector maker, some land drawings, heat, EMC, antenna range, USB signal quality.

## Outcome
Reviewer: NO-GO for the trial package; GO for the design for five prototypes after findings 1 to 4. The bench tests of findings 6 to 8 come first on one board.
