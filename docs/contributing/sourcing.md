# Sourcing

Sourcing is the work of knowing where each part comes from. For each part of the board the project needs these facts:
the manufacturer and the manufacturer part number (MPN), an order number at a shop, the lifecycle state, the stock and
the price, and a second source or a recorded reason why there is none.

The project keeps these facts with a date and a source. Stock and price change, so a value is a snapshot of one day.

## Where the facts are

The folder `sourcing/` holds the facts. Its [README](../../sourcing/README.md) lists each file and gives the steps to
refresh prices, add a candidate and change a part. The site page [Parts and cost](../site/reference/parts.md) shows
the facts on the board.

The page is generated, so a fact has one place only:

- the board file gives the parts, their place and their solder joints;

- the part records give the maker, the part number and the lifecycle;

- the candidates file gives what can perhaps replace a part;

- the newest market snapshot gives stock and price, with its date.

## The rule the project follows

The design standard for hardware (`docs/standards/design-hw.md`, section 5) asks for each line of the bill of materials:

- the MPN and the manufacturer;

- a lifecycle state that is not NRND (not recommended for new designs) and not EOL (end of life);

- at least two sources, or a recorded risk acceptance (`RISK-nnn`);

- the alternates that could replace the part.

## Where the project stands, 2026-12-25

- **Stock.** All 33 parts have stock at JLCPCB for 5 boards. The lowest numbers are R26 (384), U5 (490) and U1 (1009).
  See the [check of this day](../../sourcing/snapshots/sourcing-check-2026-12-25.md).

- **Second sources.** 21 parts have a candidate with stock. 12 parts have none: C1, C5, J1, R21, R26, R30, R_ILIM1, R_SU1,
  SW1, U1, U8 and U9. [RISK-061](../risk/risk-register.md) covers a part that stops a build.

- **Candidates are leads.** No candidate is approved. Each one names the check that comes first.

- **Lifecycle.** All records say `active`, with a date and a source. For six Texas Instruments parts the source is the page of the
  maker. For most other parts it is a shop page, which is weaker evidence.

- **Not checked.** The distributors Mouser and DigiKey were not read on this day. Their last report is
  [second sources, 2026-12-16](../verification/reports/second-sources-2026-12-16.md).

These are facts of the record, not a claim about the board.

## How to read the cost estimate

The estimate adds four things: the parts at the price step of the order, a feeder fee for each extended part, the fixed
fees, and the solder joints. The fees are in `sourcing/shop-fees.yaml` with their source.

A small order pays mostly fees. A basic part has no feeder fee, so a change to a basic part can save more than a cheaper
part. The estimate does not contain the bare board, its surface finish, shipping or import tax.

## Limits

- Stock and price are evidence with a date, not a gate. An old snapshot does not stop an order.

- A shop is chosen by an ADR after a real quote.

- Only public data is stored. No account data and no order numbers of past purchases.

- The scripts read public part pages. They do not use the internal interfaces of a shop.

## Who decides

The owner decides part changes, lifecycle decisions and the choice of shop. The assistant finds the facts and records
the dates and sources. The decision about this structure is [ADR-0037](../decisions/ADR-0037-sourcing-folder-and-part-records.md).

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
