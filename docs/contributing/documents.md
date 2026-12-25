# Project documents

The repository holds the controlled documents. These links show them as they were when this site was built.
Each document states its own status. A draft is not approved.

| Subject | Document |
|---------|----------|
| Needs | [needs](../requirements/needs.md) |
| System requirements | [system](../requirements/system.md) |
| Hardware requirements | [hardware](../requirements/hw.md) |
| Software requirements | [software](../requirements/sw.md) |
| Mechanical requirements | [mechanics](../requirements/mech.md) |
| Architecture | [blocks](../architecture/blocks.md) |
| Risks | [risk register](../risk/risk-register.md) |
| Process | [process](../process/README.md) |
| Board state and open points | [board notes](../../hw/kicad/board/README.md) |
| Datasheet claims | [part evidence](../../hw/evidence/README.md) |
| Licences | [licence map](../../LICENSE.md) |

## Names and links

Each thing has one name. The site makes every link from these names at each build. Do not write such a link by hand.

| Thing | Name | Example | Its address on the site |
|-------|------|---------|-------------------------|
| Requirement, risk, test case | kind and number | `HW-020`, `RISK-044`, `TC-217` | its heading on the page of its kind |
| Decision | `ADR-` and number | `ADR-0043` | the file in the repository |
| Place on the board | the reference in the schematic | `U7` | `reference/parts.html#part-U7` |
| Line of the parts list | the file name in `sourcing/avl/` | `tps25200` | `reference/parts.html#part-tps25200` |
| Datasheet facts of a part | `part.key` in `hw/evidence/parts/` | `TPS25200` | `reference/evidence-register.html#tps25200` |
| One datasheet fact | the key, a dot and the parameter | `TPS25200.ilim_formula` | its row in the evidence register |

The **manufacturer part number** joins them. The part record and the evidence file both have it.

- The evidence file of a fitted part is the one with the longest part number that starts the ordered part number.

- A requirement, decision, risk or test belongs to a part when its text names the part. Write the part number, not only `U7`: references can change.

- "On the board" in the evidence register comes from the parts list. The fields `selection` and `used_in` of an evidence file are notes and do not appear on the site.

The build stops if a chip, an LED, a protection part, the switch or the connector has no evidence file, or if two files match.
`scripts/docs_links.py` holds these rules. `scripts/tests/test_docs_links.py` checks them.

To add a part: add its record in `sourcing/avl/` and its facts in `hw/evidence/parts/`. The links follow.
