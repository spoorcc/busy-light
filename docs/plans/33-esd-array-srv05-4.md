# 33 -- ESD array SRV05-4 instead of TPD4E05U06 (option C) (design doc)

- **Status:** Draft (2026-12-21). Not approved.
- **Date:** 2026-12-21  **Owner:** Ben Spoor
- **Area:** hw (same revision as plans 31 and 32)
- **Requirements addressed:** HW-021 amendment D72 (names the TPD4E05U06 and "no VBUS pin"), HW-003, **HW-017 and HW-018** (the approved text says the array "is not in the VBUS path" and gives placement distances to the VBUS and CC pads), HW-019 rule SQ-08 (one multi-channel array per connector); amends ADR-0035 (Accepted) in part. The amendments need a new owner approval because approved text names the part.
- **EGM review record:** RV-042 (round 1, covers plans 31 to 33); readiness pass pending. Round 1 changed this plan: annex B.
- **Reserved IDs (plan 31 section 8):** ADR-0043, RISK-069, hardware TC-338.

## 1. Problem definition

U16 TPD4E05U06 (USON-10, Extended, USD 3.07) protects D+, D-, CC1 and CC2. SRV05-4 (C7420376, Promotional, SOT-23-6, 4 channels, 1 pF from the listing) removes the fee. Out of scope: TVS1 (VBUS), TVS2 (button).

## 2. Constraints and assumptions

| # | Statement | Kind | Closing |
|---|---|---|---|
| C1 | The SRV05-4 datasheet has **not been read**; every figure here is from the shop listing. | **Unknown** | P1 read; no approval before |
| C2 | ADR-0035 chose the TPD4E05U06 because of its low clamp and the 5.5 V stand-off for CC (source may go to 5.5 V). The SRV05-4 is a 5 V rail-clamp type (diode to a rail) and its clamping and leakage behaviour at 5.5 V differ. | To verify | datasheet table; analysis in `hw/sim/` |
| C3 | ESD is **not tested** on this product (ADR-0035 text: ESD test not run). The evidence for C is datasheet only. | Fact | stated in the report; no claim of immunity |
| C4 | A SRV05-4 with VN pin to GND and VP pin to +5V needs a rail on VP, which is VBUS or the filtered +5V. A rail diode to VBUS puts a USB-C connector pin on the system rail during a strike (path to TVS1). | To verify | topology decision at P2 |
| C5 | CC lines at 5.5 V (source fault) must not conduct through the array. A rail-clamp part with VP at +5V conducts near 5 V plus a diode drop, so C5 can hold only if VP is **not** on a 5 V rail (open, or above 5.5 V) and the datasheet allows it; the ADR-0035 reason against this class (Rp current fed into VBUS) is answered at P2 or the plan stops. | To verify | P1, P2 |
| C6 | With plan 31 the CC lines feed ADC pins through 2.2 kohm, so the array clamp is the pin protection. | Design | coupled to plan 31 |

**Challenge.** The only reason to do C is USD 3.07, against a part whose ESD figures are unread, on the lines that reach the processor pins. If P1 shows a worse clamp or leakage at 5.5 V, plan 33 stops and U16 stays.

## 3. Alternatives considered

0 Keep U16 (reviewed, USD 3.07). 1 SRV05-4 (this plan; "option C" is the lettering of the fee-free report, not the option C of ADR-0035, which names the same part class). 2 Basic single-channel diodes per line: rejected by SQ-08 (HW-019, ADR-0033). 3 Another Promotional or Basic 4-line array: not yet searched; part of P1. ADR-0035 option C lists SRV05-4-ES (C5180248) and SRV05-4HTG (C151305), both Extended and **not** C7420376. The manufacturer and MPN of C7420376 are read at P1 and written into the `sourcing/avl/` record (rule 15); until then the part identity is unknown.

ADR needed: **ADR-0043**, supersedes ADR-0035 item (part choice) only.

## 4. Technical plan

Replace U16 in the nets D+, D-, CC1, CC2 (J1 side, ahead of everything: on CC1 and CC2 ahead of Rd and Rs of plan 31 (R24 and R25 are the 100 ohm **CC** series resistors of the generator, `hw/kicad/gen/layout_full.py` lines 609 and 610; plan 31 deletes them); D+ and D- have no series resistors in the stored board). Pin map from the datasheet at P1 (SOT-23-6: four I/O pins, VN, VP). Footprint SOT-23-6 replaces USON-10 (a footprint of the library `CUSTOM` is not needed). USB 2.0 full speed only (12 Mbit/s): 1 pF is not a limit.

## 5. Detailed implementation plan

