# Review Record RV-021

- **Subject:** the stored round 58.5 mm P1 board (`hw/kicad/spike-gate/board-p1/`, commit `34acb4a` plus the sourcing change of 2026-11-29) and its order package, before an order (plan 10; order steps O0 to O8 of plan 08 section 6; HW-008, HW-009, HW-010, HW-015, HW-016, HW-017).
- **Type:** Design (hardware): gate safety, schematic, manufacturing and supply chain, layout, EMC and RF.
- **Date:** 2026-11-29. **Reviewer(s):** four stateless goldfish subagents (EGM, skill `egm-review`), one lens each, no conversation context. They were given the paths of the artefacts and a lens, not an explanation. Raw reports, unedited model output: `docs/reviews/RV-021-reports/` (gate-safety, schematic, manufacturing, layout-emc-rf); the findings and their evidence are in the tables below.
- **Independent?** Independent of the author's context, **not** independent of the model family: no human reviewer took part. The owner has not read this record.
- **What the reviewers ran:** netlist and schematic comparison (0 differences between schematic, netlist and board pads), datasheet reads of TI parts with `curl` and `pdftotext`, their own re-derivation of the ILIM steps and the hold-off, pcbnew in the KiCad container for the layout measurements, live reads of the LCSC and JLCPCB pages. **Not run by anyone:** bench test, SPICE of the faults, JLCPCB order page and DFM viewer, range test, thermal test, housing fit.

## Verdicts
| Lens | Critical | High | Medium | Low | Verdict of the reviewer |
|---|---|---|---|---|---|
| Gate safety (HW-010) | 0 | 4 | 10 | 4 | **NO-GO** for ordering with this gate |
| Schematic | 0 | 2 | 9 | 7 | GO for fabrication as a prototype, conditional on the owner accepting the two High items in writing |
| Manufacturing and supply | 2 | 5 | 2+ | few | **NO-GO** for uploading the package |
| Layout, EMC, RF | 0 | 2 | 7 | 6 | **NO-GO** for fabricating this layout |

Dispositions: **Closed** = changed in this session with a test; **Owner** = needs an owner decision (a requirement, ADR or board change; the assistant approves none of them); **Bench** = only a measurement closes it, none was possible here; **Known** = already recorded (DEV, ADR, RISK) and unchanged.

