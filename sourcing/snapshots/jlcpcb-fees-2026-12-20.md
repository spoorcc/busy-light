# JLCPCB assembly fees and the part-class policy, read on 2026-12-20

- **Date:** 2026-12-20. **Author:** assistant (reads of public pages, no JLCPCB account). **Status:** snapshot; fees change, so re-read before an order.
- **Asked by:** owner request of 2026-12-20: "Read fee page and record policy in repo".
- **Pages read** (HTTP 200, text extracted from the page source):
  - `https://jlcpcb.com/help/article/pcb-assembly-price`, "PCB Assembly Cost: What Does the Price Include?", page dated "Last updated on Oct 22, 2026" ([fees](#1-fees-of-economic-pcba)).
  - `https://jlcpcb.com/capabilities/pcb-assembly-capabilities` ([Economic limits](#2-economic-pcba-limits)).
  - `https://jlcpcb.com/parts/basic_parts` ("Basic & Promotional Extended Components", 1586 parts; the first page was read) ([policy](#3-part-class-policy)).
  - `https://jlcpcb.com/partdetail/<LCSC number>` and the parts search of the same site for the class of each BOM line ([BOM](#4-the-34-bom-lines-by-class)).
- **Not read:** the PCB fabrication price (the quote page is script-rendered; no page with a price table was found), shipping, tax and duty, the order page of an account, the DFM viewer. The page says "Prices may vary slightly due to exchange rate fluctuations"; the figures are in USD.

## 1. Fees of Economic PCBA

| Fee item | Economic PCBA | Standard PCBA (for comparison) |
|---|---|---|
| Setup fee | $8.18 | $25.56 single-side, $51.12 double-side |
| Stencil | $1.53 | $8.21 single-side, $16.42 double-side |
| Pre-reflow soldering | $0.016 per joint | $0.016 per joint |
| SMT assembly | $0.0016 per joint (1 to 100,000 joints) | $0.0016 per joint up to 50,000, then less |
| Manual assembly | $0.0164 per joint (1 to 10,000 joints) | same |
| Hand-soldering labour | $3.58 per order | $3.58 per order |
| **Components: feeder loading** | **$3.07 per Extended component** (Basic and Promotional Extended: $0) | $1.53 per Basic or Extended component |
| Packing | free | $0.50 + $0.00003 x PCB area (cm2) |
| X-ray inspection | $1.64 per piece for 1 to 10 pieces (BGA, QFN and other leadless packages) | same |
| Handling fee | not charged | at least $14.93 total difference when both options exist for the order |
| Single board assembly surcharge | not charged | $0.48 per board minimum SMT charge |
| Confirm parts placement | $0.45 | $0.45 |
| Large size (PCB area above 650 cm2) | $57.46 | $57.46 |

Wording of the page: "Extended Components Fee: For Economic PCBA orders, an additional labor fee applies to extended components that require extra feeder setup or changeover on pick-and-place machines." The page does not say whether the $3.07 is per part number or per placement; the table row is "Feeder Loading", and the earlier project assumption (per distinct part, about USD 3) is consistent with it. **Confirm on the order page.**

Open reading: the page lists X-ray inspection for "BGA, QFN, and other leadless packages". U1 (TUSB321, X2QFN-12) and U16 (TPD4E05U06, USON-10) are leadless. Whether the order page charges X-ray for them is not known.

## 2. Economic PCBA limits

From the capabilities page (2026-12-20), for the order of plan 08 (4-layer, round 58.5 mm board in a 58.5 x 72.46 mm panel, 5 boards, 2 assembled):

| Item | Economic PCBA |
|---|---|
| Assembly type | single-sided placement (SMT and through-hole) |
| Layers, thickness | 2, 4 or 6 layers, 0.8 to 1.6 mm; standard stack-up only |
| Order volume | 2 to 50 pieces |
| Size | single PCB 10 x 10 to 470 x 500 mm; panel 10 x 10 to 250 x 250 mm (Standard PCBA needs 70 x 70 mm at least) |
| Finish at 1.6 mm, green | lead-free HASL or ENIG, 2 to 50 pieces; ENIG on black or other colours is limited to the table of the page |
| Minimum package, pin spacing | 0402, 0.4 mm |
| Reflow | 255 +-5 degC, not adjustable |
| Inspection | AOI yes, SPI no, X-ray only for certain parts |
| Build time | 1 to 3 days |
| Edge rails, fiducials | not necessary |

## 3. Part class policy

- The JLCPCB parts library has three classes that matter for Economic PCBA: **Basic**, **Promotional Extended** and **Extended**.
- The page "Basic & Promotional Extended Components" says: "All parts in this category (Basic & Promotional Extended) qualify for $0 Feeder Loading Fees in Economic PCBA". A part page there says: "Promotional Extended Parts, they will not be charged Feeders Loading fee for Economic PCB assembly. * The part used to be Basic part, but it's Extended(Promotional) parts now as it should be manually loaded onto the P&P machines for assembly."
- A Promotional Extended part still shows the class "Extended" (`componentLibraryType` `expand`) on its own part page. **The parts search of the same site marks it with `preferredComponentFlag` true**; Basic parts have `base` and flag false. The flag was checked on one known Promotional Extended part (C1034, SDFL1608Q4R7KTF, listed on the page above: flag true) and on the DZ1 part (C19077440: flag true). The part page of C19077440 does not itself say "Promotional"; the class is inferred from the flag. **Confirm in the order page quote (feeder loading line) before paying.**
- The class of a part can change (the page says that a part used to be Basic and is now Promotional Extended). Re-read the class for every line on the order day (`scripts/sourcing_check.py`).

## 4. The 34 BOM lines by class

Read on 2026-12-20 through the parts search (the BOM of the stored board, with the swaps of `docs/journal/2026-12-20-extended-part-swaps.md`).

| Class | Lines | Fee in Economic PCBA |
|---|---|---|
| Basic | 14 | $0 |
| Promotional Extended | 1 (DZ1, C19077440) | $0 |
| Extended | 19 | 19 x $3.07 = **$58.33** |

Extended lines (each charged): R_ILIM1 C728583, R29 C25760, R22 C316225, C1 C3847777, U11 C350557, U2 C8207, R21 C228084, R26 C409936, SW1 C231329, TVS2 C51450, U9 C41349510, U8 C485517, U16 C138714, U7 C55266, U5 C19653, U1 C139392, TVS1 C19224, J1 C7095263, LED C52917434.

Promotional Extended candidates found in the same search, **not swapped** (a change needs an owner decision and an analysis):
- R29 150 k 0402, C25755 (flag true): margin of the HOLD_OK level only 84 mV (journal 2026-12-20).
- TVS1 and TVS2: parts with flag true exist (for example H5VLD3B C20615805, H3V3HD3B C20617915) but have other clamp figures; a surge analysis (ADR-0021) is needed.

## 5. What this gives for the order (arithmetic, not a quote)

Fees known from the page for 2 assembled boards: setup $8.18 + stencil $1.53 + extended parts $58.33 + hand-soldering labour $3.58 (if charged) + SMT joints (an estimate of about 1,000 joints for 2 boards: about $1.6) + confirm placement $0.45 = about **$73 to $74**. Parts at the LCSC ladder: about $25 (2026-12-18 snapshot plus U9). **Not read:** PCB fabrication, shipping, tax, J1 manual joints. The extended-part fee alone is about 79 % of the assembly fees.
