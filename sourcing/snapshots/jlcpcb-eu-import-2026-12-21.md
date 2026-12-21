# JLCPCB shipping to the Netherlands: VAT, customs duty and handling, read on 2026-12-21

- **Date:** 2026-12-21. **Author:** assistant (reads of public pages, no JLCPCB account). **Status:** snapshot; rules and rates change, so re-read before an order.
- **Asked by:** owner request of 2026-12-21: "Check layer prices and shipping handling etc, I want all costs, it will be shipped to Netherlands".
- **Pages read** (HTTP 200, text extracted from the page source):
  - `https://jlcpcb.com/help/article/eu-customs-reform-faq` ("EU Customs Reform (EUCR) July 2026").
  - `https://jlcpcb.com/help/article/eu-vat-e-commerce-rules-&-adjustments` ("Last updated on Nov 16, 2026").
  - `https://jlcpcb.com/news/jlcpcb-pcb-osp-finish`, `https://jlcpcb.com/features/4-layer-pcb` (marketing pages: starting prices only).
- **Not read, and why:** the PCB price for this board, the shipping rate to the Netherlands, the checkout total. The quote and shipping calculators are script-rendered and need an uploaded Gerber set or a session; the endpoint behind them (`calculationGoodsCostsNew`, `calculateGoodsFreight`) answered 404 to a plain request. No price table for a given board size, layer count and finish exists on a static page. These numbers can only be read in the quote page of an account with this board's Gerber files.

## 1. EU import rules as JLCPCB states them

| Item | Rule (source page) | Effect for 2 PCBA boards to the Netherlands |
|---|---|---|
| VAT | VAT applies to all shipments. For a B2C order of USD 170 or less, JLCPCB collects the VAT at checkout under IOSS (EU VAT page, Nov 2026). If the buyer already paid, the buyer should refuse a VAT notice from the carrier | Dutch VAT rate is **not on the page** (21 % is the standard Dutch rate, from general knowledge, not read here) |
| IOSS threshold | USD 170 (the page: set "due to exchange rate fluctuations"; the EU rule itself is EUR 150) | Above it the buyer pays VAT and duties to the carrier on delivery |
| Customs duty | From 2026-07-01 the duty exemption for low-value goods ends. B2C, value up to EUR 150: a flat EUR 3.00 per HS code on the shipment; above EUR 150 the standard tariff | EUR 3 per HS code; the number of HS codes of this order is not known (PCBA is declared as one or more lines) |
| Handling fee | From 2026-11-01: EUR 2 per import customs declaration line item on B2C distance sales, regardless of value; not payable through IOSS (France, Italy: EUR 2 already; the page lists no Dutch fee before that date) | EUR 2 per line item |
| B2B | The buyer gives a VAT number at order; all B2B parcels go through formal customs clearance at the standard tariff, any value | Not analysed: the owner has not said whether the order is B2C or B2B |
| Carrier disbursement fee, Netherlands, DHL | When the carrier advances duty and tax: **2 % of the advanced amount, minimum EUR 16.50, per shipment** (EUR 15.00 to 16.05 for the other two carriers in the table) | Only when VAT and duty are **not** prepaid (above the IOSS threshold, or a non-DDP method) |

JLCPCB's shipping page lists "DHL Express" and "DHL Express (DDP)" for the Netherlands; under DDP an estimate of all import fees is charged at checkout, otherwise the importer pays (page read through a search result; the live rates are script-rendered and not read).

## 2. Layer count and finish (prices not read, only statements)

- Price depends on board size, thickness, quantity, surface finish and build time. 2-layer is the cheapest, 4-layer moderate, 6-layer higher (JLCPCB comparison table, via search result). Starting price from USD 2 for 5 pieces (50 x 50 mm, default options, JLCONE desktop): an entry price, not a quote for this board.
- ENIG is not free: upgrade about USD 20 per m2 (JLCPCB news and blog, via search result); OSP is the no-charge finish from 2 layers. For two boards of 58.5 x 58.5 mm the ENIG area charge would be about USD 0.14 (arithmetic on the stated rate); the real quote may add other items.
- A JLCPCB blog example: 4-layer ENIG, 68.6 x 53.3 mm, about USD 4.40 per board at quantity 5, excluding assembly. A single third-party figure, not this order.
- Leadless parts (QFN and similar) carry an X-ray fee of USD 1.64 per piece for 1 to 10 pieces in the fee snapshot of 2026-12-20; it is not known whether the unit is the board or the part.

Re-read all of this in the quote page before an order.
