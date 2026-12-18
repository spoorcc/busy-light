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

<!-- requirements:start -->

Vendor-document values are listed, with their source pages and status, in the [evidence register](../reference/evidence-register.md).

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [HW-004](../reference/requirements/hardware.md#hw-004-power-budget-and-supply-margin) Power budget and supply margin
- [HW-013](../reference/requirements/hardware.md#hw-013-thermal-limit-in-the-closed-housing-at-the-top-current-step) Thermal limit in the closed housing at the top current step
- [HW-014](../reference/requirements/hardware.md#hw-014-capacitance-of-the-5v-rail) Capacitance of the +5V rail
- [HW-015](../reference/requirements/hardware.md#hw-015-capacitance-on-vbus-before-the-current-limit-switch) Capacitance on VBUS before the current-limit switch
- [SYS-020](../reference/requirements/system.md#sys-020-power) Power

<!-- requirements:end -->
