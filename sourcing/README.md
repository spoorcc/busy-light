# Sourcing

Where the sourcing information of the product is, and how to add or change it. Decision: [ADR-0037](../docs/decisions/ADR-0037-sourcing-folder-and-part-records.md). Plan: [plan 26](../docs/plans/26-sourcing-discipline.md).

## Index

| Kind of information | Where | Notes |
|---|---|---|
| Shop records (one file per shop: role, status, sourced facts, what was not read) | [suppliers/](suppliers/) | `jlcpcb`, `lcsc`, `mouser`, `digikey`, `pcbway` |
| Part records (manufacturer, MPN, order number per shop, lifecycle) | [avl/](avl/) | 34 records of the used symbol values; one file per value or value and footprint |
| Dated stock and price snapshots | [snapshots/](snapshots/) | Reports of the live check and of the browser checks, with their date |
| Owner waivers and missing order numbers | [waivers/](waivers/) | Only the owner adds lines; the order check reads them |
| Datasheet facts of each part | `hw/evidence/parts/` | Source of each part fact; the U10 package difference is noted there |
| Supplier declarations | `docs/regulatory/technical-file/07-supplier-declarations/` | Regulatory evidence, not a sourcing source |
| Order package scripts | `scripts/fab.sh`, `scripts/fab_check.py` | Build the order files and run the order checks |
| Fields copied to the board | `hw/kicad/gen/pcb_sourcing.py` | Copies part fields into the board |
| Live check of the BOM against the shop pages | `scripts/sourcing_check.py` | Writes its snapshot to `snapshots/` |
| Second sources and alternates | `docs/verification/reports/second-sources-2026-12-16.md`, `second-sources-2026-12-18.md` | Leads only until an owner decision approves them |
| Supply risks | `docs/risk/risk-register.md` | Single-source and withdrawn parts |
| Order steps | `docs/verification/p1-bring-up-procedure.md` | |
| Design rules for the BOM | `docs/standards/design-hw.md` (section 5), HW-008, SYS-021, SYS-022 | |

## Process

- Change a part and its part record in the same change.
- A lifecycle state other than `unknown` needs a date and a source.
- Replacing a part for sourcing reasons needs an owner decision and part evidence.
- Before an order, run the live check and keep its snapshot in `snapshots/`.
- A shop fact needs its date and its source. A fact read from a model-made summary is marked `verified: "false"`.

## Check

`python3 -I scripts/check_sourcing.py` checks the stored schematic against the records, offline (CI job `python-tools`):
every populated symbol has one record, its `MPN`, `Manufacturer` and `LCSC` fields equal the record, every record is used,
`nrnd` and `eol` parts name an accepted decision, and named sources exist. A lifecycle that is `unknown` or older than 90 days
gives one warning line. It does not check shop stock or prices: run `scripts/sourcing_check.py` for those, before an order.

## Add a shop

Copy the fields of an existing file in `suppliers/`. The file name is the shop name, the `name` field is the same. Fill every field; use `not_read` for what was not read.

## Add a part

Create one file in `avl/` named by the slug rule (`scripts/avl.py`, `record_file_name`): the key is the symbol Value text, and a footprint record also names the footprint without its library. Every shop named in `order_numbers` needs a shop record. Lifecycle is `unknown` unless a source and a date are known. The schematic generator reads the records; the loader fails closed, so a bad record stops the build.
