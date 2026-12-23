# Alternates for every BOM line, 2026-12-21

- **Date:** 2026-12-21. **Author:** assistant. **Status:** Draft result for the owner. No part, record, schematic, requirement or ADR is changed. Every candidate below is a **lead**; none is approved (plan 26, section 1; HW-008).
- **Asked by:** owner request of 2026-12-21: "Ensure everything has a alternate part". Continues `second-sources-2026-12-16.md` and `second-sources-2026-12-18.md`.
- **Scope:** the 34 part records in `sourcing/avl/`, plus the two new resistors of plan 31 (C25905 5.1 kohm, C25879 2.2 kohm; shop class read in `sourcing/snapshots/shop-class-resistors-2026-12-21.md`). 36 lines.
- **Correction to earlier reports:** the TVS lines are now H5VHD3BC (TVS1) and H3V3SD3B (TVS2) (`sourcing/avl/tvs.yaml`, `esd-diode.yaml`; Zhuhai Hongjiacheng). The PESD5V0S1BA and PESD3V3L1BA candidates in the 12-16 and 12-18 reports belong to an older design and are not used here.
- **Method:** web search (standard mode), one query per line that had no candidate in the earlier reports or whose candidate was not yet checked. Results are leads from distributor and vendor pages. No datasheet of any candidate was read in full. No live shop stock was checked for candidates unless the source quotes it with a date.
- **Not claimed:** equivalence, pinout, footprint, electrical fit, stock, price, lifecycle of any candidate.

## 1. Result

- **Lines with at least one lead:** 28 of 36 as counted on 2026-12-21 (26 in section 2, and C5 and C2 in section 2a). Correction 2026-12-22: C5 has no LCSC-orderable lead (section 2a), so **27 of 36** lines have an orderable lead. Both C2 leads are verified on LCSC but are JLCPCB Extended (fee).
- **Lines with no credible alternate found:** 8 on 2026-12-21, listed in section 3; on 2026-12-22 C5 is added (no orderable lead), giving **9**. They need an owner decision (a datasheet search, a waiver, or a design change). The D1 WS2812B line has a candidate, WS2812C-2020-V1, blocked if the product must run at -40 C (section 3b).

## 2. Lines with a lead