- **P1** Read the datasheet (LCSC copy, allowed host), enter evidence claims (clamp at the ESD test current, leakage at 5 V and 5.5 V, capacitance, VP/VN use), second reader; compare with `hw/datasheets/` TPD4E05U06 in a table report `docs/verification/reports/esd-array-comparison.md`.
- **P2** Decision gate: C2 and C5 pass, else abandon. The topology of C4.
- **H1** `layout_full.py`: symbol and footprint of U16; record `sourcing/avl/` (U16 record; owner decision per rule 15 is this plan's approval); `hw/kicad/tests` pins.
- **H2** Hand routing with plans 31 and 32; strict DRC (USB pair length and impedance gates unchanged, `hw/kicad/hand/`).

## 6. Test and verification plan

| # | What | Pass | Run? |
|---|---|---|---|
| 1 | Datasheet comparison table | clamp <= TPD value or the delta accepted by the owner in writing; leakage at 5.5 V on CC no worse than the TPD4E05U06 figure of `hw/evidence/parts/tpd4e05u06.yaml` (the earlier [1] uA was a placeholder with no source) | no |
| 2 | Netlist test: four lines through U16, pin map | pass | no |
| 3 | USB enumeration and full-speed throughput on 3 of the 4 boards | enumerates; no errors in 10 min | no |
| 4 | Fault injection: U16 shorted/open rows of HW-021 (D72) | as the amendment | no |
| 5 | ESD gun test (IEC 61000-4-2) | not available; **not run, no immunity claim** | no |

## 7. Risks and open questions

Worse protection of the processor pins (C2); no ESD evidence (C3); the pin map and topology are unknown until P1. Q1 accept datasheet-only evidence, as ADR-0035 does for the current part? Q2 stop if the clamp is worse, or accept with a deviation?

## 8. Rollout / rollback and traceability

New: ADR-0043, RV-042. Amended: ADR-0035 note, HW-021 D72 rows, HW-003 text naming the array, `sourcing/avl/` record. Rollback: revert H1; the stored footprint returns. CHANGELOG at H2.

## Annex B -- round 1 findings and resolutions (2026-12-21)

| Finding | Resolution |
|---|---|
| 1 VP escape route "above 5.5 V" does not exist | Fixed: the board has no rail above 5.5 V; VP open is the only candidate and means a clamp with no return path (ESD protection of unknown quality). **P1 is a hard stop** unless the datasheet explicitly allows and specifies a floating VP; otherwise the plan stops at P2 and U16 stays. |
| 2 VP on a rail re-creates the M1 back-feed | Accepted: `review-full-board-goldfish.md` M1 and `analysis-n1-n2-readback-backfeed.md` section 3 found D+ at 3.3 V feeding VBUS through a rail diode with VBUS absent, and ADR-0035 lists the loss of the VBUS pin as a benefit. P2 must contain a back-feed analysis (3V3 present, VBUS 0, D+ high, CC at Rp) before any layout; CC is affected as well as D+ and D-. |
| 3 Clamp comparison basis | Fixed: before P1 the basis is fixed as "same waveform and current, typical against typical, or maximum against maximum". If the SRV05-4 publishes only 8/20 us surge (80 W, 4 A in the listing, about 20 V at 4 A) and no TLP data, the result is **STOP**, not "owner accepts a delta". |
| 4 Pin protection claim (C6) | Fixed: P2 computes the residual voltage and current at the ADC pins (through Rs) and at the USB pins for an 8 kV strike. The ESP32-C3 has no GPIO absolute maximum (Table 5-1), so the result is a statement of what is **not** known, not a pass. Plan 31 stands alone with U16 kept. |
| 5 Approved text contradicted; HW-017 and HW-018 missing | Fixed in the header: HW-017, HW-018 added; new owner approval needed. |
| 6 R24 and R25 mislabelled | Fixed (section 4): they are the CC resistors; plan 31 deletes them. |
| 7 USB signal integrity | Fixed: after P1 the plan names which pins are flow-through and shows the SOT-23-6 footprint against the HW-018 distances (4 mm to the VBUS pad, 6 mm to each CC pad) by an overlay or a layout trial; H2 states which gates are re-run (USB pair length and impedance are **not** assumed unchanged). |
| 8 Sourcing identity; owner decision | Fixed: P1 writes a dated sourcing snapshot (manufacturer, MPN, order number per shop, lifecycle, the date of the Promotional status). The replacement for a fee reason is an owner decision under HW-026 and HW-028, **separate** from approving the plan (Q3). |
| 9 Alternative 3 not searched; leadless and ENIG benefits | Open: the search for a Basic or Promotional array **without VP** is done before P1 (it can stop the plan cheaply, with the back-feed paper analysis). The leadless/X-ray and ENIG effect of removing U16 is not counted until the snapshot of fees is re-read. |
| 10 Coupling to plan 31 | Fixed: plan 33 is valid with plan 31 or with the existing TUSB321 (absolute maximum 6 V on CC): P2 analyses both, or states that it analysed only the plan 31 case. The array leakage at 1.6 V and 5.5 V is added to the margin script of plan 31 (A5). |
| 11 Test gaps | Fixed: bench CC leakage at 5.0 and 5.5 V and a back-feed row (VBUS absent) are acceptance rows; VP fault rows (open, to GND, to +5V, a line to VP) go into the HW-021 amendment; "3 of 4" means three boards tested and the fourth kept untouched as a reference; no immunity claim and no EMC evidence come from this change. |
| 12 Leakage criterion | Fixed: the limit is derived from plan 31's margin (leakage x 5.1 kohm inside the 32.8 mV budget), not from the TPD figure (the TPD file holds only 10 uA at 5.5 V and 10 nA at 2.5 V). |
| 13 Naming; ADR scores | The title keeps the report's lettering; ADR-0043 re-scores the ADR-0035 criteria with the new data and a fee criterion. |
| 14 Hidden files | Added to H1/H2 and the rollback: `scripts/check_license_map.py` (new evidence file), `hw/kicad/tests/test_esd_array.py`, `test_custom_fp_uson10.py`, `hw/kicad/gen/custom_fp.py`, the golden `board.net` and `board-generated.net`, the approved hashes and the hwq policy `protection_refs`, `hw/sim/scripts/dc_bias_caps.py`, `hw/kicad/hand/inputs/ring.kicad_pcb.src`; the TPD record and the USON footprint are kept for rollback. |
| 15 Process | Fixed: `regulatory-check` and the risk entries (RISK-069, array failure modes) are added; the datasheet read is the maker's own file, hashed like the TPD file; ADR-0043 waits on ADR-0041 and ADR-0042 (they exist only as plans). |

**Verdict of the author after round 1:** the two cheap stops (a Basic or Promotional array without VP, and the back-feed paper analysis) come **before** P1; the plan is likely to stop there. Recommendation to the owner: do not spend the layout effort until those two are done.
