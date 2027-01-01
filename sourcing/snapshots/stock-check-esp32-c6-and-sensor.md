# Stock check: ESP32-C6 module and orientation sensor (plan 41 step 0)

Status: Draft. Date: 2027-01-01. Traces: HW-008, HW-011, ADR-0053.
Read from the public part pages of LCSC and JLCPCB with the functions of `scripts/sourcing_market.py`. Prices in USD.

| Part | LCSC number | LCSC stock | JLCPCB stock | JLCPCB class | Price at 1 | Price at 10 | State at LCSC |
|---|---|---|---|---|---|---|---|
| ESP32-C6-MINI-1-H4 (to 105 degC) | C6553337 | **1** | **1** | extended | 4.48 | 3.84 | normal |
| ESP32-C6-MINI-1-N4 (to 85 degC) | C5736265 | 2237 | 2282 | extended | 4.01 | 3.51 | normal |
| LIS2DW12TR | C189624 | 17820 | 18640 | extended | 0.91 | 0.79 | normal |

- **Module:** H4 is the main part in plan 41, and N4 is the alternate. An order of 5 boards is possible only with N4 on this day. Both have the same pads and 4 MB of flash, so the board and the firmware do not change. The choice is made on the day of an order, with the thermal result of HW-013.
- **Cost:** the C3 module (ESP32-C3-MINI-1-H4X) was USD 3.14 on 2026-12-25, so N4 is about USD 0.9 more for one piece.
- **Sensor:** USD 0.79 at 10 pieces. This is below the limit of EUR 1.00 (D143) as long as one EUR is worth more than USD 0.79.
- **Lifecycle:** the state comes from the shop page, not from the maker.
- **Not read:** ESP32-C6-MINI-1-H8 (8 MB of flash), and other shops than LCSC and JLCPCB. The sensor alternate was not read.
