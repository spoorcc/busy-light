# General description of the product

- **Status:** Draft. Describes the design intent. **No product unit exists.**
- **Date:** 2026-12-24   **Legal basis:** RED Annex V (a), (c); CRA Annex VII point 1; RoHS Art. 7(b)
- Values in square brackets are working values. The referenced requirement governs.

## 1. Identification
| Item | Value |
|------|-------|
| Name | Lumnal (NEED-023) |
| Type designation, hardware revision, serial number format | **Not defined** (issue #62); the bare board carries `lumnal <revision>` (HW-024) |
| Firmware | Version and build shown in the web interface (SYS-024); no product firmware exists |
| Manufacturer | **Unknown** (issue #36) |
| Variants | One. Accessories: stand, clip, rack plate (NEED-022), not designed for sale |
| Box contents | Unit and printed information. **No power supply, no cable** |

## 2. Intended purpose
Lumnal shows the state of a software build, or another state that the user selects, on a ring of coloured lights. It gets the state from the user's own server or service over Wi-Fi. It is for indoor use in offices and homes. **It is an indicator. It is not a safety-rated alarm** (SYS-049).

## 3. How it works
| Part | Description | Source |
|------|-------------|--------|
| Input | USB-C receptacle, sink, 5 V; TVS and ESD parts; CC detection | HW-003, ADR-0035 |
| Load switch | TPS2553, one limit of 1.45 A to 1.72 A, soft-start | HW-020, ADR-0030 |
| Supply | 3.3 V linear regulator | ADR-0019 |
| Processor and radio | Module ESP32-C3-MINI-1-H4X, integral PCB antenna | ADR-0002, HW-005 |
| Light | 36 LEDs WS2812B-2020-V6: 32 in two arcs, 4 under the button | HW-001, ADR-0027 |
| Current cap | Firmware scales each frame to a budget: 500 mA, 850 mA or 1350 mA total. The two higher values need a source that advertises 1.5 A; the top value is locked until TC-213 | SW-011 |
| Button | One, in the centre | SYS-017, ADR-0026 |
| Board | 58.5 mm round, 4 layers | ADR-0027, ADR-0028 |
| Housing | [65.5] mm, PETG print for the prototype; product material open | ADR-0011, issue #42 |
| Firmware | Zephyr RTOS, MCUboot, signed update with rollback | ADR-0007 |

Block diagrams: `docs/architecture/blocks.md`. Schematic, layout and BOM: `hw/kicad/`; order packages from tagged CI releases. Decisions: `docs/decisions/`.

## 4. Radio
| Item | Value | State |
|------|-------|-------|
| Technology | IEEE 802.11b/g/n, station and access point | design |
| Band for the EU | 2 400 to 2 483.5 MHz, channels 1 to 13 | SYS-068 Approved |
| Highest EIRP | 20 dBm limit; the declared value is **not measured** | issue #48 |
| Antenna | Integral, 3.96 dBi according to the module certificate E1177-210536 | read; validity for this module variant open, issue #49 |
| Bluetooth LE | Present in the chip, to be disabled | SYS-068 Approved |
| Receiver class, adaptivity | From the module report; report not available | issue #49 |

## 5. Interfaces with a security meaning
Access point for set-up; web interface over TLS; push input over TLS; outgoing polls; network time; mDNS name; signed update; USB (serial and debug); button; flow files. See `../05-cybersecurity/cybersecurity-risk-assessment.md`.

## 6. Ratings for the label and the manual
Not approved. Working values: 5 V DC, 1.5 A maximum (USB-C); indoor use; ambient up to [35] degC. issue #43 and issue #62.

## 7. Photographs
RED Annex V (a)(i) asks for photographs or illustrations of the outside, the marking and the inside. Renders exist in the repository README. Photographs follow from the first article. **Missing.**
