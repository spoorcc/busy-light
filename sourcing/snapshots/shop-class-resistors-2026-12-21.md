# Shop class of the 5.1 kohm and 2.2 kohm resistors, read on 2026-12-21

Read for plan 31, step P1b (`docs/plans/31-cc-sink-on-the-adc.md`): shop class, stock and order number of the 5.1 k 1 % and 2.2 k 0402 resistors. Raw captures and hashes: [evidence/shop-class-resistors-2026-12-21/](evidence/shop-class-resistors-2026-12-21/) (`SHA256SUMS`).

## Sources

| Part | Page | Capture |
|---|---|---|
| C25905, 0402WGF5101TCE | `https://jlcpcb.com/partdetail/Resistors-Unispec_0402WGF5101TCE/C25905` | `jlc_c25905.html` |
| C25905 | `https://www.lcsc.com/product-detail/C25905.html` | `lcsc_c25905.html` |
| C25879, 0402WGF2201TCE | `https://jlcpcb.com/partdetail/Resistors-Unispec_0402WGF2201TCE/C25879` | `jlc_c25879.html` |
| C25879 | `https://www.lcsc.com/product-detail/C25879.html` | `lcsc_c25879.html` |

Read by plain HTTP GET on 2026-12-21. The page data is embedded in the HTML; the fields below were taken from it.

## Results

| Value | LCSC | MPN | Tolerance (page title/description) | JLCPCB class (`componentLibraryType`) | JLCPCB stock | LCSC stock | LCSC price ladder (USD, first tier) |
|---|---|---|---|---|---|---|---|
| 5.1 kohm | C25905 | 0402WGF5101TCE (UNI-ROYAL) | +-1 %, 50 V, 62.5 mW, 0402 | `base` = Basic | not read (see below) | 5,532,900 | 0.0008 (1 to 999) |
| 2.2 kohm | C25879 | 0402WGF2201TCE (UNI-ROYAL) | +-1 %, 50 V, 62.5 mW, 0402 | `base` = Basic | not read (see below) | 1,260,100 | 0.001 (1 to 999) |

Price ladder of C25905 on JLCPCB: 0.0008 (1 to 999), 0.0006 (1000 to 2999), 0.0005 (10000 to 49999), 0.0004 (50000 to 50199).
Price ladder of C25879 on JLCPCB: 0.001 (1 to 999), 0.0008 (1000 to 2999), 0.0006 (3000 to 9999), 0.0006 (10000 to 49999).

## Not read

- JLCPCB stock of C25905 and C25879: the page holds many `stockCount` values for other products; the value of the product itself was not isolated. Read it from the order page on the order day.
- `preferredComponentFlag` on the JLCPCB page: not read for either part. Basic (`base`) is the class the fee snapshot `jlcpcb-fees-2026-12-20.md` uses; a Promotional Extended part shows `expand` with the parts-search flag, so confirm the class on the order day.
- Order-page quote and feeder-loading line: not read (no order account).

## Consequence

Both values are Basic on the page read today: no feeder-loading fee under the policy of `jlcpcb-fees-2026-12-20.md`. These are the order numbers for the `sourcing/avl/` records at H2 of plan 31; those records are not written here.
