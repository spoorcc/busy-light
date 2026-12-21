# Analysis: TVS2 on a fee-free part (option D) and R22 as a Basic 0 ohm (option E), 2026-12-21

- **Status:** Draft analysis for the owner. Nothing measured. **Asked by:** owner selection of 2026-12-21 (options D and E "after the analysis").
- **Script and tests:** `hw/sim/scripts/link_drop.py` with `test_link_drop.py` (4 tests); the TVS2 numbers come from `hw/sim/scripts/tvs_compare.py` (datasheets of `analysis-order-cost-swaps-2026-12-20.md`).

## 1. D: TVS2

**Where TVS2 sits.** On the net BUTTON, between R12 (1 k, on the switch side) and GPIO5. A strike on the switch reaches the pin through R12, and the pin sees the TVS clamp **directly**: no resistor between the TVS and the pin. The processor has no GPIO absolute maximum in either datasheet (`abs_max_gpio_voltage` is source-missing), and its own pin protection is rated by HBM and CDM, not by IEC 61000-4-2.

| Part | VRWM | VBR | Clamp | Leakage at VRWM | Cj | Fee |
|---|---|---|---|---|---|---|
| PESD3V3L1BA (stored) | 3.3 V | 5.8 to 6.9 V | 8 V at 1 A, 26 V at 18 A | 2 uA max | 101 pF typ | USD 3.07 |
| **H3V3SD3B (C20615802, taken)** | 3.3 V | 5 to 8 V | 9.5 V at 1 A, 19 V at 20 A | 0.5 uA max | 1 pF typ | none (Promotional) |
| H5VHD3BC (selected by the owner, as TVS1) | 5 V | 6 to 9 V | **no 1 A value**, 14 V at 20 A | 0.2 uA (shop) | 100 pF | none (Promotional) |

Reading:
- **Any of the three leaves the pin above 3.6 V during a strike**; the series R12 limits the current. The stored part is not a clamp for a 3.3 V pin either (ADR-0027 and plan 22 D57 keep TVS2 for the pin; no clamp figure is required: HW-007 asks only for "an ESD-safe path").
- **H3V3SD3B**: a known clamp (9.5 V at 1 A, +1.5 V against the stored part), a lower clamp at high current (19 V at 20 A against 26 V at 18 A), a lower leakage, a lower breakdown start (VBR min 5 V against 5.8 V). It loses the 100 pF of the stored part, which with R12 (1 k) formed a 1.6 MHz low-pass in front of the pin: the pin then relies on the firmware debounce, and fast ESD edges are not filtered. That filter was not a requirement.
- **H5VHD3BC keeps the 100 pF** but its clamp below 20 A is only bounded by VBR 9 V maximum: the pin can see up to about 14 V. The datasheet states no 1 A value, so the pin level in a typical strike is unknown. With the same fee, the known-clamp part is the safer choice for a pin that sees the clamp directly.
- **Decision taken in the change:** H3V3SD3B (journal D6), different from the part the owner named. One record change reverts it.
- **Not verified:** IEC 61000-4-2 behaviour of the pin with either part; the button is behind the housing, so a contact strike on the switch is not the normal case. Datasheet of H3V3SD3B read once (LCSC copy), no second reader; no evidence file.

## 2. E: R22 as a Basic 1206 0 ohm (C17888) **fails HW-017 as written; not changed**

Data (UNI-ROYAL data sheet, jumper table, 1206 row): resistance of a jumper below 50 mohm, rated current 2 A, overload current 10 A, -55 to 155 degC. LCSC copy sha256 `11cd644d5d8a34a6d12775afb80bf58d8fc11f0c3b700dbd0f7a59942ceaa5ef`, read 2026-12-21.

| Part | Link resistance | Drop J1 to U7 at 1.72 A | Margin to 100 mV | Rating against HW-017 [3 A] |
|---|---|---|---|---|
| RLM12 (stored) | 5.14 mohm | 24.7 mV | +75.3 mV | 3 A class: met |
| C17888 at the datasheet maximum | 50 mohm | 101.9 mV | **-1.9 mV** | 2 A: **not met** |
| C17888 typical (assumed 20 mohm) | 20 mohm | 50.3 mV | +49.7 mV | 2 A: not met |

Copper part 15.9 mV at 1.72 A (`p1-board.md`, four-layer). The HW-017 amendment sets the budget "with the link at its maximum resistance". So the Basic jumper misses the budget by 2 mV at its guaranteed maximum, and its 2 A rating is below the 3 A of HW-017 (the fault limit of HW-020 is 1.72 A: the rating is above the working current by 16 %). It also gives no calibrated current reading (the point of the 5 mohm part).
**Options:** (1) keep the RLM12 (USD 3.07 more in fees for 4 boards, plus part cost); (2) the owner amends HW-017: the rating at 2 A, the budget at a typical value; the saving is about USD 3.7 for 4 boards; (3) look for another Basic or Promotional low-ohm 1206 with a stated maximum (none found: the search for 5 to 100 mohm gave only the 100 mohm C25334, too high). Recommendation: **(1)** unless the owner accepts the amendment.

## 3. Not run

Second reader of the H3V3SD3B figures; evidence file; measurement of the real resistance of C17888; any surge or ESD test; thermal rise of the jumper at 1.72 A.
