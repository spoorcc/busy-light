# Live sourcing check of the stored board BOM, 2026-12-12

- **Date:** 2026-12-12. **Author:** assistant. **Status:** Draft result for the owner.
- **Asked by:** owner request of 2026-12-12 ("check the total price with the current BOM and stock at JLCPCB", then "are there other suppliers", "investigate PCBWay", "use the Chrome plugin"). HW-008, order step O2. Successor of `sourcing-check-2026-12-06.md`.
- **Method:** (1) the BOM was exported fresh from the stored schematic (`kicad-cli sch export bom`, then `scripts/fab_package.py full-bom`; 34 line types); `scripts/sourcing_check.py --boards 2` read the public part pages of lcsc.com and jlcpcb.com. (2) Public search pages of Mouser Europe (`eu.mouser.com`) were read in the owner's Chrome browser for 10 of the 20 non-commodity lines (section 3). (3) DigiKey pages were read by a fetch tool that returned a model-made summary of the page body: **those figures are unverified** (section 4). Only public part numbers were sent to any site.
- **Not claimed:** PCB price, assembly fee, extended-part fee, shipping and tax were not read. No stock number is a reservation. Mouser prices are EUR from Mouser Europe, DigiKey and LCSC prices are USD. No file of the project was sent to any shop. No quote was requested.

## 1. JLCPCB and LCSC (tool, 2 boards)
Parts about **USD 25.05** for 2 assembled boards (USD 12.53 per board) at the LCSC price ladder. 12 basic and 22 extended part types. **1 blocking line: U5** (C19653, TPS3808G01DBVR): JLCPCB stock 0 and LCSC stock 0, need 2 (also 0 on 2026-12-06). All 33 other lines have stock. Lowest stock (JLCPCB): R26 412, R_ILIM1 772, C1 1,257, DZ1 1,710, U1 1,936, R21 2,367. Against 2026-12-06: C1 fell from 2,138 to 1,257 and R_ILIM1 from 1,048 to 772. Largest costs for 2 boards: U9 6.31, the 72 WS2812B LEDs 5.35, U5 3.55, J1 2.90, U1 2.57 (USD). The full tool table is in section 6.

## 2. PCBWay (from the pages `assembly-capabilities`, `assembly-faq`, `assembly-file-requirements`, `Panel_Requirements_for_Assembly`, `Electronic_Components`, read 2026-12-12; the pages contradict each other in places and state no fees)
- Passives down to 0402 and 0201 are accepted; X-ray is listed for QFN; X2QFN and USON are **not named**; layer count and thickness limits are **not stated**.
- Sourcing: turnkey ("we do not mark up on the parts cost"), consigned, partial; BOM columns line number, quantity, reference, part number, description, package, type, plus manufacturer, MPN and distributor part number for turnkey; centroid with reference, X, Y, rotation, side (SMD only); Gerber including paste. No LCSC support is stated; no substitute without approval; local suppliers first.
- Panel: 3 fiducials per panel (1.0 mm, 1.7 mm opening), tab route gap 1.6 mm, stamp holes at least 0.45 mm, solid tab at least 2 mm; round boards: not stated. They do not assemble boards made elsewhere.
- Minimum buys for passives: 0402 at least 100 pieces and 50 over the need; 0603 to 1206 at least 50 and 30 over; spares are not returned.

## 3. Mouser Europe, read in the browser (stock as shown on 2026-12-12)
| Line | Part | Stock | EUR at 10 | Note |
|---|---|---|---|---|
| U5 | TPS3808G01DBVR | **16,162** | 1.55 | clears the JLCPCB blocker |
| U1 | TUSB321RWBR | 4,348 | 2.03 | |
| U16 | TPD4E05U06DQAR | 506,181 | 0.416 | |
| SW1 | B3U-1000P | 15,204 | 0.866 | maker listed as **Aratas** (formerly Omron Components); BOM says Omron |
| U7 | TPS2553DBVR | **0** (33,247 on order) | 0.83 | TPS2553DBVR-1 has 240 in stock; a different variant, equivalence not checked |
| U11 | SN74AHCT1G125DCKR | **0** (34,205 due 2027-03-04, lead 26 weeks) | 0.122 | |
| U2 | SN74LVC1G04DCKR | **0** (524,305 on order) | 0.099 | -E4 3,250 and -G4 379 in stock; same device not checked |
| TVS2 | PESD3V3L1BA | non-stocked | | two PCNs listed (2025-12-22, 2025-3-21), not read |
| R22 | RLM12FTCMR005 | no match | | only a Cyntec 0603 5 mohm 1/2 W; does not fit the 1206 Kelvin footprint |
| U9 | ESP32-C3-MINI-1-N4 | **NRND**; "not sold in your region" | | replacement ESP32-C3-MINI-1-N4X (chip revision v1.1 or above): 4,331 in stock, EUR 2.50; pinout and footprint equality **not checked** |

