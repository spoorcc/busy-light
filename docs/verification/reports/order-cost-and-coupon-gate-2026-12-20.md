# Order cost levers and the coupon gate, 2026-12-20

- **Date:** 2026-12-20. **Author:** assistant. **Status:** Draft result for the owner. Sections 1 to 4 changed nothing. The owner then approved the swaps ("swap as much as possible", 2026-12-20); section 5 and `docs/journal/2026-12-20-extended-part-swaps.md` record what was done.
- **Asked by:** owner request of 2026-12-20: "give me the coupon gate question and try to guestimate the price at JLCPCB", then "do both: continue with coupon and swap extended parts for standard".
- **Rule used:** a part replaced for sourcing reasons needs an owner decision (CLAUDE.md rule 15, HW-026, HW-028). Every swap below is a proposal.

## 1. Extended parts that have a basic equivalent

Method: one live read of the LCSC and JLCPCB part pages on 2026-12-20 with the parser of `scripts/sourcing_check.py`. The class and stock are from the pages. Equivalence of value, voltage and dielectric is from the page titles only. No datasheet of a candidate was read.

| Line | Now | Class now | Candidate | Class | JLCPCB stock | Same footprint | Effect on the design |
|---|---|---|---|---|---|---|---|
| 100n, 72 pieces (C8 to C23, C35 to C54, ...) | CL10B104KB8NNNC, C1591, Samsung | extended | CC0603KRX7R9BB104, C14663, Yageo | basic | 29,657,639 | yes (0603) | Same value, 50 V, X7R, 10 %. `hw/sim/scripts/dc_bias_caps.py` uses the DC-bias curve of the Samsung part; the Yageo curve is not read. At 5 V the Samsung loss is 0.2 %, so a change of the curve is unlikely to matter, but it is not shown. |
| C34, 1 nF on SENSE | CL05B102KB5NNNC, C14442, Samsung | extended | 0402B102K500NT, C1523, Walsin | basic | 3,332,649 | yes (0402) | Same value, 50 V, X7R, 10 %. Filter on the supervisor SENSE node. |
| R29, 180 k, HOLD_OK lower leg | 0402WGF1803TCE, C25760 | extended | 0402WGF2003TCE, C25764 (200 k) | basic | 2,497,042 | yes (0402) | **Correction of the first version of this report: not usable.** With R6 = 100 k, DZ1 at its 5.4 V maximum and 1 % resistors, GPIO6 reaches 3.62 V, above the 3.6 V limit of ADR-0036. A 150 k part (C25755) is a preferred-extended part and leaves 84 mV above VIH at the U5 release (2.56 V against 2.48 V, before leakage). Not swapped; see the journal. |

Effect on the extended-part count (first version: three swaps): 22 types become 19 (the table of `sourcing-check-2026-12-18-n4x.md` has 22 extended and 12 basic types). At a fee of about USD 3 per extended type (**from memory, not read**) the saving is about USD 9 of an order that is estimated at USD 125 to 240.

What a swap touches, so the owner can judge the cost: the part record in `sourcing/avl/` (`100n.yaml`, `1n--c-0402-1005metric.yaml`, `180k--r-0402-1005metric.yaml`), the MPN and LCSC fields in the schematic and board (`hw/kicad/gen/layout_full.py` then `hw/kicad/gen/pcb_sourcing.py`; no copper change), the evidence file of the part, `hw/sim/scripts/dc_bias_caps.py`, the tests that name the old MPNs (`scripts/tests/test_check_sourcing.py`, `hw/kicad/tests/test_sourcing.py`) and a changelog line.

## 2. Extended parts with no basic equivalent found

U1, U2, U5, U7, U8, U11 and U16 (ICs), U9 (module), D (LED), J1, SW1, TVS1, TVS2, DZ1 (diodes), C1 (68 nF C0G, hold-off timing), R22 (5 mohm sense), R_ILIM1 (16.2 k 0.1 %, current limit), R21 (887 k), R26 (910 k). The shop has no basic class for these. DZ1, TVS1 and TVS2 were **not searched for a basic part**. R21 and R26 are different footprints (0603 and 0402) and E96 values, so they cannot be merged without a board change.

