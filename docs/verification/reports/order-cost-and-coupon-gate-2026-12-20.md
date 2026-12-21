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

## 7. Second round of swaps (owner approval 2026-12-21)

Done (journal D4, D5): R29 to 150 k (C25755) and TVS1 to H5VHD3BC (C20615804), both Promotional Extended. Extended lines: 19 become 17, so 17 x 3.07 = USD 52.19 of feeder loading (USD 6.14 less).

Looked for and **not** swappable without a change of function or of copper (live JLCPCB class search 2026-12-21):
- **R26 910 k, R21 887 k:** no 910 k part is Basic or Promotional in any maker (all "expand", flag false). A basic top resistor of 1 M with the stored 100 k raises the release threshold to up to about 4.8 V (ADR-0025 needs it below 4.5 V); 1 M with 120 k lowers the falling minimum to about 3.6 V. 110 k is not Basic. Left.
- **R_ILIM1 16.2 k 0.1 %:** sets the 623 mA step-1 maximum (HW-020, `analysis-ilim-steps.md`); a 1 % part cannot meet it. Left.
- **C1 68 nF C0G 1206:** the only 1206 X7R basic capacitor is 100 nF; X7R tolerance, temperature and bias do not hold the 221.8 to 572.7 ms window. Left.
- **U11 (AHCT125), U2 (LVC04), U1, U5, U7, U8, U9, U16, J1, SW1, LED:** no Basic or Promotional equivalent found by search (SN74AHCT1G125, 74HCT1G125, 74LVC1G04, TUSB321, WS2812B-2020).

Proposals that need the owner and change function or copper (not done):
- **Remove U2** (CC_OK inverter; plan 27 D1 already decided; saves USD 3.07 and a part; changes copper and HW-021/SW-009 text).
- **R22 5 mohm to 0 ohm** (Basic; loses the Kelvin current measurement of HW-017; changes the footprint and copper).
- **TVS2 to H3V3SD3B** (promotional; clamps 9.5 V at 1 A against 8 V today; surge analysis open).

Not run: the KiCad container suite result of this change is in the commit message; the order package (`scripts/fab.sh`); any bench measurement.

## 8. All-in cost to the Netherlands (2026-12-21): what is read and what is a guess

Read: `sourcing/snapshots/jlcpcb-fees-2026-12-20.md` (assembly) and `sourcing/snapshots/jlcpcb-eu-import-2026-12-21.md` (VAT, duty, handling). **Not readable without an account and the Gerber files:** the PCB price and the DHL shipping rate (script-rendered quote; the price endpoint answered 404). The two ranges below are the assistant's **assumptions**, not figures from JLCPCB. Everything is USD unless marked EUR.

| Line | Today (17 Extended) | With options A to E of the first-principles report (7 Extended) | Basis |
|---|---|---|---|
| Assembly fees, 2 boards | about 67 | about 37 | read: setup 8.18, stencil 1.53, labour 3.58, feeder 3.07 per Extended type, joints; 17 x 3.07 = 52.19 or 7 x 3.07 = 21.49 |
| Parts | about 25 | about 25 | estimate of 2026-12-20 (shop prices not re-read; the removed parts are cents to dollars) |
| PCB, 2 boards | **10 to 40, unknown** | same, minus the layer saving if two layers work | assumption; the layer and finish price steps are **not read** |
| Shipping, DHL Express | **20 to 40, unknown** | same | assumption |
| Subtotal before import | about 122 to 172 | about 92 to 142 | sum |
| VAT, 21 % (rate not on the page; standard Dutch rate) | 26 to 36 | 19 to 30 | arithmetic on the subtotal; collected at checkout under IOSS up to USD 170 |
| Customs duty, EUR 3 per HS code, and handling fee, EUR 2 per line item | EUR 5 to 10 (1 to 2 lines) | EUR 5 to 10 | read; number of lines unknown |
| **Total, estimated** | **about 150 to 220** | **about 115 to 180** | |

