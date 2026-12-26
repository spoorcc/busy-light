---
hide-toc: true
---

# Parts and cost

Start here to find any part on the board: what it does, where it sits, what it costs, and what can replace it.

```{include} ../_generated/bom-date.md
```

```{include} ../_generated/bom-dashboard.md
```

## How to read this page

- **Candidate in stock.** At least one other part number can perhaps do the same work, and a shop has it.

- **No candidate in stock.** The board depends on this one part number, or the candidate is not in stock.

- **Low stock.** The shop has less than ten times the number that the order needs.

A candidate is a lead. Nobody has approved it, and each one names the check that comes first. The project owner decides each part change.

## Cost of an order

This is an estimate from public prices, not a quote.

```{include} ../_generated/bom-cost.md
```

The shop can ask no feeder fee for some extended parts. The part pages do not show which parts those are, so the estimate counts the fee for each extended part.

## All parts in tables

```{raw} html
<p><a class="reference" href="../_static/lumnal-bom.csv" download>Download the list as CSV</a></p>
<details class="values"><summary>Show the tables</summary>
```

```{include} ../_generated/bom-table.md
```

```{raw} html
</details>
```

## Where the data comes from

| Data | Source |
|------|--------|
| Place, outline and solder joints | [Board file](repo:hw/kicad/board/lumnal.kicad_pcb) |
| Maker, part number, order number, lifecycle | [Part records](repo:sourcing/README.md) |
| Candidates and their checks | [Candidates file](repo:sourcing/alternates.yaml) |
| Stock and price | The newest [market snapshot](repo:sourcing/README.md) |
| Assembly fees | [Shop fees](repo:sourcing/shop-fees.yaml) |

The page is made again at each build of the site. One command reads new prices: `python3 -I scripts/sourcing_market.py`.