## 4. DigiKey (summaries, unverified)
Stock: USB4085-GF-A 135,829; ERJ2RKF9103X 98,359; RT0603BRD0716K2L 31,481; TLV75733PDBVR 30,265; AC0603FR-07887KL 10,497; GRM3195C1H683JA05D 9,012; TUSB321RWBR 123 (lead 26 weeks); RLM12FTCMR005 no match. Stock not shown for the other lines. WS2812B-2020: no DigiKey listing of the chip; a XINGLIGHT XL-2020RGBC-WS2812B (2.0 x 2.0 mm, about USD 0.18) was suggested; stock, pinout, supply voltage and protocol **not verified**.

## 5. Open for the owner
1. U5: buy at Mouser (hand-fit or consigned; waiver line in `scripts/fab_owner_waivers.txt`, owner only), wait, or another part.
2. U9: ESP32-C3-MINI-1-N4 is NRND; decide on the N4X (design change: footprint, pinout and chip revision evidence, HW-008).
3. The WS2812B-2020 LEDs have no stocked second source that is checked; datasheet check of the XINGLIGHT part needed before it counts as an alternate.
4. Not checked at Mouser: U10, TVS1, DZ1, J1, the precision resistors, C1, the LEDs, the commodity lines. Not checked at all: Farnell, Arrow, Avnet, PCBWay's local suppliers.
5. A PCBWay quote is the real stock check for their route; no BOM or Gerber was sent.

## 6. Tool output (JLCPCB and LCSC)
Sourcing check of 2026-12-12 for 2 board(s): 1 blocking line(s), 0 warning line(s), 12 basic and 22 extended part types, parts about USD 25.05 at the LCSC price ladder (0 line(s) without a price).

