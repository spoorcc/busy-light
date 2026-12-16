# LED data

The processor drives 3.3 V signals. The LEDs run from 5 V and compare the data line with a part of
their supply voltage. A buffer on the 5 V rail closes this gap.

The signal takes this path:

1. It leaves the processor, where R11 holds it low while nothing drives it.
2. The buffer U11 repeats it at 5 V.
3. It passes the series resistor R10.
4. It enters the first LED, D17.

Background: [HW-002](repo:docs/requirements/hw.md), [ADR-0004](repo:docs/decisions/ADR-0004-led-type-and-drive.md).

## Every part of this block

```{include} ../_generated/parts-led-data.md
```
