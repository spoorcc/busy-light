# Sourcing check of 2026-12-18: orientation sensor (plan 30, step 1)

Scope: the parts that step 1 adds to the schematic and that have no record yet: U17 (LIS2DW12TR) and the 4.7 kohm pull-ups R30 and R31. The 100 nF and 10 uF capacitors already have records (`100n--c-0402-1005metric.yaml`, `10u-10v-x5r.yaml`).

**Result: stock and price are NOT READ.** The live pages did not show a stock figure or a price ladder to the reader. Search results of the same day gave conflicting figures (LCSC: 0, 5,947 and out of stock; JLCPCB: 2,450). Search results are not a snapshot and are not used here. The ordering decision (plan 30, G4 and the order) is blocked until stock and price are read from the live pages in a dated check.

| Ref | Part | LCSC | Library class (JLCPCB page) | Lifecycle | JLCPCB stock | LCSC stock | Price | Read |
|---|---|---|---|---|---|---|---|---|
| U17 | LIS2DW12TR (ST), LGA-12 2x2 | C189624 | Extended | NOT READ | NOT READ | NOT READ | NOT READ | JLCPCB page, LCSC page (partly) |
| R30, R31 | UNI-ROYAL 0402WGF4701TCE, 4.7 kohm 1 % 0402 | C25900 | Basic | NOT READ | NOT READ | NOT READ | NOT READ | JLCPCB page |

Reads (all on 2026-12-18, HTTP 200):
- `https://jlcpcb.com/partdetail/STMicroelectronics-LIS2DW12TR/C189624`: MPN, manufacturer, class Extended, package LGA-12(2x2), MSL 3, X-ray required. The only quantity text is "Results remaining: 0", whose meaning the page does not state. No price ladder. No lifecycle text.
- `https://www.lcsc.com/product-detail/C189624.html`: partly read (the page is long). MPN and package read. Stock and price NOT READ.
- `https://jlcpcb.com/partdetail/C25900`: MPN, manufacturer, class Basic, 4.7 kohm 1 % 0402. The same "Results remaining: 0" text, with no stated meaning. No price ladder.

Not in this snapshot: the lifecycle state of either part (no page shows it), the assembly fee for an Extended part, the shipping and the tax. The LIS2DW12TR is Extended: the assembly fee applies (plan 30, 4.7).

Second source (gate G7, plan 30 O3): the alternate LIS2DTW12 (ST, same vendor) is not checked here. It needs its own snapshot and record before the BOM release.

Sources: the three page reads above; `https://www.lcsc.com/product-detail/C189624.html` for the part identity.
