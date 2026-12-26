# Sourcing

This folder answers four questions about each part of the board: what is it, where can you buy it, what does it cost, and what can replace it.

**To look something up**, open the page [Parts and cost](../docs/site/reference/parts.md) of the documentation site. It shows this folder as a dashboard, and each build of the site makes it again.
**To change something**, edit the files here. Nobody edits the page.

Decision: [ADR-0037](../docs/decisions/ADR-0037-sourcing-folder-and-part-records.md). Background and rules: [Sourcing guide](../docs/contributing/sourcing.md).

## How the files work together

```mermaid
flowchart LR
  avl["avl/<br>33 part records"] --> market["sourcing_market.py<br>reads the shop pages"]
  alt["alternates.yaml<br>candidates"] --> market
  market --> snap["snapshots/market-DATE.json"]
  board["KiCad board"] --> page["Parts and cost page"]
  avl --> page
  alt --> page
  snap --> page
  fees["shop-fees.yaml"] --> page
  avl --> status["supplier_status.py"]
  snap --> status
  mat["material-statements.yaml"] --> status
  status --> tf["Technical file, row 07"]
```

## What each file holds

| File | Holds | Who writes it |
|---|---|---|
| [avl/](avl/) | One record for each part: maker, part number (MPN), order numbers, lifecycle. 33 records | A person, together with the part change |
| [alternates.yaml](alternates.yaml) | Candidates that can perhaps replace a part, with the check that comes first. For a part with no candidate: the reason | A person |
| [shop-fees.yaml](shop-fees.yaml) | Fees of the assembly shop, with source and date | A person |
| [material-statements.yaml](material-statements.yaml) | What the pages of the makers say about RoHS and REACH | A person |
| [suppliers/](suppliers/) | One record for each shop: role, facts, and what was not read | A person |
| [waivers/](waivers/) | Missing order numbers and owner waivers. The order check reads them | Only the owner |
| [snapshots/](snapshots/) `market-DATE.json` | Stock, prices and RoHS mark of every part and candidate on one day | `scripts/sourcing_market.py` |
| [snapshots/](snapshots/) `sourcing-check-DATE.md` | The order check of the parts list on one day | `scripts/sourcing_check.py` |

Elsewhere: datasheet facts are in `hw/evidence/parts/`, supply risks in `docs/risk/risk-register.md`, and the order steps in `docs/verification/bring-up-procedure.md` (draft).

## Get new prices and stock

1. Run `python3 -I scripts/sourcing_market.py`. It reads each public part page once, about one page per second for each shop.
2. Run `python3 -I scripts/supplier_status.py`.
3. Read the difference with `git diff`.
4. Commit the new snapshot and the status list together.

The page uses the newest snapshot. When a page of a used part cannot be read, the build of the site stops. It never shows a guess.

## Before an order

1. Get new prices and stock, as above.
2. Run `scripts/sourcing_check.py` and keep its report in `snapshots/`.
3. Compare the total with the quote of the shop. The page is an estimate.

## Change a part

1. Get the decision of the owner. A replacement for sourcing reasons always needs one (HW-028).
2. Read the datasheet, and record its facts in `hw/evidence/parts/`.
3. Change the record in `avl/` in the same change as the part.
4. Update its entry in `alternates.yaml`.
5. Run `python3 -I scripts/check_sourcing.py`.

## Add a candidate

Add an entry below the name of the part record in `alternates.yaml`:

| Field | Meaning |
|---|---|
| `mpn`, `lcsc` | Full part number, and the LCSC number of exactly that part |
| `relation` | `same-part` (other version), `same-name` (other maker), `equal-rating`, or `similar` |
| `status` | `lead`, or `not-suitable` with the reason. There is no status "approved" |
| `check` | What a person must check first |

A test compares each part number with the name on the shop page, so a wrong order number is found.

## Add a part or a shop

- **Part:** make one file in `avl/`. `record_file_name` in `scripts/avl.py` gives the file name. Each shop in `order_numbers` needs a shop record. The lifecycle is `unknown` until you have a source and a date.

- **Shop:** copy a file in `suppliers/` and fill every field. Write what you did not read in `not_read`.

## What is checked

| Check | Finds | Runs |
|---|---|---|
| `scripts/check_sourcing.py` | A symbol without a record, a field that differs from its record, a record that is not used, a lifecycle older than 90 days | CI, offline |
| `scripts/tests/test_sourcing_market.py` | A part with no candidate and no reason, a wrong order number | Tests, offline |
| `scripts/tests/test_docs_bom.py` | A part on the board that the page does not show | Tests, offline |
| `scripts/supplier_status.py --check` | A status list that is older than its sources | Tests, offline |
| `scripts/sourcing_check.py` | No stock, or a part number that differs at the shop | By hand, online |