Result: the swaps above cut the fee by one sixth at most. They do not bring the order under EUR 100 on their own. The levers that do are ENIG against HASL, shipping, preferred-extended status of the remaining parts (the page does not show it: `preferredComponentFlag` is undefined in the data) and whether J1 needs a surcharge.

## 3. Coupon gate (plan 11 question 7, plan 09 step 3, plan 17 section 4.6)

State on 2026-12-20, from the repository:
- The coupon model exists: `mech/freecad/coupons.py` makes one frame, six discs (recess 0, 0.15, 0.30 mm; plate 0.8 and 1.6 mm), one split stop ring and three arm coupons (arm thickness 0.8, 1.0, 1.2 mm; 1.80, 3.52, 6.07 N/mm per arm by calculation).
- No coupon was printed and no result is recorded. FreeCAD is not installed in this environment (`freecadcmd` not found), so no STEP or STL was exported.
- Plan 17, MECH-010 to MECH-013 and ADR-0026 are Draft or Accepted for direction only. The owner questions O1 to O6 of `docs/journal/2026-12-07-centre-button-mechanics.md` have no recorded answer.
- The B3U-1000P total travel and end force are not measured. The vertical chain is +-1.01 mm against about 0.05 mm of window, so a rigid plunger cannot work (plan 17 finding 4).

What the owner does to close the gate (not possible here):
1. Answer O1 to O6, and approve or change plan 17 and MECH-010 to MECH-013.
2. Build the coupons in CI (`scripts/ci_mech.sh`, FreeCAD AppImage) or on a machine with FreeCAD, then print them in the intended process.
3. Measure the force and click travel of a B3U-1000P bench sample with the arm coupons (TC-310, TC-311) and choose the support (M1 against M0).
4. Record the result. A pass keeps the stored board. A fail restarts the switch position or count (ADR-0026, S3 fallback) and the board changes again.

## 4. Not run

JLCPCB fees (PCB, assembly, extended, shipping, tax), the JLCPCB DFM viewer, any datasheet of a candidate part, the analysis of the R29 change, the DC-bias curve of the Yageo capacitor, any coupon print or force measurement, `fab-release` CI.

## 5. Update after the owner decision (2026-12-20)

Done: the 100 nF 0603 (C14663, basic), the 1 nF 0402 (C1523, basic) and DZ1 (C19077440, preferred extended, same BZT52C5V1S type). R29 is not swapped (section 1). Extended types: 22 become 20 plus one preferred-extended (DZ1), so the number of types that carry the normal extended fee is at most 19 if the preferred class is fee-free (**not read on the fee page**). Preferred-extended parts were found with the `preferredComponentFlag` filter of the JLCPCB parts search on 2026-12-20; the part pages themselves still print "expand".

## 6. Fee page read (2026-12-20)

The owner asked to read the fee page and record the policy. Record: `sourcing/snapshots/jlcpcb-fees-2026-12-20.md`; shop record `sourcing/suppliers/jlcpcb.yaml`.

- The Economic PCBA feeder-loading fee is **USD 3.07 per Extended component**; Basic and Promotional Extended parts are free. The "about USD 3" of sections 1 and 2 (from memory) was close.
- The preferred-extended flag of the search is the Promotional Extended class of the site. That settles the question left open in section 5: DZ1 (C19077440) is fee-free, inferred from the flag (the part page does not say it).
- The stored BOM has 14 Basic, 1 Promotional Extended and 19 Extended lines: 19 x 3.07 = USD 58.33. Assembly fees of the page for 2 boards: about USD 73 to 74 (setup 8.18, stencil 1.53, feeder loading 58.33, hand-soldering labour 3.58, SMT joints about 1.6, confirm placement 0.45).
- The three swaps of the journal saved 3 x 3.07 = USD 9.21 (two basic, one Promotional Extended).
- **Still not read:** PCB fabrication price, shipping, tax, the X-ray fee for leadless parts (U1, U16) on the order page. The EUR 100 limit is still not checked. Parts (about USD 25) plus assembly fees (about USD 74) are already about USD 99 before the bare board, shipping and tax, so the limit is very likely exceeded.
