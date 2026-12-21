# Sourcing

Sourcing is the work of knowing where each part comes from. For each part of the board the project needs these facts:
the manufacturer and the manufacturer part number (MPN), an order number at a shop, the lifecycle state, the stock and
the price, and a second source or a recorded reason why there is none.

The project keeps these facts with a date and a source. Stock and price change, so a value is a snapshot of one day.

## Where the facts are today

| Kind of fact | Where | Size, 2026-12-17 |
|--------------|-------|------------------|
| MPN, manufacturer, LCSC number and the provenance of each | `sourcing/avl/`, read by `hw/kicad/gen/sourcing.py` (schematic generator) | 34 part records: 23 by symbol value, 11 by value and footprint; the records of unused keys are in git history |
| Parts with no LCSC number yet | `sourcing/waivers/fab_missing_lcsc.txt` | Empty since 2026-11-24 |
| Waivers for must-place parts with no LCSC number | `sourcing/waivers/fab_owner_waivers.txt` | None (note of 2026-11-22) |
| Live check of the BOM against the shop pages | `scripts/sourcing_check.py` | Run before an order, not in CI |
| Snapshots of the stock and price checks | `sourcing/snapshots/sourcing-check-*.md` | Dated 2026-11-29, 2026-12-06 and 2026-12-12 |
| JLCPCB assembly fees and part-class policy | `sourcing/snapshots/jlcpcb-fees-2026-12-20.md` | Read 2026-12-20; PCB price, shipping and tax not read |
| JLCPCB EU import rules for the Netherlands (VAT, duty, handling) | `sourcing/snapshots/jlcpcb-eu-import-2026-12-21.md` | Read 2026-12-21; PCB price and shipping rate not read |
| Second sources of the BOM | `docs/verification/reports/second-sources-2026-12-16.md` | Draft result, 2026-12-16 |
| Datasheet facts of a part | `hw/evidence/parts/` | See [ADR-0017](../decisions/ADR-0017-datasheet-evidence-format.md) |
| Supplier declarations | `docs/regulatory/technical-file/07-supplier-declarations/` | Kept in the technical file |

Each record names its evidence in the same line. A number that no source shows is not in the record.

## The rule the project follows

The design standard for hardware (`docs/standards/design-hw.md`, section 5) asks for each line of the bill of materials:

- the MPN and the manufacturer;

- a lifecycle state that is not NRND (not recommended for new designs) and not EOL (end of life);

- at least two sources, or a recorded risk acceptance (`RISK-nnn`);

- the alternates that could replace the part.

## Where the project stands

The records hold the MPN, the manufacturer and the LCSC number that the schematic generator reads. The rule above is not
yet met in full:

- **Lifecycle.** The records hold a lifecycle state only for the processor module, and the other parts are `unknown`.
  The first choice of the module was recorded as NRND at a distributor on 2026-12-12. The owner decided on 2026-12-16 to
  use its successor, the ESP32-C3-MINI-1-N4X (owner decision D85). On 2026-12-18, with no stock of the N4X at JLCPCB or
  LCSC, the owner chose the ESP32-C3-MINI-1-H4X (owner decision D102); it is recommended in the module datasheet v2.3.

- **Second sources.** The second-sources report of 2026-12-16 lists 12 BOM lines that the same part number has at a
  second distributor. It lists 12 more lines with a candidate alternate in stock. The other lines have no second source
  found or checked. No alternate is approved, because no alternate datasheet has been read.

- **Stock.** The records of the processor module say the stock was 0 at JLCPCB and at LCSC on 2026-12-16. On 2026-12-12
  the supervisor part (U5) had 0 stock at JLCPCB and at LCSC, and the live check marked that line as blocking.
  ADR-0025 records the owner's choice of that part on 2026-11-24, with a stock of 4 at JLCPCB at that date.

- **Alternates.** The records have no alternate field. One evidence note names a fallback part for U5 whose datasheet
  has not been read.

These are facts of the record, not a claim about the board. The owner decides every part change.

## The planned structure

[Plan 26](../plans/26-sourcing-discipline.md) is approved as a plan on 2026-12-16. Its steps S1 to S3 are built: the folder `sourcing/` with the reports, waivers, shop records and part records,
and the offline check `scripts/check_sourcing.py` ([index](../../sourcing/README.md)). The plan proposes:

- a top-level folder `sourcing/`, with one file per part, one file per shop, the dated snapshots and the waivers;

- a part is identified by its manufacturer and MPN. The order number is an attribute of each shop, so no shop is built
  into the record format;

- a lifecycle field with a state, the date of the check and its source;

- one offline check that ties the records to the stored schematic. The check has no network access.

The plan keeps these limits:

- stock and price are evidence with a date, not a gate. An order is not blocked by an old snapshot;

- no shop is chosen by the plan. A shop is chosen by an ADR after a real quote;

- only public data is stored. No account data and no order numbers of past purchases.

The decision record for the folder, ADR-0037, is drafted in the plan and not yet written.

## Who decides

The owner decides part changes, lifecycle decisions and the choice of shop. The assistant finds the facts and records
the dates and sources.

Today no gate reads the lifecycle state or the second sources. The order check (`fab_check.py`) fails a package only
when a BOM line has no LCSC number and no owner waiver. The plan would add a check of the records, but not a gate on
stock or price.

See also [the fabrication output](fabrication-output.md), which says where the order numbers are read
when a package is made.

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../site/reference/requirements/index.md).

- [HW-008](../site/reference/requirements/hardware.md#hw-008-shop-manufacturability) Shop manufacturability
- [HW-012](../site/reference/requirements/hardware.md#hw-012-datasheet-evidence-for-analysed-part-values) Datasheet evidence for analysed part values
- [SYS-021](../site/reference/requirements/system.md#sys-021-unit-cost) Unit cost
- [SYS-022](../site/reference/requirements/system.md#sys-022-orderable-from-a-prototype-shop) Orderable from a prototype shop

<!-- requirements:end -->