## Findings: gate safety (lens 1)
| # | Sev. | Finding | Disposition |
|---|---|---|---|
| G1 | High | A short of C24/C25 or DZ14/DZ15 holds a TMUX1101 VDD at 0 V; its D pin then clamps through R_ILIM2/3 and adds about 7 uA to the 21 uA at step 1 (+33 %): step 1 reaches about 740 to 820 mA with one fault, 1.0 to 1.19 A with both. 0.22 uA already exceeds 623 mA. HW-010 says a fault gives the lowest step; `analysis-supply-pin-surge.md` item 4 still says "fails safe". The 1 V ILIM voltage is an assumption | Owner (design out, or write it into HW-010 as not covered) and Bench (step 1 with a DZ14 or C24 short) |
| G2 | High | An open R1 (pull-up of TUSB321 OUT1_N to VBUS_IC) leaves the U2 input floating, so CC_OK_1A5 is undefined with a default source; not in the fault list, TC-210 or the gate test | Owner (a redundant pull-up is one resistor and a board change) |
| G3 | High | U5 releases at up to 4.400 V on VBUS_IC; the TUSB321 needs VDD of 4.5 V or more and VDD_U1 is about 4.30 to 4.35 V there; the datasheet gives no UVLO or output state below 4.5 V (the M4 hole) | Bench (TUSB321 OUT1 against VDD) |
| G4 | High | The TPS3808 gives no CT discharge time: a dip of 100 us to a few ms may only partly discharge CT; with 50 % left the minimum hold-off is 111 ms, below the 133 ms CC debounce. TC-210 step 7 covers only 10 to 100 ms dips | Bench |
| G5 | Med | A drop of the advertised current while attached has an unspecified response time; only the upward change is tested | Bench |
| G6 | Med | At the guaranteed drift of the Yageo RT parts step 1 is 497.9 to 623.9 mA and step 3 1365.6 to 1578.9 mA, outside HW-010 on both edges | Owner (the Yageo RT drift deviation record is an open order condition) |
| G7 | Med | The step 1 margin of 6.4 mA equals 0.22 uA (4.5 Mohm) of leakage on the ILIM node; no ILIM test point, no cleaning or coating rule | Owner |
| G8 | Med | ILIM network shorts and an open R_ILIM1 are outside the TPS2553 datasheet and outside the fault table | Owner (write into HW-010) |
| G9 | Med | Step 1 (up to 616.6 mA) can exceed a 500 mA default advertisement and step 3 (1564 mA) a 1.5 A one, by design; step 1 is not stated | Owner (text) |
| G10 | Med | HW-010 "one table" and TC-210 describe another board (TPS3840, six 100 nF, 27.4 k + 301, NOR gate, Q2/Q3); TC-210 step 2 ("never both on") tests a property ADR-0023 removed | Partly closed: the replacement bench steps for the stored gate are drafted in `docs/verification/p1-bring-up-procedure.md`; the HW-010 text and the owner-approved TC-210 procedure are **Owner** |
| G11 | Med | The hold-off margin to the CC debounce is 88.8 ms against the typical value only; the 68 nF spread is extrapolated | Bench |
| G12 | Med | C1 open gives a 12 to 28 ms hold-off (CT open default) with no expected state written; C1 short is not stated | Bench (in the procedure) |
| G13 | Med | Nothing in the field or in production sees a bad R_ILIM, switch or hold-off | Owner; the draft procedure makes a per-unit step 1 to 3 current measurement part of bring-up |
| G14 | Med | `test_gate_logic_full.py` is boolean; no R1, R26, R27, C1, C24/C25, DZ, R_ILIM or bridge cases | Owner (needs fault-effect assumptions that are G1 to G12) |
| G15 to G18 | Low | VDD lag of 100 us of the TMUX1101; no evidence file for BZT52C5V1S (only BZX84C5V1); uncovered single faults scattered; 623 mA described for a 1 % resistor | Known / Owner (text) |

## Findings: schematic (lens 2)
Checked and found consistent: 144 parts, 91 nets, board pads equal netlist (0 differences), pin tables of TUSB321, TPS2553, TLV757P, TMUX1101, TPS3808, SN74LVC1G04/08/11, SN74AHCT1G125 and the V6 LED against their datasheets, GPIO map equal plan 07, strapping pins, EN RC, USB on GPIO18/19, no 5 V node at an ESP32 pin, the three ILIM steps (504.2 to 616.6, 934.9 to 1091.7, 1379.1 to 1564.3 mA, equal HW-010). Not opened: Espressif (proxy 403), ST, Nexperia, GCT, Samsung.
| # | Sev. | Finding | Disposition |
|---|---|---|---|
| S1 | High | The LED VDD maximum rating is 5.3 V (V6); nothing limits +5V and a USB-C source may give 5.5 V (HW-014 tests at 5.5 V) | Owner (accept in writing, or limit the rail) |
| S2 | High | Hot-plug surge: the TVS1 clamp is 10 to 14 V; U8 (6.0 V abs max), U11 (7 V) and the LEDs sit outside the R + zener protection. The owner's "measure first" choice (ADR-0021) | Known (ADR-0021); Bench |
| S3 | Med | No 100 nF on 3V3 at U2, U3, U4, U10 or the module; C6 (10 uF) is the only capacitor on the rail (equals L8 of the layout review) | Owner (board change) |
| S4 | Med | Button TVS2 at the GPIO pin clamps at 8 V; the module datasheet gives no GPIO abs max | Owner |
| S5 | Med | The U5 release (up to 4.399 V) is below the TUSB321 minimum VDD of 4.5 V (equals G3) | Bench |
| S6 | Med | TUSB321 is rated 0 to 70 degC only and one supplier listing marks it not recommended for new designs | Known (HW-010 criterion on the 70 degC record) |
| S7 | Med | Step 3 (up to 1564 mA) is above the TPS2553 recommended 1.2 A continuous (TJ 125 degC) | Bench (TC-213) |
| S8 | Med | Wi-Fi TX peak 350 mA in the 3V3 LDO (RthJA 231 K/W); only a firmware average of 70 mA protects it and it is not a requirement | Owner (requirement) |
| S9 | Med | `ws2812b.yaml` described the 5050 part; V6 limits differ (VIH 0.55 VDD, T0H 220 to 380 ns) | **Closed**: `ws2812b-2020-v6.yaml` added, the old file no longer lists the references |
| S10 | Med | TC-210 needs nodes without a test point: VBUS_IC, ILIM, HOLD_OK, ILIM_STEPn_EN, CC lines, LED_BUF, a second GND | Owner (board change; the draft procedure names the pads that can be probed today) |
| S11 | Med | The CC ESD clamp (10 to 14 V) is above the CC pin abs max (6 V); no IEC test case | Owner |
| S12 to S18 | Low | Back-feed accepted; step 1 up to 617 mA against a 500 mA default; TVS1 stand-off 5.0 V against 5.5 V sources; R1 100 k against the datasheet 200 k typ.; GPIO1/GPIO4 floating; LED body 2.2 x 2.0 mm against the 2.0 x 2.0 footprint, CPL rotation, MSL 5a; thin stock and evidence | Known / Owner |