| Refs | LCSC | BOM MPN | Page model | Class | Need | JLCPCB stock | LCSC stock | USD each | State |
|---|---|---|---|---|---|---|---|---|---|
| C1 | C3847777 | GRM3195C1H683JA05D | GRM3195C1H683JA05D | extended | 2 | 1257 | 1255 | 0.1525 | **ok** |
| C2 | C19666 | CL10A475KO8NNNC | CL10A475KO8NNNC | basic | 2 | 3889424 | 1045310 | 0.0137 | **ok** |
| C3 | C15850 | CL21A106KAYNNNE | CL21A106KAYNNNE | basic | 2 | 8949765 | 1767920 | 0.0223 | **ok** |
| C5 | C23630 | CL10A225KO8NNNC | CL10A225KO8NNNC | basic | 2 | 3042392 | 966800 | 0.0082 | **ok** |
| C6 | C19702 | CL10A106KP8NNNC | CL10A106KP8NNNC | basic | 2 | 10280530 | 1282540 | 0.0103 | **ok** |
| C7 | C52923 | CL05A105KA5NQNC | CL05A105KA5NQNC | basic | 2 | 12352119 | 3721000 | 0.0047 | **ok** |
| C8,C9,C10,C11,C12,C13... | C1591 | CL10B104KB8NNNC | CL10B104KB8NNNC | extended | 72 | 3178168 | 1279000 | 0.0056 | **ok** |
| C26,C33,C55,C56,C59 | C1525 | CL05B104KO5NNNC | CL05B104KO5NNNC | basic | 10 | 36049983 | 5526600 | 0.0021 | **ok** |
| C34 | C14442 | CL05B102KB5NNNC | CL05B102KB5NNNC | extended | 2 | 1080221 | 978100 | 0.0034 | **ok** |
| D1,D2,D3,D4,D5,D6,D7,... | C52917434 | WS2812B-2020-V6 | WS2812B-2020-V6 | extended | 72 | 1082440 | 1082190 | 0.0743 | **ok** |
| DZ1 | C545356 | BZT52C5V1S | BZT52C5V1S | extended | 2 | 1710 | 1700 | 0.0181 | **ok** |
| J1 | C7095263 | USB4085-GF-A | USB4085-GF-A | extended | 2 | 2644 | 388 | 1.4501 | **ok** |
| R1,R6,R8,R27,R28 | C25741 | 0402WGF1003TCE | 0402WGF1003TCE | basic | 10 | 14394441 | 6506500 | 0.001 | **ok** |
| R9,R11,R16,R17,R23 | C25744 | 0402WGF1002TCE | 0402WGF1002TCE | basic | 10 | 34512470 | 12475500 | 0.001 | **ok** |
| R10 | C25104 | 0402WGF3300TCE | 0402WGF3300TCE | basic | 2 | 2410601 | 1504000 | 0.001 | **ok** |
| R12 | C11702 | 0402WGF1001TCE | 0402WGF1001TCE | basic | 2 | 23885640 | 11696400 | 0.001 | **ok** |
| R21 | C228084 | AC0603FR-07887KL | AC0603FR-07887KL | extended | 2 | 2367 | 2300 | 0.003 | **ok** |
| R22 | C316225 | RLM12FTCMR005 | RLM12FTCMR005 | extended | 2 | 120554 | 120540 | 0.0444 | **ok** |
| R24,R25 | C25076 | 0402WGF1000TCE | 0402WGF1000TCE | basic | 4 | 7330635 | 2486100 | 0.0011 | **ok** |
| R26 | C409936 | ERJ2RKF9103X | ERJ2RKF9103X | extended | 2 | 412 | 400 | 0.0077 | **ok** |
| R_ILIM1 | C728583 | RT0603BRD0716K2L | RT0603BRD0716K2L | extended | 2 | 772 | 760 | 0.0325 | **ok** |
| R_SU1 | C25117 | 0402WGF4700TCE | 0402WGF4700TCE | basic | 2 | 2248293 | 914300 | 0.0009 | **ok** |
| SW1 | C231329 | B3U-1000P | B3U-1000P | extended | 2 | 41060 | 40290 | 0.1635 | **ok** |
| TVS1 | C19224 | PESD5V0S1BA,115 | PESD5V0S1BA,115 | extended | 2 | 30302 | 30300 | 0.0669 | **ok** |
| TVS2 | C51450 | PESD3V3L1BA,115 | PESD3V3L1BA,115 | extended | 2 | 37320 | 36595 | 0.2362 | **ok** |
| U1 | C139392 | TUSB321RWBR | TUSB321RWBR | extended | 2 | 1936 | 1936 | 1.2869 | **ok** |
| U2 | C8207 | SN74LVC1G04DCKR | SN74LVC1G04DCKR | extended | 2 | 44329 | 44325 | 0.1293 | **ok** |
| U5 | C19653 | TPS3808G01DBVR | TPS3808G01DBVR | extended | 2 | 0 | 0 | 1.7761 | **blocker** |
| U7 | C55266 | TPS2553DBVR | TPS2553DBVR | extended | 2 | 17300 | 16840 | 0.5451 | **ok** |
| U8 | C485517 | TLV75733PDBVR | TLV75733PDBVR | extended | 2 | 58839 | 55040 | 0.2062 | **ok** |
| U9 | C2838502 | ESP32-C3-MINI-1-N4 | ESP32-C3-MINI-1-N4 | extended | 2 | 23354 | 2985 | 3.1567 | **ok** |
| U10 | C7832 | SN74LVC1G08DCKR | SN74LVC1G08DCKR | extended | 2 | 76474 | 71800 | 0.0499 | **ok** |
| U11 | C350557 | SN74AHCT1G125DCKR | SN74AHCT1G125DCKR | extended | 2 | 2184 | 2180 | 0.1321 | **ok** |
| U16 | C138714 | TPD4E05U06DQAR | TPD4E05U06DQAR | extended | 2 | 28923 | 20775 | 0.105 | **ok** |

Findings:
- **blocker** U5 (C19653): JLCPCB stock 0 is below the need 2

Not read and not in the figures: PCB price, assembly fee, extended-part fee, shipping, tax. A page that could not be read blocks its line (NOT READ).
