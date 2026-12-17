# LED ring

All 36 LEDs are on one data line. Each LED takes the first colour value that reaches it and passes
the rest on. The firmware thus sends one value for each LED, in chain order.

```{include} ../_generated/where-led-ring.md
```

The chain order in the netlist is:

1. D17 to D32
2. D1 to D16
3. D33 to D36, the four LEDs under the centre button

A dark LED still draws a small current. Each LED has its own capacitor.

Background: [HW-001](repo:docs/requirements/hw.md), [ADR-0027](repo:docs/decisions/ADR-0027-split-led-ring.md).

## Every part of this block

```{include} ../_generated/parts-led-ring.md
```
