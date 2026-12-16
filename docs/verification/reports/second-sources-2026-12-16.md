# Second sources for the board BOM, 2026-12-16

- **Date:** 2026-12-16. **Author:** assistant. **Status:** Draft result for the owner. No part is changed by this report.
- **Asked by:** owner request of 2026-12-16 ("find second sources"). HW-008; `docs/standards/design-hw.md` section 5.
- **Method:** public search and product pages of Mouser Europe (`eu.mouser.com`), read in the owner's Chrome browser, one part number per page. Only public part numbers
  were sent. JLCPCB and LCSC figures for U9 come from `scripts/sourcing_check.py`; other JLCPCB facts are those of `sourcing-check-2026-12-12.md`.
- **Limits:** Mouser's bot protection refused access during the run; the reading stopped there and the lines not reached are marked **not read**. Equivalence of an
  alternate part is taken from the part number and the listing only. **No datasheet of an alternate was read**, so no alternate is approved. Stock is not a reservation.

## Classes
- **A:** the same MPN is in stock at a second distributor (Mouser).
- **B:** a candidate alternate part is in stock at Mouser; datasheet check and owner approval are needed.
- **C:** no second source found or checked.

## A: same MPN, second distributor
| Refs | MPN | Mouser stock |
|---|---|---|
| U9 | ESP32-C3-MINI-1-N4X (see the note below) | 4,125 (EUR 2.89, EUR 2.50 at 10) |
| U5 | TPS3808G01DBVR | 11,426 |
| U1 | TUSB321RWBR | 5,474 |
| U16 | TPD4E05U06DQAR | 496,291 |
| U10 | SN74LVC1G08DCKR | 141,094 |
| SW1 | B3U-1000P | 14,819 |
| J1 | USB4085-GF-A | 161,241 |
| C1 | GRM3195C1H683JA05D | 7,736 |
| C34 | CL05B102KB5NNNC | 113,391 |
| C7 | CL05A105KA5NQNC | 383,105 |
| C2 | CL10A475KO8NNNC | 797 |
| C5 | CL10A225KO8NNNC | 13,334 |

## B: candidate alternates
| Refs | BOM MPN (stock of that MPN at Mouser) | Candidate | Candidate stock |
|---|---|---|---|
| R1,R6,R8,R27,R28 | 0402WGF1003TCE (not looked up) | Yageo RC0402FR-07100KL | 14,487,311 |
| R9,R11,R16,R17,R23 | 0402WGF1002TCE (not looked up) | Yageo RC0402FR-0710KL | 15,111,471 |
| R12 | 0402WGF1001TCE (not looked up) | Yageo RC0402FR-071KL | 6,297,576 |
| R10 | 0402WGF3300TCE (not looked up) | Yageo RC0402FR-07330RL | 739,345 |
| R_SU1 | 0402WGF4700TCE (not looked up) | Yageo RC0402FR-07470RL | 1,624,410 |
| R24,R25 | 0402WGF1000TCE (not looked up) | Yageo RC0402FR-07100RL | 10,260,243 |
| C26,C33,C55,C56,C59 | CL05B104KO5NNNC (0) | Murata GRM155R71C104KA88D | 49,932 |
| C34 | (class A) | Murata GRM155R71H102KA01D | 547,009 |
| C7 | (class A) | Murata GRM155R61E105KA12D | 2,786,478 |
| C3 | CL21A106KAYNNNE (0; 619,690 on order) | Murata GRM21BR61E106KA73L | 7,513,134 |
| TVS1 | PESD5V0S1BA,115 (no stocked line) | Nexperia PESD5V0S1BA-QX (same maker, -Q variant) | 2,799 |
| DZ1 | BZT52C5V1S, LGE (not listed for LGE) | Taiwan Semiconductor BZT52C5V1S RRG | 3,934 |

C3 is a DC-bias analysed part (HW-014, HW-015, `hw/sim/scripts/dc_bias_caps.py`): an alternate needs that analysis again.

## C: no second source yet
| Refs | MPN | What was seen |
|---|---|---|
| D1 and the other LEDs | WS2812B-2020-V6 | not read (access refused at this search); no checked alternate from 2026-12-12 either |
| U7 | TPS2553DBVR | 0 in stock, 33,247 on order; the -1 variant behaves differently |
| U8 | TLV75733PDBVR | 0 in stock |
| U11 | SN74AHCT1G125DCKR | 0 in stock; other makers not checked |
| U2 | SN74LVC1G04DCKR | 0 in stock, 518,055 on order; the TI suffixes E4 (3,854) and G4 (4,942) are in stock, equivalence not checked |
| C8 and the other 100 nF 0603 | CL10B104KB8NNNC | 0 in stock; Murata GRM188R71H104KA93D has restricted availability |
| C6 | CL10A106KP8NNNC | 0 in stock; a DC-bias analysed part; no candidate checked |
| TVS2 | PESD3V3L1BA,115 | non-stocked |
| R21, R26, R_ILIM1 | AC0603FR-07887KL, ERJ2RKF9103X, RT0603BRD0716K2L | not read (no exact result row) |
| R22 | RLM12FTCMR005 | no exact result row; no match on 2026-12-12; the BOM evidence names Prosemi LMS12CF1P0R005 (C5121708), not rechecked |

C2 and C5 are in class A; their Murata candidates were not confirmed in stock.

## U9: the N4X
- Espressif module datasheet v2.3 (read 2026-12-16, sha256 `bf5e94014aaf13d09be3e03dac458c1406a8d79810730bf90c70755960f958c6`): N4 is NRND (chip revision v0.4), N4X is
  recommended (v1.1). The text differs from v2.2 only in the variant lists and editorial points: the pin table, dimensions and land pattern are unchanged.
- **JLCPCB C50390200 and LCSC: stock 0 on 2026-12-16.** A JLCPCB assembly order cannot be filled with the N4X from their stock today. Mouser has 4,125.
- Chip revision v1.1 needs specific ESP-IDF versions. The HAL of Zephyr v4.5.0 offers "Rev v1.1" as a minimum revision; that Zephyr boots on v1.1 is **not verified**.
  The compatibility advisory and the radio certificates for the N4X were **not read**.
