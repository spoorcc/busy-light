# Stock and price of the new parts, 2026-12-24

Read by the assistant from the public part pages of LCSC and JLCPCB with the parser of `scripts/sourcing_check.py` (plan 34, step 2). Five boards need 5 to 10 pieces of each part. This is a snapshot of one day.

| Ref | Part | LCSC number | LCSC stock | JLCPCB stock | Class at JLCPCB | State at LCSC | Price each, USD (quantity) |
|-----|------|-------------|-----------|--------------|-----------------|---------------|-----------------------------|
| U7 | TPS25200DRVR | C128401 | 8 850 | 9 981 | extended | normal | 0.905 (10) |
| R_ILIM1 | RT0603BRE0761K9L | C326740 | 1 740 | 2 009 | extended | normal | 0.030 (20) |
| R_SU1 | 0402WGF2200TCE | C25091 | 322 700 | 1 204 784 | basic | normal | 0.0016 (100) |
| R30 | 0402WGF3003TCE | C25774 | 1 487 800 | 1 670 453 | extended | normal | 0.0012 (100) |
| C61 | CL05B104KB54PNC | C307331 | 1 027 700 | 20 564 376 | basic | normal | 0.0086 (100) |
| R31, R32 | 0402WGF1001TCE | C11702 | 7 083 500 | 19 799 200 | basic | normal | 0.0010 (100) |

Three extended parts are new: U7, R_ILIM1 and R30. The old U7 and the old R_ILIM1 were extended too, so R30 adds one extended part.

**Not read:** a second shop for each part, the lifecycle page of the manufacturers, and a quote.

## Lifecycle of the TUSB321 (HW-028)

A record of 2026-11-08 said that LCSC did not recommend the TUSB321RWBR for new designs. Read again on 2026-12-24:

| Source | State | Stock |
|--------|-------|-------|
| TI, product page TUSB321, order code TUSB321RWBR | ACTIVE, no replacement named | - |
| LCSC C139392 | normal | 964 |
| JLCPCB C139392 | extended | 1 012 |

The note is closed. The part stays.