## Findings: manufacturing and supply (lens 3)
| # | Sev. | Finding | Disposition |
|---|---|---|---|
| M1 | Critical | The LED C965555 is discontinued with 0 stock (LCSC `stop_product`; JLCPCB "no longer manufactured"). WS2812E-2020 (C42417603) is not a drop-in (other pin order, 65 degC) | **Closed**: owner chose WS2812B-2020-V6 (C52917434), same pad pattern, no re-route (`sourcing-check-2026-11-29.md`) |
| M2 | Critical | U5 is a must-place safety part with JLCPCB stock 1 (need 2); `fab_owner_waivers.txt` says no waiver | Owner: the owner chose to re-check the stock on the order day; the order stays blocked until stock is 2 or more or the owner adds a hand-fit waiver |
| M3 | High | R21 and SW1 had 0 stock; `fab_check` checks numbers, not stock or life cycle | **Closed**: owner chose AC0603FR-07887KL (C228084) and TS5215A (C412369); `scripts/sourcing_check.py` checks MPN, life cycle and stock and is a step of the order procedure |
| M4 | High | Economic PCBA reflow is fixed at 255 +-5 degC; the V6 datasheet gives a peak of 245 degC and MSL 5a (24 h floor life). ESP32-C3-MINI-1 and BZT52C5V1S are MSL 3 | Owner (accept the risk for a prototype, or ask JLCPCB; Standard PCBA is impossible with this panel, finding M9) |
| M5 | High | KiKit applied no CPL rotation correction (CPL angle equals the footprint angle in all 134 rows); community tables list offsets for SOT-23-5/6, SOT-353, SOT-363 and the LED footprint | Owner: step O4 (polarity check in the JLCPCB preview for U2/U10, U6, U1, U9, DZ1/14/15 and the LEDs) |
| M6 | High | U9 ESP32-C3-MINI-1 has its footprint origin 2.7 mm off the body centre and that origin is the CPL point | Owner: step O4 |
| M7 | High | No live second source for the LED, SW1, R21, R26 (910 k), R_ILIM3 (54.9 k 0.1 %) or the TUSB321 | Owner |
| M8 | Med | 25 of 37 BOM types are extended, not "about 12" (plan 08 R6); C1591 (36 pieces) is extended but `sourcing.py` calls it basic | Owner (the extended-part fee was not read); the count is 26 after the swaps |
| M9 | Med | Mouse-bite tabs 3.0 mm against JLCPCB 4 to 5 mm; Standard PCBA impossible for 58.5 x 72.46 mm (minimum 70 x 70); all 223 vias at the 0.15 mm absolute minimum ring; silkscreen text 0.8 mm against 1.0 mm minimum, 428 silk lines 0.12 mm; ENIG better for the 0.4 mm pitch X2QFN | Owner (DFM viewer, O3; HASL against ENIG, O5) |
| M10 | Info | No critical footprint mismatch found: WS2812B-2020 pads, X2QFN-12 against TI RWB0012A, J1 against the GCT drawing; every LCSC number matches its MPN on both sites; 134 BOM designators equal 134 CPL rows; Gerber origin equals CPL origin | none |

