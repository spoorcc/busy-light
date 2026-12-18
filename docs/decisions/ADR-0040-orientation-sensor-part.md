# ADR-0040: Orientation sensor part and interrupt line

- **Status:** Accepted (owner, Ben Spoor, 2026-12-18, chat answer "Approve, use lis2dw, and a interrupt line"; recorded by the assistant, `docs/journal/2026-12-18-hw-011-approval.md`)
- **Date:** 2026-12-18
- **Deciders / reviewers:** Ben Spoor (owner). No goldfish review has been run on this ADR.
- **Related:** HW-011, SYS-047, HW-008, HW-004, HW-005, HW-026, ADR-0014, ADR-0018, RV-021 (finding on unconnected GPIO1 and GPIO4), `hw/evidence/parts/lis2dw12.yaml`, `hw/evidence/parts/bma400.yaml`

## Context and problem

HW-011 asks for a 3-axis accelerometer on the I2C pins that ADR-0018 reserved (GPIO1 and GPIO4). Two candidates were read
from their datasheets on 2026-12-18 (LIS2DW12, BMA400). The owner asked for the LIS2DW12 and an interrupt output to a
processor input. This ADR records that choice and its trade-offs; it does not set the pin numbers, the pull-up values or the
address strap, which belong to the schematic change.

Facts read (unverified, `hw/evidence/parts/`):
- LIS2DW12: 1.62 to 3.6 V; 1 uA typical at 12.5 Hz ODR and 0.38 uA at 1.6 Hz (low-power mode 1, 1.8 V); ±2/4/8/16 g; I2C; CS must be tied high for I2C.
- BMA400: 1.72 to 3.6 V; 800 to 1200 nA low-power current by setting; ±2/4/8/16 g; I2C or SPI; 2 x 2 mm LGA.

Both meet the current limit of HW-011 by a wide margin. Both meet the range.

## Decision criteria

| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Range at least ±2 g, I2C, interrupt output available | 5 | HW-011 |
| Average current at most 0.2 mA with margin | 4 | HW-011, HW-004 |
| Part cost at most EUR 0.5 at 10 units (bracketed, open) | 4 | HW-011, HW-008 |
| Stock and lifecycle at the shop of the order | 4 | HW-008, HW-026, HW-028 |
| Datasheet facts available and checkable | 3 | HW-012 |
| Package fits the board outline and the keep-out | 3 | HW-005, MECH-001 |

## Alternatives considered

### A. LIS2DW12 with an interrupt output (chosen)
Pros: the lowest current at the rates needed; a clear interrupt output (INT1 or INT2) that the processor can use; I2C well documented;
the datasheet is in hand. Cons: the snapshot prices (2026-12-18) are about USD 0.6 to 0.9 at small quantity and about USD 0.57 at 1000 units,
which is not clearly inside EUR 0.5 at 10 units; the part is Extended on JLCPCB; the LCSC snapshots disagree on stock (0 to 6,850).

### B. BMA400 with an interrupt output
Pros: same range and interface; 2 x 2 mm LGA; Bosch datasheet in hand. Cons: the snapshot prices are higher (about USD 1.35 to 3.36,
depending on the shop and the snapshot); one LCSC page shows a "not recommended for new designs" notice, a lifecycle risk for a product that must be sold for years.

### C. LIS2DW12 without an interrupt, polled over I2C
Pros: one pin less. Cons: the processor must poll, which costs wake-ups and power; the owner asked for the interrupt line.
It stays possible later if the pin is needed elsewhere.

### D. No sensor (drop HW-011)
Pros: no cost, no pins. Cons: SYS-047 needs the direction of gravity for the level mode and for hanging use (ADR-0014); the owner
approved the sensor as a product feature.

## Decision

Use the LIS2DW12 (MPN LIS2DW12TR, LCSC C189624 at the snapshot date) and route one interrupt output (INT1 or INT2) to a free
processor input. The processor pins for I2C and the interrupt, the pull-up values and the address strap are decided in the
schematic change (plan to follow, through the design process). The order cannot start until the cost, the stock and the
lifecycle are checked again on the day of the order (HW-008, HW-028).

## Consequences

- The schematic must stop using GPIO1 and GPIO4 as no-connect and use one more processor pin for the interrupt (GPIO3 is free
  today; to be confirmed in the schematic change). The firmware must set the pins until the sensor exists (RV-021).
- The PCB must place the sensor away from the antenna strip (HW-005) and with its axes fixed to the ring (HW-011). Placement and routing follow the PCB flow.
- The BOM gains one part and its pull-ups and capacitor. A part record in `sourcing/avl/` is needed when the symbol is in the schematic (ADR-0037).
- The cost bracket of HW-011 (EUR 0.5 at 10 units) is not met by the snapshot prices. The owner decides whether to raise the bracket,
  accept the price, or change the part; the bracket stays open until measured or quoted.

## Verification and revisit

- Revisit when a 10-unit quote (or an order price on the day) and the LCSC and JLCPCB stock are read.
- Revisit when the datasheet values are checked by a second reader (`hw/evidence/parts/lis2dw12.yaml`, status unverified).
- TC-211 (HW-011) is the verification of the functional requirement; it has not run.

## Critical review notes

- The part choice rests on datasheet values not yet checked by a second reader and on snapshot prices that disagree.
- The bracketed values of HW-011 (angle error, current, cost) are working figures, not derived from the part's data.
