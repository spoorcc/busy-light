# Stock check: parts for the protection of the USB-C input (ADR-0042)

- **Date of reading:** 2026-12-24. **Author:** assistant. **Status:** Draft. No part is chosen, and no part record changed.
- **Method:** the product pages of LCSC and JLCPCB, read with the functions of `scripts/sourcing_check.py`. The order numbers came from a web search.
- **Not done:** no other distributor, no question to a maker, no sample. Stock and price change each day.

| Part | Role | Order number | LCSC stock | JLCPCB stock | JLCPCB class | Price for 1 (USD) | Price for 100 (USD) |
|---|---|---|---|---|---|---|---|
| TPS259474LRPWR | Switch, breaker, stays off after a fault | C2864845 | 6 728 | 6 732 | Extended | 1.45 | 0.90 |
| TPS259470ARPWR | Switch, limits the current, tries again | C3662799 | 5 848 | 5 846 | Extended | 1.48 | 0.94 |
| TPS259470LRPWR | Switch, limits the current, stays off | C3662793 | **23** | **23** | Extended | 14.95 | 12.10 |
| TPS259472ARPWR | Switch, clamps in place of cut-off | C3662789 | 5 494 | 5 910 | Extended | 1.03 | 0.65 |
| TPS25200DRVR | Switch of option D | C128401 | 8 841 | 9 987 | Extended | 1.11 | 0.67 |
| TVS2200DRVR (TI) | Clamp diode | C523793 | **0** | **0** | Extended | 1.90 | 1.26 |
| ESTVS2200DRVR (ElecSuper) | Clamp diode, second maker | C42400188 | 6 520 | 6 639 | Extended | 0.22 | 0.13 |
| 1206B475K500NT (Fenghua) | C2, 4.7 uF 50 V X7R, 1206 | C29823 | 352 070 | 994 482 | **Basic** | 0.057 (for 10) | 0.045 |
| CL31B475KBHNNNE (Samsung) | C2, second source | C51205 | 38 600 | 68 522 | Extended | 0.057 (for 10) | 0.046 |
| CC1206KKX7R9BB475 (Yageo) | C2, third source | C132170 | 43 235 | 66 284 | Extended | 0.151 (for 5) | 0.122 (for 50) |

## Reading
1. **The switch can be bought, but not in the variant that was preferred.** The TPS259470L has 23 pieces at 12 USD. The TPS259474L and the TPS259470A have more than 5 000 pieces each.
2. **All variants come from one maker, TI.** They have the same package. There is no second maker, as for the TPS2553 of today.
3. **The clamp of TI is out of stock at both shops.** ElecSuper sells a part with the same name and package. Its datasheet gives the same stand-off (22 V), the same breakdown (24.6 V to 27.6 V) and 28.0 V at most at 40 A, at 25 degC only.
4. **No capacitor with soft terminations was found in stock.** The two TDK parts that were found (C2167940, C2168073) have no stock.
5. **No 1 ohm resistor with a pulse rating was chosen.** The search gave product families, but no part number with stock.

ElecSuper datasheet: ESTVS2200DRVR Rev 1.1, SHA-256 `a5752844838cc55819371dbef3a6db955e62e9a6bc646a1384f0b629b4c96a15`.