## Findings: layout, EMC, RF (lens 4)
| # | Sev. | Finding | Disposition |
|---|---|---|---|
| L1 | High | The +3V3 trunk of the module is 23.4 mm of 0.225 to 0.3 mm track (about 41 mohm); a 13.0 mm stretch runs 0.61 mm from the antenna strip; C6 is 14.3 mm from U9 pin 3; no 3V3 capacitor at the module. None of the 22 placement rules covers it | Owner (board change: U8/C6 near the module, trunk at least 0.5 mm, 3V3 copper at least 3 mm from the strip) |
| L2 | High | End LEDs D16/D17 are 2.4 to 2.95 mm from the antenna strip; 4 LEDs within 8 mm, 6 within 15 mm; GND copper starts 0.02 mm from the strip. Estimated range loss 2 to 6 dB (estimate) | Known (DEV-004, HW-005); Bench (range test SYS-038) |
| L3 | Med | The whole +5V current passes one 0.6/0.3 mm via at the U7 OUT stub (62 A/mm2 at 1.577 A) | Owner (board change: 2 vias or more) |
| L4 | Med | USB ESD part U6 is 6.5 mm from J1, reached through 9.7 mm (D+) and 8.7 mm (D-) of track | Owner |
| L5 | Med | No test point on VBUS_IC and ILIM; one GND point; all 7 test points on the bottom under a 2 mm floor; R22 is not a Kelvin shunt | Owner (board change) |
| L6 | Med | Thermal margin not evidenced (U7 0.25 to 0.29 W, U8 0.17 to 0.43 W, closed housing +40 to 50 K at full white, an estimate); LED basis 12 mA per channel is 1.30 A, not the 480/540 mA of ADR-0027 | Bench (TC-213); Owner (LED current basis, gate d) |
| L7 | Med | No stackup in the file; ADR-0020 Proposed; In2 carries +5V plane plus 206 mm of tracks; B.Cu has no pour | Owner (accept ADR-0020; state the stackup at the order) |
| L8 | Med | U2, U3, U4, U10 have no local bypass (7.7 to 33.7 mm to C6); U11 is 4.2 mm from LED capacitors (equals S3) | Owner |
| L9 | Med | The housing generators (D_OUT 53, D_PCB 46, hook radius 23) do not describe this board; `PROFILE_R58` exists but is not used | Owner (plan 05 revision; hook and post azimuths are open owner items) |
| L10 to L15 | Low | D+ and D- are independent lines (38.0 and 34.3 mm, full speed only); LED links 22 and 27 mm; vias at 0 % margin to the minimum ring; 78 of 144 parts without designator (accepted); light-wall feet are not rule areas | Known / Owner |
| L16 | Info | Strip 4.6 x 13.2 mm free of copper on all four layers; VBUS path 0.6 mm, 0 vias, 11.0 mV; In1 one solid GND piece, 92 % of the disc | none |

## Resolution summary (what this session changed)
- **Closed:** M1 (LED), M3 (R21, SW1, and the stock check as a tool), S9 (evidence file). Evidence: `docs/verification/reports/sourcing-check-2026-11-29.md`.
- **Drafted, not approved:** bench and bring-up steps for G1 to G5, G10 to G13 in `docs/verification/p1-bring-up-procedure.md`.
- **Not changed, because the owner decides first (HW-010 and the board are Approved or stored):** G1, G2, G6 to G9, G14; S1, S3, S4, S8, S10, S11; L1, L3 to L5, L7 to L9. Together they are a **board revision** (plan 08 revision 8: redundant R1 pull-up, 3V3 decoupling and trunk, second U7 via, test points for VBUS_IC and ILIM and a second GND, stackup statement) plus text changes to HW-010.
- **Only a bench closes:** G3, G4, G5, G11, G12, S2, S5, S7, L2, L6.

## Outcome
**Rejected for ordering as it stands.** Three of four lenses answer NO-GO; the schematic lens answers a conditional GO. The two Critical manufacturing findings are closed (LED) or owned (U5). The board is not an order candidate until the owner decides the board revision list above (or accepts each item in writing), U5 can be bought, and the bench steps that do not need a built unit have no open question. No finding says the design cannot work; none was disproved by a measurement either.
