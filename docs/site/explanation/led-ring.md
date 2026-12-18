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

<!-- requirements:start -->

Vendor-document values are listed, with their source pages and status, in the [evidence register](../reference/evidence-register.md).

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [HW-001](../reference/requirements/hardware.md#hw-001-led-ring-layout) LED ring layout
- [MECH-015](../reference/requirements/mechanics.md#mech-015-sharp-ends-of-the-light-arcs) Sharp ends of the light arcs
- [NEED-003](../reference/requirements/needs.md#need-003-ring-of-individually-controllable-rgb-leds) Ring of individually controllable RGB LEDs
- [SYS-001](../reference/requirements/system.md#sys-001-status-indicator-ring) Status indicator ring

<!-- requirements:end -->
