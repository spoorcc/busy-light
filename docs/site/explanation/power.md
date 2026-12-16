# Power

The LEDs use 5 V. The radio module and the logic use 3.3 V. The regulator U8 makes the 3.3 V rail
from the +5 V rail.

```{include} ../_generated/where-power.md
```

A linear regulator is small and quiet. The voltage difference of 1.7 V times the current becomes heat.

Background: [ADR-0019](repo:docs/decisions/ADR-0019-3v3-regulator.md).

## Every part of this block

```{include} ../_generated/parts-power.md
```