Reading:
- **The EUR 100 limit is not met in either case**, on these assumptions. The assembly fees alone are above it today (67 plus 25 parts is already about 92 before PCB, shipping and tax).
- **The USD 170 IOSS threshold is a cliff.** Above it the VAT is not collected at checkout: the importer pays VAT and duty to DHL, plus the disbursement fee of 2 %, minimum EUR 16.50, per shipment. A larger order can cost more per board than a smaller one for that reason; check the checkout.
- **B2B or B2C is not decided.** A B2B order with a VAT number goes through formal customs clearance at the standard tariff (not analysed).
- **Layer count:** a 2-layer board saves only the layer step of the PCB price (not read; on the entry prices of JLCPCB it is in the order of a few USD per board). The saving is small against the other lines; it does not justify a new routing trial or the EMC risk by itself.
- **Largest levers, in USD:** the remaining Extended fees (17 to 7 lines: 31), the EUR 100 target itself (set by the fixed fees and shipping), quantity (setup, stencil, labour and shipping are per order), and the cliff above.

To close the gaps: open the quote page of a JLCPCB account with the Gerber files and read the PCB price for 2 and 4 layers with HASL, OSP and ENIG, and the shipping rate for DHL Express and DHL Express (DDP) to the Netherlands; the final price is shown at checkout.

## 9. Same estimate for 4 assembled boards, B2C (owner answer 2026-12-21)

Owner: "It's a private order, so B2C. Assume 4 boards." B2C means the IOSS and EUR 3 duty rules of `sourcing/snapshots/jlcpcb-eu-import-2026-12-21.md` apply as read. Assumption: 5 PCBs are made (the 5-board panel of plan 08 and the usual minimum) and 4 are assembled. The same two unknowns as in section 8 stay unknown (PCB price, DHL rate); the ranges are assumptions.

| Line, USD | Today (17 Extended) | Options A to E (7 Extended) | Basis |
|---|---|---|---|
| Assembly fees | about 69 | about 38 | setup 8.18 + stencil 1.53 + labour 3.58 + confirm placement 0.45 + joints about 2,000 x 0.0016 = 3.2 + feeder 3.07 per Extended type (52.19 or 21.49). The feeder fee does **not** grow with the number of boards |
| Parts, 4 boards | about 45 | about 45 | about 25 for 2 boards (LCSC ladder of 2026-12-18) scaled by 4/2 less a price break: estimate |
| PCB (5 pieces) | 10 to 40, unknown | same | assumption |
| DHL Express | 20 to 45, unknown | same | assumption (slightly heavier parcel) |
| Subtotal before import | about 144 to 199 | about 113 to 168 | sum |
| VAT 21 % | 30 to 42 | 24 to 35 | arithmetic on the subtotal incl. shipping; Dutch rate not on the JLCPCB page |
| Customs EUR 3 per HS code and handling EUR 2 per line | EUR 5 to 10 | EUR 5 to 10 | read; lines unknown |
| **Total, estimated** | **about 180 to 250** | **about 145 to 215** | |
| **Per assembled board** | **about 45 to 63** | **about 36 to 54** | total / 4 |

Reading:
- **Per board the cost falls by about 40 %** against 2 boards (about 75 to 110 each): the fixed lines (setup, stencil, labour, the Extended fees, shipping minimum) are spread over 4.
- **IOSS cliff.** Goods without shipping are about 124 to 154 today (under USD 170), so VAT is collected at checkout. If JLCPCB counts the shipping in the USD 170, the upper end of today's range (199) is over it: VAT and duty are then paid to DHL at delivery, with the disbursement fee of 2 %, minimum EUR 16.50. The options A to E take the order clearly under the threshold. Check the order page for how the threshold is counted.
- **The EUR 100 target is not met** for the whole order at 4 boards. It is met per board only if the total, not the unit price, is the limit that matters: say which one applies.
- The still-open reads are the same as section 8: the quote page of an account for the PCB price (layers, finish) and for the DHL rate.

## 10. Other cost levers, ranked (2026-12-21, 4 assembled boards, B2C)

Read live on 2026-12-21: JLCPCB parts prices for all 34 BOM lines (search API, price ladders at the order quantity), the board file (vias, holes, sides), the JLCPCB coupon help page, the capabilities page. Unit prices are shop list prices; the order page may add minimum-quantity or loss quantities (not read).

