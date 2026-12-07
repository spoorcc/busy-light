# Live sourcing check of the revision 8 BOM, 2026-12-06

- **Date:** 2026-12-06. **Author:** assistant. **Status:** Draft result for the owner.
- **Asked by:** plan 11 S6 hand-off (`docs/journal/2026-12-06-handoff-s6-board-stored.md`), order step O2, HW-008. Successor of `sourcing-check-2026-11-29.md`.
- **Method:** `scripts/sourcing_check.py --bom bom_full.csv --boards 2` read the public part pages on `lcsc.com` and `jlcpcb.com` (network, 2026-12-06). The BOM is `bom_full.csv` of the CI order package of commit `233e9ff` (`fab-release` run 47650672315, artifact `p1-fab`; 34 lines).
- **Not claimed:** PCB price, assembly fee, extended-part fee, shipping and tax were not read. No stock number is a reservation. The Gerbers were not opened.

## 1. Result
**1 blocking line: U5** (C19653, TPS3808G01DBVR): JLCPCB stock 0 and LCSC stock 0, need 2. On 2026-11-29 JLCPCB showed 1. 0 warning lines. 12 basic and 22 extended part types.

New lines of revision 8, both **ok**: SW1 B3U-1000P (C231329, JLCPCB 52,562, LCSC 52,585) and R_ILIM1 RT0603BRD0716K2L (C728583, JLCPCB 1,048, LCSC 1,040).

Lowest stock of the other lines (JLCPCB / LCSC): R26 414 / 400, C1 2,138 / 2,135, U1 2,000 / 2,000, DZ1 1,710 / 1,700, R_ILIM1 1,048 / 1,040. U9 (ESP32-C3-MINI-1-N4, C2838502) has JLCPCB stock 17,719 and LCSC stock 0; the assembly service draws on JLCPCB stock, so the line passes.

## 2. Open for the owner
1. U5: wait for stock, hand-fit under a waiver line in `scripts/fab_owner_waivers.txt` (owner only), or choose another part. The Q1 variant (C130062) was refused on 2026-11-29 because its longer reset delay broke the HW-010 window. HW-010 is Superseded by HW-020 and HW-021 (plan 13), so this reason may no longer hold. Whether the window still matters for U5 as the supply-valid qualifier of HW-021 is **not assessed here**. It needs the owner and probably an ADR.
2. Re-run the tool on the order day. Read the extended-part fee and the total price on the order page (O6).

## 3. Tool output
Sourcing check of 2026-12-06 for 2 board(s): 1 blocking line(s), 0 warning line(s), 12 basic and 22 extended part types, parts about USD 25.83 at the LCSC price ladder (0 line(s) without a price).