| Line (record) | BOM MPN, LCSC | Lead | Source | Finding | Status |
|---|---|---|---|---|---|
| R 100 ohm (R24, R25) | 0402WGF1000TCE, C25076 | Yageo RC0402FR-07100RL | 12-16 report | Same 0402 1 % thick film; large Mouser stock | B |
| R 100 k (R1, R6, R8, R27, R28) | 0402WGF1003TCE, C25741 | Yageo RC0402FR-07100KL | 12-16 report | Same | B |
| R 1 k (R12) | 0402WGF1001TCE, C11702 | Yageo RC0402FR-071KL | 12-16 report | Same | B |
| R 10 k (R9, R11, R16, R17, R23) | 0402WGF1002TCE, C25744 | Yageo RC0402FR-0710KL | 12-16 report | Same | B |
| R 330 ohm (R10) | 0402WGF3300TCE, C25104 | Yageo RC0402FR-07330RL | 12-16 report | Same | B |
| R 470 ohm (R_SU1) | 0402WGF4700TCE, C25117 | Yageo RC0402FR-07470RL | 12-16 report | Same | B |
| R 150 k (R29) | 0402WGF1503TCE, C25755 | [Yageo RC0402FR-07150KL](https://www.digikey.com/en/products/detail/yageo/RC0402FR-07150KL/726542) | 2026-12-21 search | ±1 %, 0402, 50 V, 62.5 mW. Tempco: ±100 ppm/°C on most listings, ±250 on one. **JLCPCB class of C93947: Extended (`expand`), read 2026-12-22.** The stored C25755 is Basic, so this lead adds a fee and is not a fee saving. | B, but not Basic: no benefit for the fee |
| R 5.1 k (new, plan 31, C25905) | 0402WGF5101TCE, C25905 | [Yageo RC0402FR-075K1L](https://www.lcsc.com/product-detail/C105872.html) | 2026-12-21 search | ±1 %, 0402, 50 V, 62.5 mW, ±100 ppm/°C. **JLCPCB class of C105872: Extended (`expand`), read 2026-12-22.** The stored C25905 is Basic. | B, but not Basic: no benefit for the fee |
| R 2.2 k (new, plan 31, C25879) | 0402WGF2201TCE, C25879 | [Yageo RC0402FR-072K2L](https://www.lcsc.com/product-detail/C114762.html) | 2026-12-21 search | ±1 %, 0402, 50 V, 62.5 mW. A ±250 ppm/°C result belongs to a different family (RC32H), not this part. **JLCPCB class of C114762: Extended (`expand`), read 2026-12-22.** The stored C25879 is Basic. | B, but not Basic: no benefit for the fee |
| R 16.2 k (R_ILIM1) | RT0603BRD0716K2L, C728583 | Panasonic ERA3AEB1622V | 12-18 report | ±0.1 %, 0603 thin film; out of stock on that snapshot | B: TCR conflict (25 vs 15 ppm/°C) |
| R 887 k (R21) | AC0603FR-07887KL, C228084 | Yageo RC0603FR-07887KL | 12-18 report | Same value and size; TCR conflict (100 vs 150 ppm) | B: check TCR |
| R 910 k (R26) | ERJ2RKF9103X, C409936 | Yageo AC0402FR-7W910KL | 12-18 report | Power rating conflict (63 vs 100 mW) | B: check power |
| C 100 nF 0402 (C26, C33, C55, C56, C59) | CL05B104KO5NNNC, C1525 | Murata GRM155R71C104KA88D | 12-16 report | Restricted check; stock 49,932 at Mouser on that date | B |
| C 100 nF 0603 (C8 and others) | CC0603KRX7R9BB104, C14663 | TDK C1608X7R1H104K | 12-18 report | Distributor claim only | B: check datasheet |
| C 10 uF 0603 X5R 10 V (C6) | CL10A106KP8NNNC, C19702 | [Yageo CC0603KRX5R6BB106](https://www.digikey.com/en/products/detail/yageo/CC0603KRX5R6BB106/5195684) | 12-18 report | Best-supported lead; stock conflicts between listings | B: **DC-bias analysed; redo the analysis** |
| C 10 uF 0603 X5R 25 V (C3) | CL21A106KAYNNNE, C15850 | Murata GRM21BR61E106KA73L | 12-16 report | 7.5 M at Mouser on 2026-12-16 | B: **DC-bias analysed (HW-014, HW-015)** |
| C 68 nF C0G 1206 50 V (C1) | GRM3195C1H683JA05D, C3847777 | [Murata GRM31C5C1H683JA01L](https://www.digikey.com/en/products/detail/murata-electronics/GRM31C5C1H683JA01L/702624) | 2026-12-21 search | Same value, voltage, C0G, 1206; ±5 %. Suffix differs: check the approval sheet. | B |
| C 1 nF 0402 (C34 record) | 0402B102K500NT, C1523 | [Murata GRM155R71H102KA01D](https://www.digikey.com/en/products/detail/murata-electronics/GRM155R71H102KA01D/587225) | 2026-12-21 search | 1 nF, 50 V, X7R, 0402, ±10 %, active. The 12-16 candidate was for the replaced Samsung part; this is the same value and class. | B |
| C 1 uF 0402 (C7) | CL05A105KA5NQNC, C52923 | Murata GRM155R61E105KA12D | 12-16 report | Class A at Mouser | B |
| U7 TPS2553DBVR | TPS2553DBVR, C55266 | [TI TPS25221DBVR](https://www.ti.com/product/TPS25221) | 12-18 report | TI says pin-to-pin with TPS2553; 275 mA to 2.7 A current limit set by R (formula differs) | B: **ILIM checked 2026-12-22** (`analysis-u7-tps25221-ilim-2026-12-22.md`): no plain swap (about 3.4 A at 16.2 kOhm). A swap needs R_ILIM 34.25 to 34.64 kOhm (no E96 value fits), and the high limit at 34 kOhm is not established. Keep TPS2553 unless the owner accepts the bench step |
| U8 TLV75733PDBVR | TLV75733PDBVR, C485517 | [TLV75733PDYDR (TI, DYD package)](https://www.lcsc.com/product-detail/Linear-Voltage-Regulators-LDO_Texas-Instruments-TLV75733PDBVR_C485517.html) | 12-18 report | Same device, other package; footprint change | B |
| U11 SN74AHCT1G125DCKR | SN74AHCT1G125DCKR, C350557 | Nexperia 74LVC1G125GW, 74AHC1G125GW | 12-18 report | Same function; input levels and VCC range differ | B: check levels |
| U2 SN74LVC1G04DCKR | SN74LVC1G04DCKR, C8207 | Nexperia 74LVC1G04GW | 12-18 report | Same function; the distributor pages disagree on Schmitt input | B: check datasheet |
| U16 TPD4E05U06DQAR | TPD4E05U06DQAR, C138714 | [TECH PUBLIC TPD4E05U06DQAR (LCSC C2827646)](https://www.lcsc.com/product-detail/ESD-Protection-Devices_TECH-PUBLIC-TPD4E05U06DQAR_C2827646.html) | 2026-12-21 search | Same part number, same USON-10 package, listed 4 channels, 5.5 V standoff. A listing, not a datasheet. **JLCPCB class of C2827646: Extended (`expand`), read 2026-12-22.** The stored C138714 is also Extended, so no fee change. | B: datasheet and pinout |
| SW1 B3U-1000P, C231329 | B3U-1000P | GT-TC032A-H015-L1 (G-Switch), HX TS253015A2P | 12-18 report | 3 x 2.5 mm class; forces differ | B: mechanical and coupon check (ADR-0026) |
| DZ1 BZT52C5V1S, C19077440 | BZT52C5V1S | Taiwan Semiconductor BZT52C5V1S RRG | 12-16 report | Same part number, other maker | B |

## 2a. Capacitors C5 (2.2 uF) and C2 (4.7 uF), search of 2026-12-21

Both records are 0603, X5R, 16 V, +-10 %, and both are DC-bias analysed (`hw/sim/scripts/dc_bias_caps.py`, Samsung curve). Any lead below needs that analysis again before it replaces the part.

| Line | BOM MPN, LCSC | Lead | Source | Finding | Status |
|---|---|---|---|---|---|
| C5 2.2 uF 16 V X5R 0603 | CL10A225KO8NNNC, C23630 | Kyocera AVX 0603YD225KAT2A | LCSC "Direct" alternative; Octopart same-spec pairing (2026-12-21 search) | 2.2 uF, X5R, 16 V, +-10 %, 0603 per Octopart. **Correction 2026-12-22:** the earlier link pointed to the Samsung BOM part page (C23630), not to this part. A search on 2026-12-22 found no LCSC number for 0603YD225KAT2A (LCSC C597234 is 06036D225KAT2A, another series). The BOM part C23630 is JLCPCB Basic (`base`). | B: no LCSC part found; find one, then datasheet and DC bias |
| C5 | same | Murata GRM188R6YA225KA12D | LCSC "Upgrade" | Not verified; named as upgrade only. The earlier link pointed to the Samsung page (C23630); no LCSC number read for this part. | B: find LCSC number, check datasheet and ratings |
| C5 | same | Murata GRM188R61C225KE15D | 2026-12-21 search | **Rejected:** Arrow LTB, LionCircuits EOL. | Not valid |
| C2 4.7 uF 16 V X5R 0603 | CL10A475KO8NNNC, C19666 | [Taiyo Yuden EMK107ABJ475KA-T, LCSC C92758](https://www.lcsc.com/product-detail/C92758.html) | LCSC "Direct" alternative; LCSC page read 2026-12-22 (title matches, stock 19,440) | JLCPCB class **Extended** (`expand`), read 2026-12-22: the feeder fee applies (USD 3.07 per part, Economic PCBA). The BOM part C19666 is Basic. Datasheet read 2026-12-22 (`sourcing/snapshots/evidence/c2-4u7-leads-2026-12-22/`): 16 V, X5R, 0603, +-10 %. DC bias is a graph only: about -52 % at 5.25 V, retention about 0.48 (read at +-3 points), against the model's Samsung 0.4705 at 5.36 V. A screening value only. | B: numeric DC-bias data from the maker; fee decision |
| C2 | same | [Murata GRM188R61C475KE11D](https://www.digikey.com/en/products/detail/murata-electronics/GRM188R61C475KE11D/4905341) | DigiKey parametric equivalent; Murata datasheet copy (Octopart) | 4.7 uF, +-10 %, 16 V, X5R, 0603, -55 to 85 C. DigiKey active, lead time 12 to 17 weeks depending on listing. | B: datasheet on murata.com and DC bias |
| C2 | same | [Kyocera AVX 0603YD475KAT2A, LCSC C1512034](https://www.lcsc.com/product-detail/C1512034.html) | LCSC "Similar"; Octopart same-spec pairing; LCSC page read 2026-12-22 | Same specification as the Samsung part per Octopart. JLCPCB class **Extended** (`expand`), read 2026-12-22: fee applies. LCSC stock reads 3 units on 2026-12-22. | B: check datasheet and DC bias; stock and fee decision |
| C2 | same | Murata GRM188R6YA475KE15D, GRM188R61E475KE11D | LCSC "Upgrade" | Named as upgrades; not verified. | B: check ratings |

Note (2026-12-22): JLCPCB class read for C92758 (Taiyo Yuden) and C1512034 (Kyocera AVX 0603YD475KAT2A): both Extended (`expand`). The Samsung BOM parts C23630 and C19666 are Basic. The C2 leads therefore add the feeder fee unless a Basic part is found. The Murata GRM188R61C475KE11D is not checked for class or LCSC number. The 2026-12-21 links to C23630 and C19666 were the BOM parts' pages, not the leads', and are corrected above.

## 3. Lines with no credible alternate

| Line | BOM MPN, LCSC | What was found | What is needed |
|---|---|---|---|
| R22 5 mohm Kelvin shunt | RLM12FTCMR005, C316225 | Search of 2026-12-21: no 1206, 1 W, 5 mohm part with confirmed Kelvin terminals. Checked: Vishay WSK1206 is Kelvin but 0.25 W and 10 to 50 mohm (not 5 mohm); Vishay WSKW0612 is Kelvin, 0.5 to 5 mohm, but a 0612 package (footprint change; 1.0 W, confirmed in the 2024 datasheet, see 3c). Milliohm HoLR1206-1W-5mR (C601096), TT LRMAM1206-R005FT5, Yageo PE1206FRM470R005L: same value and size, Kelvin not confirmed in their text. | **C for the Kelvin function.** TA-I datasheet read 2026-12-22 (`sourcing/snapshots/evidence/ta-i-rlm12-2026-12-22/`): RLM12 is a **two-terminal** chip; its recommended land has a copper pad per end and a thin sense trace from each pad. Kelvin sensing is therefore a pad layout, not a four-terminal part. The board footprint `R_1206_Kelvin` (plan 11 C5, `hw/kicad/gen/custom_fp.py`) splits each end into two pads: 1.125 x 0.80 mm, 0.15 mm gap, 4.05 x 1.75 mm overall. This does not match the TA-I land figures (a 1.8, b 1.7, L 1.6 mm), and the evidence note `hw/evidence/parts/rlm12.yaml` line 110 ('not a Kelvin connection') predates the plan 11 C5 footprint. Lead: WSKW0612 (Kelvin, footprint change). **Owner: check the R_1206_Kelvin land against the TA-I drawing before the copper gate, and update the evidence note.** |
| H3V3SD3B ESD diode (TVS2) | H3V3SD3B, C20615802 | Datasheet saved: [H3V3SD3B rev 2.1](../../../sourcing/snapshots/evidence/tvs-datasheets-2026-12-21/README.md). Bidirectional 3.3 V, SOD-323, **1.0 pF typ, 1.5 pF max**, VC 9.5 V at 1 A, 19 V at 20 A, 380 W, +-30 kV. Search of 2026-12-21: no bidirectional 3.3 V SOD-323 part with about 1 pF and +-30 kV found. **Corrected 2026-12-22:** one lead with 0.8 pF typ and +-30 kV contact exists (MCC ESDSLC3V3D3B-TP, section 3d); it is not yet a usable alternate (LCSC stock 0, directionality not stated). Not comparable: SD03CS (about 30 pF), KUUSD03W and CESD3V3D3 (unidirectional, 450 pF). TI TSD-series (under 7 pF typ) is low-capacitance but its 3.3 V variant is not confirmed. | **No credible lead yet.** Owner: confirm the 1 pF requirement, or accept a higher-capacitance part and redo the signal analysis |
| H5VHD3BC TVS (TVS1) | H5VHD3BC, C20615804 | Datasheet saved: [H5VHD3BC rev 2.1](../../../sourcing/snapshots/evidence/tvs-datasheets-2026-12-21/README.md). Bidirectional 5 V, SOD-323, **100 pF max**, VC 14 V at 20 A, 16 V at 25 A, 400 W, +-30 kV. Withdrawn: H5VSD3B (1.5 pF) is **not** a match. Leads, not checked against the datasheet: Bourns CDSOD323-T05C (bidirectional 5 V, SOD-323, about 3 pF typ, 350 W; clamp 18.3 V at 17 A, higher than H5VHD3BC); UMD05B-323J (bidirectional 5 V, SOD-323, 350 W, stated 1 pF effective); MDD SD05C (bidirectional 5 V, SOD-323, 350 W; capacitance not read). Littelfuse SD05C (saved, 200 pF max) has the same function but more capacitance. | B (leads, need datasheet check): TVS1's function (which net it protects) decides whether 100 pF is acceptable |
| U9 ESP32-C3-MINI-1-H4X | ESP32-C3-MINI-1-H4X, C41349510 | Single vendor (12-18 report, owner decision D85). No pin-compatible module found in this search. | **Owner, 2026-12-21: single source accepted for now; no further search.** Record as single-source risk (plan 26, DEV-013, RISK-061). |
| U5 TPS3808G01DBVR | TPS3808G01DBVR, C19653 | Family members differ by grade or suffix only (12-18 report). No second source. | Owner: waiver, Mouser buy, or design change |
| U1 TUSB321RWBR | TUSB321RWBR, C139392 | No pin-compatible alternate found. TUSB321AI (sibling) and TUSB422 are not pin-checked. U1 is removed under plan 31 option 2. | Owner: decide with plan 31 |
| J1 USB4085-GF-A | USB4085-GF-A, C7095263 | No pin-compatible alternate. SnapEDA: "No alternative parts found". The part has a non-standard 16-pin charge and USB 2.0 pinout (SuperSpeed contacts omitted). | **Owner, 2026-12-21: single source accepted for now; no further search.** |
| D1 and the other WS2812B-2020 LEDs | WS2812B-2020-V6, C52917434 | No checked alternate (12-16 and 12-18 reports). Package size differs across sources (2.0 x 2.0 or 2.2 x 2.0 mm). | Owner: a WS2812-compatible search with a datasheet check |

## 3a. TVS1 and TVS2: where they sit, and what the datasheets allow (investigation, 2026-12-21)

**Where they sit (generator `hw/kicad/gen/layout_full.py`):**
- **TVS1** is across VBUS and GND at the connector (lines 594 to 597). It is the hot-plug surge clamp on the connector side (ADR-0021: "the only protection on the connector side"). VBUS is a power line, not a data line, so 100 pF is not a signal-integrity problem. The clamp voltage and power are the real constraints.
- **TVS2** is across the BUTTON net and GND (lines 862 to 864). The button is a slow mechanical line, with R12 (1 k) in series and GPIO5 on the internal pull-up (ADR-0023, HW-007). A 1 pF class is not required by any signal.

**Which part is on the board.** The board uses **H5VHD3BC** for TVS1 (`sourcing/avl/tvs.yaml`; `hw/kicad/gen/layout_full.py`; `hw/kicad/tests/test_sourcing.py` line 127). The owner decided it (journal D5, recorded in commit `0abed6e` on 2026-12-21, to cut the extended-part fee). ADR-0021, ADR-0024 and ADR-0025 still name PESD5V0S1BA for TVS1, and their clamp figures (14 V at 12 A) belong to that part. The docs are stale on this point.
- **TVS2:** the owner selected "TVS2 uses TVS1's part (H5VHD3BC)". The assistant chose H3V3SD3B instead (journal D6, commit `0abed6e` and the 2026-12-21 handoff), because it has a known 1 A clamp. **The owner has not confirmed that choice.** One record change reverts it.

**TVS2 and the GPIO limit (ESP32-C3 datasheet v2.5, saved in `sourcing/snapshots/evidence/esp32c3-ds-v2.5-2026-12-21/`):**
- The datasheet gives no GPIO absolute maximum. Table 5-1 lists only the input power pins (-0.3 to 3.6 V). This confirms the "source missing" note in analysis-tvs2.
- The closest recorded figure is the VIH ceiling in Table 5-4: VDD + 0.3 V, about 3.6 V at 3.3 V. It is a DC input level, not an absolute maximum.
- H3V3SD3B clamps at 9.5 V at 1 A and 19 V at 20 A. Neither clamp holds GPIO5 below 3.6 V. The pin is protected only by R12 and by the processor's internal diodes, whose ratings are not in any record. This is not verified.

**TVS1 at the ADR-0025 margin (`hw/kicad/sim/vdd_u1_clamp.py`, run 2026-12-21, unchanged model).** The model takes the TVS1 clamp as VBUS_IC. The zener model is now checked against the stored part: BZT52C5V1S has ZZT 60 ohm at 5 mA and VZ max 5.4 V, the same as the model's RDIF and VZ_MAX (datasheet saved 2026-12-22). The 'rdif not read' caveat no longer applies. ADR-0021 used 8 to 14 V; H5VHD3BC clamps at 14 V only at 20 A and at 16 V at 25 A, so the 14 V row is not the upper bound for this part.

**Correction (2026-12-22).** The earlier statement that H5VHD3BC clamps higher than PESD5V0S1BA at equal current was wrong. PESD5V0S1BA (read 2026-12-22, `sourcing/snapshots/evidence/tvs-zener-datasheets-2026-12-22/`) is 10 V at 1 A and 14 V at 12 A, and it is rated to 12 A only. A TVS clamp rises with current, so H5VHD3BC, at 14 V at 20 A, is at or below 14 V at 12 A. It is also rated to 25 A. On the datasheet figures, H5VHD3BC is the lower clamp at equal current, not the higher one. The datasheets give maxima only, and the clamp curve between points is not given, so this is a datasheet comparison, not a measurement.

| VBUS_IC (TVS1 clamp) | VDD_U1 | Margin to 7.0 V (TPS3808G01, board) | Margin to 6.5 V (TPS3808E, ADR-0025 proposal) | Against 6.0 V recommended (TPS3808E) |
|---|---|---|---|---|
| 14 V (ADR-0021 top) | 6.11 V | +0.89 V | +0.39 V | -0.11 V |
| 15 V | 6.22 V | +0.78 V | +0.28 V | -0.22 V |
| **16 V (H5VHD3BC at 25 A)** | **6.33 V** | **+0.67 V** | **+0.17 V** | **-0.33 V** |
| 18 V | 6.56 V | +0.44 V | -0.06 V (above absolute maximum) | -0.56 V |

Reading: with the H5VHD3BC clamp, the proposed TPS3808E keeps only +0.17 V to its absolute maximum, and sits above its recommended VDD. Verified 2026-12-22: TI tps3808e.pdf (SNVSCE0B, non-automotive, lists TPS3808EG01DBVR) gives VDD absolute maximum 6.5 V and recommended 6 V; saved in `sourcing/snapshots/evidence/tps3808e-2026-12-22/`. The board part TPS3808G01 is 7 V absolute and 6.5 V recommended (family datasheet SBVS050N). The board part (TPS3808G01) keeps +0.67 V. The model neglects load current (the safe direction) and uses the BZX84-C5V1 zener rows, not the stored BZT52C5V1S, whose rdif is not read. The real clamp at the surge current is what TC-217 must measure; it has not been run.

**Open points found in the datasheet:**
- H5VHD3BC has VRWM 5 V max. USB VBUS can reach 5.5 V (the project's worst case; the USB specification could not be read here). The datasheet gives no leakage figure above 5 V. The stored PESD5V0S1BA also has a 5 V working voltage, so this is not new, but it is not covered by either datasheet.
- The H5VHD3BC has no clamp value at 1 A in the datasheet (only 14 V at 20 A and 16 V at 25 A), so its low-current behaviour is unknown.

**H5VHD3BC leakage at VBUS up to 5.5 V (read 2026-12-22, `sourcing/snapshots/evidence/tvs-datasheets-2026-12-21/`).** The datasheet gives VRWM 5 V max, IR 0.2 uA max at VR = 5 V and 25 degC only, VBR 6 V min (IR = 1 mA) and CJ 100 pF max. It gives no leakage above 5 V and no value at 85 degC. USB VBUS can reach 5.5 V, so the leakage at that voltage is not stated. The breakdown minimum of 6 V gives 0.5 V of headroom above 5.5 V, but this is not a leakage figure. The curves page (read 2026-12-22, Fig. 1 to 4) has no leakage-against-voltage curve, so the leakage at 5.5 V is still not stated. Fig. 4 gives the typical clamp: about 11 V at 20 A and 15 V at 25 A, below the table maxima (14 V and 16 V). The VDD_U1 model (`hw/kicad/sim/vdd_u1_clamp.py`) now gives VDD_U1 = 6.22 V at 15 V and 6.33 V at 16 V: margin +0.28 V and +0.17 V to the TPS3808E 6.5 V absolute maximum. Open: a leakage figure at 5.5 V, or a bench check (TC-217 and the VBUS leakage test).

### 3b. WS2812B-2020 LEDs (D1 and others): lead datasheets read, 2026-12-22

The BOM part is WS2812B-2020-V6, LCSC C52917434, JLCPCB Extended. Datasheets saved in `sourcing/snapshots/evidence/led-ws2812-leads-2026-12-22/`.

| Lead | LCSC | Pinout | Operating temperature | VDD | Current | JLCPCB class | Verdict |
|---|---|---|---|---|---|---|---|
| Worldsemi WS2812C-2020-V1 | C2976072 | Same as BOM: DO, GND, DI, VDD (pins 1 to 4) | **-25 to +85 C** (BOM -40 to +85) | 3.7 to 5.3 V (BOM 3.3 to 5.3) | 5 mA per channel (datasheet feature); 12 mA typical for the BOM part | Extended (no fee change) | **Candidate.** Timing windows and reset match the BOM part. Blocked if the product must run at -40 C (hw.md line 329 brackets -40 C). Brightness at 5 mA to check against SYS-001. |
| Xinglight XL-2020RGBC-SK6812B | C5349956 | **Not the same:** 6 pins (DO, NC, GND, DI2, DI, VDD) | -40 to +85 C | 3.5 to 5.5 V | not stated in the read text | Extended | Not a drop-in. A footprint change is needed. SK6812 protocol, not checked against the WS2812 timing. |
| OPSCO SK6812-EC20 | C2909058 | **Not the same:** VDD on pin 1, DIN on pin 4 | not read | not read | 12 mA version | Extended | Not a drop-in. Pin order differs. |

Notes:
- The WS2812C-2020-V1 pinout, timing windows (T0H 220 to 380 ns; T1H, T0L, T1L 580 ns to 1 us; reset above 280 us), VIH (2.7 V minimum) and VIL (0.7 V maximum) match the BOM part's evidence file within the values read.
- All three leads are Extended, as the BOM part is, so the lead carries no fee change.
- The 2026-12-22 search was not exhaustive for WS2812-type 2020 parts. Other vendors and the Basic class were not searched.
- The owner decides. Recommended: keep the BOM part and ask whether the product must run at -40 C. If it does not, WS2812C-2020-V1 is the lead to take to a brightness check and a datasheet-to-board timing check.

### 3c. R22 Kelvin lead: Vishay WSKW0612 (2026-12-22)

The R22 line (RLM12FTCMR005, TA-I, 2-terminal) is the owner's choice of 2026-12-21 and is checked here only for the Kelvin question. Evidence: `sourcing/snapshots/evidence/wsk0612-kelvin-lead-2026-12-22/`.

- **Lead:** Vishay WSKW0612, 0612 body, 4-terminal Kelvin (E1, E2 voltage sense; I1, I2 current), 5 mOhm, 1 % tolerance, 1.0 W at 70 C. Confirmed in the current datasheet, Vishay doc 30332, rev 04-Apr-2024 (range 0.5 to 5 mOhm; ordering code 5L000). A 2016 revision (doc 48122) lists only 1 to 3 mOhm and is superseded.
- **TCR:** component TCR +-75 ppm/C for 3 to 5 mOhm (-55 to 150 C); element TCR under 20 ppm/C. The board's RLM12 TCR is 0.3 % over 60 K (`hw/evidence/parts/rlm12.yaml`); the two figures use different test conditions and are not compared directly.
- **Predecessor:** WSK0612 (end of life Feb 2021, replaced by WSKW0612), LCSC copy saved; same 0612 family and pad table.
- **Footprint:** a different land. The 2024 datasheet's pad table gives b = 3.43 mm and c = 0.762 mm, against the board's `R_1206_Kelvin` land of 4.05 x 1.75 mm overall (`hw/kicad/gen/custom_fp.py`). Mapping the datasheet pad drawing to the board land is still needed. A footprint change is needed in any case.
- **Stock and class:** no LCSC C-number for the 5 mOhm WSKW0612 was found (LCSC WSK06125L000FEA is discontinued, stock 0). LCSC WSKW06121L000FEA (1 mOhm, C1517439) shows stock 70. A DigiKey listing of WSKW06125L000FEA appears in a search result only; not fetched.
- **Effect on the HW-017 drop:** none. 5.14 mOhm at 1.72 A is about 8.8 mV, against the 100 mV limit.
- **Not run:** the Kelvin-sense accuracy analysis, the pad-to-land mapping, and the power derating at the board's operating temperature.
- **Owner:** the Kelvin decision (HW-017, plan 11 C5) stays with the owner. Options: keep RLM12 (2-terminal, check the sense trace layout in section 3a), or change to WSKW0612 with a new footprint, a new AVL record and a new ADR, because the shunt is a significant part change (no existing ADR covers R22; ADR-0016 is about the high-current step gate).

### 3d. TVS2 second-source leads (2026-12-22)

Search for a bidirectional 3.3 V, low-capacitance SOD-323 ESD diode with +-30 kV. Evidence checked: LCSC and JLCPCB product pages and the datasheets where the page gave a link. The MCC datasheet is saved in `sourcing/snapshots/evidence/esd-diode-leads-2026-12-22/`.

| Lead | Capacitance (source) | Clamp and rating | Verdict |
|---|---|---|---|
| MCC ESDSLC3V3D3B-TP, LCSC C779170 | **0.8 pF typ, 1.5 pF max** (datasheet, VR 0 V, 1 MHz); VRWM 3.3 V, VBR min 4 V at 1 mA, IR 0.1 uA max | VC 8 V at IPP 1 A (table); IPP 20 A and PPK 350 W (8/20 us); IEC 61000-4-2 contact +-30 kV (air not in the table) | **Only lead that meets the capacitance.** Blocked: LCSC stock 0 (JLCPCB assembly needs the LCSC part). Directionality: not stated in the datasheet text read. Bidirectional: the current MCC datasheet (rev 3-6-12012020, `esd-diode-leads-2026-12-22/`, page 1 "Internal Structure") shows a two-pin, four-diode bidirectional clamp. The word "bidirectional" is not printed; MCC's product table and the Arrow and DigiKey listings say bidirectional. A unidirectional part would not protect the negative swing of the button line, so this must be confirmed. DigiKey lists stock (search snippet only), which does not help JLCPCB assembly. JLCPCB class not confirmed (the page's data could not be tied to the part). |
| UMW ESD3B3CM, LCSC C20417173 | 38 pF (JLCPCB listing) | 500 W | Excluded by capacitance. |
| Microdiode ESD3B3CM, LCSC C2858515 | 30 pF (JLCPCB listing) | 500 W | Excluded by capacitance. |
| Nexperia PESD3V3L1BA (stored in 2026-12-16 report) | 101 pF typ (repo analysis, `analysis-tvs2-and-link-2026-12-21.md`) | 8 V at 1 A | Excluded; was the replaced part (D6). |
| MCC ESDLC3V3D3B-TP (no S), DigiKey 2512798 | not checked | **36 V clamp, 28 A** (search snippet) | Excluded: a different part from the S variant, with a much higher clamp. Do not substitute. |
| MCC ESD3V3D3B (MCC product page) | not read: the capacitance column on the product page is unclear | 30 A IPP | Not checked further: no LCSC number found. |
| DOESHARE ESD3B3CM | not read: its datasheet electrical table did not extract | +-30 kV | Not checked further: no LCSC listing found. |

**What is needed (owner):** the TVS2 decision (journal D6; the owner chose H5VHD3BC in chat on 2026-12-23, and the board still carries H3V3SD3B until that change is made) now has a second option: ESDSLC3V3D3B-TP if LCSC restocks it and the owner accepts the unconfirmed directionality. The alternative is to keep H3V3SD3B (1.0 pF typ, 1.5 pF max, 9.5 V at 1 A, 19 V at 20 A, bidirectional per its datasheet). Either way, the pin's own limit is still open (section 3a).

## 4. Not run, not verified

- No datasheet of any candidate was read in full. No pinout, footprint, electrical or thermal check was done.
- JLCPCB class was read on 2026-12-22 for C93947, C105872, C114762, C2827646 and C601096 (all Extended, `expand`; the Promotional flag `preferredComponentFlag` was undefined on the pages, so Promotional Extended is not ruled out). The other candidates' classes are not read. The class of each candidate must be read before it replaces a Basic part (plan 31 and `jlcpcb-fees-2026-12-20.md`).
- No candidate was checked live at a shop, except LCSC stock figures quoted in the search text, with their dates.
- Lines touching an analysed value need the analysis again: C3, C6 (DC bias), U7 (ILIM), SW1 (coupon, ADR-0026), R22 (Kelvin).

## 5. For the owner

1. Approve datasheet checks for the leads marked B. The eight lines in section 3 each need a decision or a new search, except U9 and J1, which are accepted as single-source for now.
2. U7: keep TPS2553. The TPS25221 check of 2026-12-22 gives no drop-in at 16.2 kOhm and leaves the high limit at 34 kOhm unresolved (`analysis-u7-tps25221-ilim-2026-12-22.md`). Owner: accept single source for U7, or commission a TI clarification and a bench measurement.
3. C5 and C2: approve the DC-bias analysis of the leads in section 2a (Kyocera AVX for C5 and C2, Taiyo Yuden or Murata for C2). The Murata 2.2 uF candidate from the first list is end-of-life and rejected.
4. TVS1 (H5VHD3BC, on the board): confirm the part; the ADR-0021, ADR-0024 and ADR-0025 texts still name PESD5V0S1BA. Section 3a shows the TPS3808E margin falls to +0.17 V with the 16 V clamp; decide before the TPS3808E change, and run TC-217. The datasheets do not favour a fallback to PESD5V0S1BA on clamp grounds (see the correction in section 3a); the fallback would cost USD 3.07 per order (Extended) and is rated only to 12 A.
5. TVS2: the owner chose H5VHD3BC in chat on 2026-12-23 (journal D6). The board still carries H3V3SD3B until the change is made. Section 3a: neither TVS2 part keeps the pin below 3.6 V, so the pin's own limits are the open point.
6. U9 and J1: accepted as single-source for now (owner, 2026-12-21). No further search.
7. Plan 26 section 1 applies: each change to a record needs your decision. Nothing in `sourcing/avl/` was changed.
8. WS2812B-2020 LEDs: must the product run at -40 C? If yes, keep the BOM part (no lead qualifies; section 3b). If no, WS2812C-2020-V1 (C2976072) goes to a brightness check. Owner decision.

## Requirements
- [HW-008](../../site/reference/requirements/hardware.md#hw-008-shop-manufacturability) Shop manufacturability
- [SYS-022](../../site/reference/requirements/system.md#sys-022-orderable-from-a-prototype-shop) Orderable from a prototype shop