**Where the money goes (USD, 4 boards, today).** Assembly fees about 69, of which the Extended fee is 52 (17 types). Parts about 49 (12.4 per board): ESP32 module 3.11, 36 LEDs 2.64 (0.073 each), U5 1.83, J1 1.43, U1 1.27, U7 0.54, the rest under 0.25 each. Then PCB, shipping, VAT (not read or assumed).

| Rank | Lever | Saving, 4 boards | Basis and what it needs |
|---|---|---|---|
| 1 | **Option A (ADC reads CC; drops U1, U5, U2, R21, R26, C1)** | **about 31** | fee 6 x 3.07 = 18.42 plus parts about 12.4 (U5 7.33, U1 5.06 for 4 boards) less two small resistors. Needs the owner decision, bench check, new board revision |
| 2 | **Quantity** | per board: see table below | setup, stencil, labour and the Extended fees are per order, not per board |
| 3 | **New-customer coupons** | up to 70 in total, per page | the help page says new customers can receive a total of USD 70 in coupons; the type and number depend on the shipping address and payment method; one coupon per order batch; a PCBA coupon cannot be used on a PCB order. Not verifiable without an account: look under "My Coupon" before paying |
| 4 | Options B, C, E, D | 3.07 each (fee) plus a little part cost | see the first-principles report |
| 5 | **Cheaper shipping method** | not known | DHL Express is normally the dearest option; slower methods exist (not read: the rates are script-rendered). Compare at checkout |
| 6 | **Combine shipping with the housing** | one shipping instead of two | the JLCPCB cart has a "combine shipping" function. The housing is 3D printed: if it is ordered from JLC3DP, ordering it in the same shipment avoids a second freight cost (prices not read) |
| 7 | Leadless parts (U1 X2QFN, U16 USON) | 3 to 13 | X-ray fee USD 1.64 per piece for 1 to 10 pieces; the unit (board or part) is not known: 2 parts x 4 boards x 1.64 = 13 at most. Gone with options A and C |
| 8 | J1 is through-hole (20 pads, attribute through_hole) | about 5 if replaced | manual joints 20 x 4 x 0.0164 = 1.31 plus the hand-soldering labour 3.58 per order. No SMT USB-C connector in Basic or Promotional was found; the connector is a mechanical decision. Do not change for 5 USD |
| 9 | LED count | about 0.08 per LED per board (0.3 each for 4) | 0.073 LED + 0.004 capacitor + joints; going from 36 to 24 saves about 4 for 4 boards. A product decision (HW-001), not an optimisation |

**Not a lever (checked):**
- **Vias:** all 223 are 0.3 mm hole, 0.6 mm pad. The JLCPCB capabilities page says that 0.1 or 0.15 mm holes (and 0.2 or 0.25 mm with a pad under 0.45 mm) cost more; 0.3 mm is standard, so no surcharge.
- **Sides:** all parts on one side (HW-008): the Economic single-sided rule is met.
- **Finish:** ENIG about 0.14 USD for two boards on the stated area rate. Layer count: small, see section 8.
- **Panel:** the order of plan 08 is a 5-piece panel; the price tiers on the marketing pages are by area up to 100 x 100 mm. Not read for this board.

**Quantity (assembly fees plus parts per assembled board; PCB, shipping and tax excluded because they are not read).** Arithmetic: fixed = 13.7 (setup, stencil, labour, confirm placement) + Extended fee; joints 0.8 per board; parts from the price ladders.

| Boards | Today (fee 52.19): per board | Options A to E (fee 21.49): per board |
|---|---|---|
| 2 | about 46 | about 28 |
| 4 | about 30 | about 18 |
| 10 | about 18 | about 12 |
| 20 | about 15 | about 10 |

Rule: the Extended fee falls from 13 per board at 4 boards to 5 at 10 and 2.6 at 20. Economic PCBA takes 2 to 50 boards. If you will build more than 4 in the next months, one larger order is cheaper per board than two small ones, at the price of stock held. PCB price and shipping also scale, but not linearly (not read).

**What I would do first, in order:** (1) read the quote page and check "My Coupon" before paying; (2) decide option A (the largest single saving) and the coupon gate together, because both change the board; (3) decide the order quantity; (4) compare shipping methods at checkout and combine with the housing order if it is printed by JLCPCB.

