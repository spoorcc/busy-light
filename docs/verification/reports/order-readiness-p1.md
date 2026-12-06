# Order readiness of the P1 board: register of gates, 2026-11-29

- **Date:** 2026-11-29. **Author:** assistant. **Status:** Draft result for the owner.
- **Asked by:** owner request of 2026-11-29 ("order ready, all parts picked, all required docs and files generated, everything reviewed, verified, simulated"); plan 10.
- **Subject:** the stored round 58.5 mm board `hw/kicad/spike-gate/board-p1/` (36 LEDs, ADR-0027) with the sourcing change of 2026-11-29, and its order package.
- **Answer:** **The board is not order ready.** Three of four independent reviews answer NO-GO (RV-021). Everything that a script, a live page read or a review can check now was run; the rest needs an owner decision, a built unit, or the owner's account on the JLCPCB order page. Nothing here says the product is compliant with any regulation, and no number below was measured on hardware.

## 1. What was run in this session, and the result
| Check | Result | Notes |
|---|---|---|
| Order package, `scripts/fab_p1.sh` on the changed board (KiCad 10.0.8 container, KiKit 1.8.1) | **all gates passed** | strict ERC 0 findings; strict DRC only the tolerated findings of DEV-004 (4 courtyard pairs, 1 hook-area item); `pcb_fabcheck` PASS (0 vias in a pad, ring 0.15 mm minimum); power check (VBUS 11.0 mV, +5V 19.0 mV, +3V3 23.4 mV); 22 of 22 placement rules; panel 58.50 x 72.46 mm; 134 assembled references equal in BOM and CPL; bottom paste empty; `lcsc_numbers` PASS |
| Same package before the part swap | all gates passed | baseline of this session |
| Root `pytest` (scripts, hw/sim, mech/analysis) | **374 passed** | 344 before this session plus 29 sourcing tests and 1 CI test |
| spike-gate suite in the KiCad container (`GATE_NET=tests/data/gate.net`) | **672 passed, 1 skipped** (`FREEROUTING_JAR` not set), exit 0, 3 min 46 s | first run 3 failed, 669 passed (stale expectations of the part swap: the old R21 MPN, two comparisons with the old netlist data); fixed, then this full re-run |
| `ruff check`, `ruff format --check`, `mypy scripts`, `reuse lint`, `check_traceability.py` (286 items), `check_docs_style.py` | pass | |
| Mechanical CI script (`scripts/ci_mech.sh`, FreeCAD 1.1.4 AppImage by the CI sha256) | exit 0, "PASS (analysis only)" | it checks the **53 mm** housing generators; it says nothing about the 58.5 mm board |
| Simulations | `hw/sim/scripts` 57 passed (worst-case, DC bias, surge with ngspice, regulator heat, bulk capacitance) | the ngspice power-up scenarios of `hw/kicad/spike-gate/sim/powerup.cir` model the TPS3840 constants, not the stored TPS3808 (U5); not re-run |
| Live sourcing (`scripts/sourcing_check.py`, 38 numbers, lcsc.com and jlcpcb.com) | 4 blocking lines before, **1 after** (U5) | `sourcing-check-2026-11-29.md` |
| Independent reviews (RV-021) | gate NO-GO, schematic conditional GO, manufacturing NO-GO, layout NO-GO | 18 + 18 + 12 + 16 findings |
| GitHub, `main` at `34acb4a` | `ci` success; `fab-release` jobs `test` and `build` success, `publish` **failed** | `gh release upload` got HTTP 400 for the empty file `kikit_fab_warnings.txt`; fixed in `scripts/fab_p1.sh` (test first), **not yet confirmed by a CI run** of the fix |

## 2. Parts (order step O2)
37 assembled BOM lines, 12 basic and 26 extended types (plan 08 R6 assumed about 12). Every line has an MPN and an LCSC number, and every MPN equals the title of its shop page. Replaced on 2026-11-29 because they could not be bought (owner answers): LED to WS2812B-2020-V6, R21 to AC0603FR-07887KL, SW1 to TS5215A 160gf. **U5 TPS3808G01DBVR has JLCPCB stock 1 (need 2)**; the Q1 variant is not usable (reset delay up to 18 % longer, breaks the HW-010 window). Parts about USD 30.56 for 2 boards at the LCSC ladder; **PCB price, assembly fee, the extended-part fee (26 types), shipping and tax were not read**, so the EUR 100 limit is not checked. No live second source was searched for the LED, SW1, R21, R26, R_ILIM3 or the TUSB321.