| Refs | LCSC | BOM MPN | Page model | Class | Need | JLCPCB stock | LCSC stock | USD each | State |
|---|---|---|---|---|---|---|---|---|---|
| C1 | C3847777 | GRM3195C1H683JA05D | GRM3195C1H683JA05D | extended | 2 | 2138 | 2135 | 0.1525 | **ok** |
| C2 | C19666 | CL10A475KO8NNNC | CL10A475KO8NNNC | basic | 2 | 3552581 | 541850 | 0.0139 | **ok** |
| C3 | C15850 | CL21A106KAYNNNE | CL21A106KAYNNNE | basic | 2 | 9163413 | 1651480 | 0.0224 | **ok** |
| C5 | C23630 | CL10A225KO8NNNC | CL10A225KO8NNNC | basic | 2 | 2486863 | 362300 | 0.0083 | **ok** |
| C6 | C19702 | CL10A106KP8NNNC | CL10A106KP8NNNC | basic | 2 | 9791866 | 453220 | 0.0112 | **ok** |
| C7 | C52923 | CL05A105KA5NQNC | CL05A105KA5NQNC | basic | 2 | 9284479 | 252100 | 0.0057 | **ok** |
| C8,C9,C10,C11,C12,C13... | C1591 | CL10B104KB8NNNC | CL10B104KB8NNNC | extended | 72 | 2513085 | 1118500 | 0.0066 | **ok** |
| C26,C33,C55,C56,C59 | C1525 | CL05B104KO5NNNC | CL05B104KO5NNNC | basic | 10 | 44153353 | 12895700 | 0.0021 | **ok** |
| C34 | C14442 | CL05B102KB5NNNC | CL05B102KB5NNNC | extended | 2 | 1160646 | 1043200 | 0.0034 | **ok** |
| D1,D2,D3,D4,D5,D6,D7,... | C52917434 | WS2812B-2020-V6 | WS2812B-2020-V6 | extended | 72 | 888134 | 843190 | 0.0743 | **ok** |
| DZ1 | C545356 | BZT52C5V1S | BZT52C5V1S | extended | 2 | 1710 | 1700 | 0.0181 | **ok** |
| J1 | C7095263 | USB4085-GF-A | USB4085-GF-A | extended | 2 | 3212 | 919 | 1.4526 | **ok** |
| R1,R6,R8,R27,R28 | C25741 | 0402WGF1003TCE | 0402WGF1003TCE | basic | 10 | 12646121 | 4400600 | 0.0013 | **ok** |
| R9,R11,R16,R17,R23 | C25744 | 0402WGF1002TCE | 0402WGF1002TCE | basic | 10 | 25925739 | 3435900 | 0.001 | **ok** |
| R10 | C25104 | 0402WGF3300TCE | 0402WGF3300TCE | basic | 2 | 1644704 | 691600 | 0.0011 | **ok** |
| R12 | C11702 | 0402WGF1001TCE | 0402WGF1001TCE | basic | 2 | 25242308 | 12339900 | 0.001 | **ok** |
| R21 | C228084 | AC0603FR-07887KL | AC0603FR-07887KL | extended | 2 | 2387 | 2300 | 0.0027 | **ok** |
| R22 | C316225 | RLM12FTCMR005 | RLM12FTCMR005 | extended | 2 | 123372 | 123360 | 0.0444 | **ok** |
| R24,R25 | C25076 | 0402WGF1000TCE | 0402WGF1000TCE | basic | 4 | 8151573 | 3212800 | 0.0011 | **ok** |
| R26 | C409936 | ERJ2RKF9103X | ERJ2RKF9103X | extended | 2 | 414 | 400 | 0.0077 | **ok** |
| R_ILIM1 | C728583 | RT0603BRD0716K2L | RT0603BRD0716K2L | extended | 2 | 1048 | 1040 | 0.0423 | **ok** |
| R_SU1 | C25117 | 0402WGF4700TCE | 0402WGF4700TCE | basic | 2 | 2418139 | 959500 | 0.0009 | **ok** |
| SW1 | C231329 | B3U-1000P | B3U-1000P | extended | 2 | 52562 | 52585 | 0.1642 | **ok** |
| TVS1,TVS3,TVS4 | C19224 | PESD5V0S1BA,115 | PESD5V0S1BA,115 | extended | 6 | 46030 | 39470 | 0.0669 | **ok** |
| TVS2 | C51450 | PESD3V3L1BA,115 | PESD3V3L1BA,115 | extended | 2 | 23455 | 23455 | 0.2562 | **ok** |
| U1 | C139392 | TUSB321RWBR | TUSB321RWBR | extended | 2 | 2000 | 2000 | 1.2869 | **ok** |
| U2 | C8207 | SN74LVC1G04DCKR | SN74LVC1G04DCKR | extended | 2 | 45330 | 44535 | 0.126 | **ok** |
| U5 | C19653 | TPS3808G01DBVR | TPS3808G01DBVR | extended | 2 | 0 | 0 | 1.7761 | **blocker** |
| U6 | C15999 | USBLC6-2P6 | USBLC6-2P6 | extended | 2 | 50882 | 50880 | 0.2845 | **ok** |
| U7 | C55266 | TPS2553DBVR | TPS2553DBVR | extended | 2 | 30649 | 29115 | 0.546 | **ok** |
| U8 | C485517 | TLV75733PDBVR | TLV75733PDBVR | extended | 2 | 72900 | 66285 | 0.2024 | **ok** |
| U9 | C2838502 | ESP32-C3-MINI-1-N4 | ESP32-C3-MINI-1-N4 | extended | 2 | 17719 | 0 | 3.1634 | **ok** |
| U10 | C7832 | SN74LVC1G08DCKR | SN74LVC1G08DCKR | extended | 2 | 129854 | 129850 | 0.05 | **ok** |
| U11 | C350557 | SN74AHCT1G125DCKR | SN74AHCT1G125DCKR | extended | 2 | 6574 | 6570 | 0.1325 | **ok** |

Findings:
- **blocker** U5 (C19653): JLCPCB stock 0 is below the need 2

Not read and not in the figures: PCB price, assembly fee, extended-part fee, shipping, tax. A page that could not be read blocks its line (NOT READ).
