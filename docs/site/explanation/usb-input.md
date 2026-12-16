# USB input

A USB source is not an unlimited supply. A short or a fault on the board must not overload it,
and a discharge on the connector must not destroy the parts behind it.

The current takes this path:

1. It enters at the connector J1 on VBUS.
2. It passes the shunt R22, which lets a meter measure it.
3. It passes the load switch U7, which holds it at its limit.
4. It leaves as the +5 V rail.

The limit of U7 is a fault limit of one value. It does not follow what the source offers.
On a default USB source, only the firmware keeps the current low enough.

The protection parts do nothing in normal use.

Background: [HW-020](repo:docs/requirements/hw.md), [ADR-0035](repo:docs/decisions/ADR-0035-esd-array-usb-c-signal-lines.md).

## Every part of this block

```{include} ../_generated/parts-usb-input.md
```