## 3. Register of gates
State: **Closed** (evidence in this register), **Owner** (the owner decides or approves), **Bench** (needs a built unit), **Order page** (needs the owner's JLCPCB account), **Code** (work the assistant can do after the owner decides).

| # | Gate | State | Evidence or what is missing |
|---|---|---|---|
| 1 | Order package builds with every gate | Closed | section 1 |
| 2 | Every BOM line has MPN and LCSC number | Closed | `bom_full.csv`, `fab_check` `lcsc_numbers` PASS |
| 3 | Every BOM line can be bought today | **Owner** (U5) | stock 1 of 2; order-day check or hand-fit waiver in `scripts/fab_owner_waivers.txt` (owner only) |
| 4 | Datasheet evidence of the chosen parts | Partly | 473 ids (claims and pins) in 30 files; 349 claims and 85 pins unverified, 39 claims without source; no `verified` claim; the datasheet folder is not in this environment, so the hash and quote-on-page checks did not run |
| 5 | Independent review of the final gate text (order condition of 2026-11-29) | Closed, **NO-GO** | RV-021 findings G1 to G18 |
| 6 | Gate findings G1, G2, G6 to G9, G14 | **Owner** | HW-010 is Approved; the fixes change its text or the stored board |
| 7 | Bench test of the gate (TC-210, with the steps of the draft procedure) | **Bench** | `p1-bring-up-procedure.md` section 4 (Draft); not run |
| 8 | Yageo RT drift deviation record for R_ILIM1 and R_ILIM2 | **Owner** | step 1 497.9 to 623.9 mA and step 3 1365.6 to 1578.9 mA at guaranteed drift (RV-021 G6) |
| 9 | DEV-008 (open), DEV-004 (open, antenna keep-out) | **Owner** | `docs/standards/deviations.md` |
| 10 | Antenna range test (SYS-038, HW-005, DEV-004) | **Bench** | end LEDs 2.4 to 2.95 mm from the strip; estimated loss 2 to 6 dB (a reviewer's estimate, not a calculation) |
| 11 | Layout findings L1, L3 to L5, L7, L8 (3V3 trunk 0.61 mm from the strip and no decoupling at the module, single +5V via at U7, test points for VBUS_IC and ILIM, stackup, gate bypass) | **Owner** | board revision (plan 08 revision 8); not started |
| 12 | LED current basis (gate d) and the 5.3 V maximum rating of the V6 LED (nothing limits +5V, a USB-C source may give 5.5 V) | **Owner** | V6: 12 mA per channel is 1.30 A for 36 LEDs at full white |
| 13 | Reflow: Economic line 255 +-5 degC, V6 datasheet peak 245 degC, moisture level 5a | **Owner** | RV-021 M4; Standard PCBA is impossible with this panel (minimum 70 x 70 mm) |
| 14 | JLCPCB Economic rules, DFM viewer, CPL rotation preview (U9 origin 2.7 mm off the body centre), finish (HASL or ENIG), price | **Order page** | steps O1 to O6 of the procedure; not run |
| 15 | ADR-0020 (fabrication rules, stackup) | **Owner** | Proposed; the board file has no stackup block |
| 16 | Housing for the 58.5 mm board | **Owner**, then Code | `mech/analysis/housing_params.py` still has D_OUT 53 and D_PCB 46; hook and post azimuths open; USB window, antenna wall and light-wall feet to re-derive (RV-021 L9). **Not started** |
| 17 | Centre button: ADR-0026 (Proposed), plan 09 gates; SW1 is a placeholder | **Owner** | SW1 is the TS5215A placeholder at 13 mm, not at the centre |
| 18 | Firmware | Not started | the V6 data timing differs from the 5050 part (T0H 220 to 380 ns, T1L at least 580 ns); no LED driver exists; the gate logic is not in the image; nothing was flashed |
| 19 | Thermal (TC-213), surge on plug-in (ADR-0021), ESD, EMC | **Bench** | not run |
| 20 | Regulatory (CRA, RED, LVD, EMCD, RoHS) | Open | applicability and a draft compliance matrix exist; no test evidence; nothing is claimed |
| 21 | Release baseline: signed tag and `docs/verification/releases/<version>.md` | **Owner** | no tag exists; `docs/verification/releases/` is empty; the order package is published from a tagged release only (O0) |
| 22 | Requirement texts for the board | Closed for HW-001, HW-005, SYS-001, SYS-028, SYS-032 (owner, 2026-11-29); **Owner** for SYS-047 (Draft), NEED-014 (Draft), and the HW-010 text changes of gate row 6 | `docs/journal/2026-11-29-owner-decisions-requirement-texts.md` |

## 4. Owner decisions of 2026-11-29 and what is still open
The owner answered eleven questions in the working session (`docs/journal/2026-11-29-owner-decisions-order-readiness.md`; recorded by the assistant):
- **Revise the board** (plan 08 revision 8) before any order: redundant R1 pull-up, U8 and C6 next to the module with 100 nF at the module pin and 3V3 copper at least 3 mm from the antenna strip, two vias or more at the U7 output, test points for VBUS_IC, ILIM and a second GND, a stackup statement, plus 100 nF at U2, U3, U4 and U10, U6 within about 3 to 4 mm of J1, Kelvin pads on R22; SW1 changes to the Omron B3U-1000P footprint (ADR-0026 accepted for its working direction); hook and post azimuths stay 30, 150 and 270 degrees.
- **Accepted for the prototype:** the 5.3 V LED rating without a clamp (RISK-056), the 255 degC reflow against the 245 degC LED peak (RISK-056). **Document and measure**, no design-out: the TMUX supply-pin faults (RISK-055, G1).
- **Order choices:** ENIG, JLCPCB fits J1, U5 stock check on the order day.
- **Records to write for the owner to approve:** a DEV record for the Yageo RT drift (G6), a new ADR superseding ADR-0020 (as-built rules, layer use, stackup), HW-010 amendment texts (supply-pin faults, ILIM shorts, step 1 against the advertisement, table refresh, redundant R1 pull-up).

Still open: plan 08 revision 8 itself (EGM: plan, goldfish review, owner approval before any code), the antenna range test and DEV-004 after the revised board exists, DEV-008, the extended-part fee and the total price on the order page, the release tag, the housing for 58.5 mm (plan 05 revision). **The gate rows 6, 11 and 12 above stay open until the revised board passes; gate row 17 is decided in direction (ADR-0026) but not built.** The assistant has not started the revision.

## 5. Final runs
After the last code change (`scripts/fab_p1.sh` CI fix): `fab_p1.sh` exit 0 "all gates passed" (20 files, none empty); spike-gate suite 672 passed, 1 skipped; root `pytest` 374 passed; `ruff`, `mypy`, `reuse lint`, traceability (288 items) and docs style pass. The skipped test needs the Freerouting jar and tests the router wrapper, not the stored board.

## 6. How to repeat this
1. `python3 scripts/sourcing_check.py --bom <package>/bom_full.csv --boards 2` (network; cache with `--pages-dir`).
2. `scripts/fab_p1.sh hw/kicad/spike-gate/board-p1/busy_light_spike.kicad_pcb <empty dir>` in the KiCad container (`hw/kicad/spike-gate/run_in_kicad.sh`; KiKit from `scripts/requirements-fab.txt`).
3. Root `pytest`; the spike-gate suite in the container with `GATE_NET=tests/data/gate.net`.

## 7. Status after revision 8 (2026-12-06)
Rows 11, 12 and 17 changed: the stored board is revision 8 (133 parts, no hardware gate); SW1 is the Omron B3U-1000P at the centre (no longer the TS5215A placeholder);
R_ILIM1 is 16.2 kohm 0.1 % with LCSC C728583 (Extended; stock and price **not read**). The order package of this board was not built on this host (no KiKit); the CI job `fab-release` builds it.
Still open: the stock and price check of R_ILIM1 and SW1, goldfish review of the changed gate text, bench tests TC-210 and TC-219, regulatory items R1 and R2, housing fit, antenna range test, JLCPCB DFM check. The board is not an order candidate.
