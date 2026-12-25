# Supply detection

A USB-C source says on its CC lines how much current it offers. The processor must know this
before it turns the LEDs up, and it must not trust the answer while the detector is still starting.

```{include} ../_generated/where-supply-detection.md
```

Two signals reach the processor:

- CC_OK_1A5, the level from U1: low means 1.5 A or more. High means the default current.
- HOLD_OK from the supervisor U5: high only after the supply of U1 was valid for a delay.

The first signal reads high when U1 has no supply or when a wire is open. High is the safe level.
The firmware must ignore the signal while HOLD_OK is low.

Background: [HW-021](repo:docs/requirements/hw.md), [ADR-0025](repo:docs/decisions/ADR-0025-u5-supervisor-replacement.md), [ADR-0043](repo:docs/decisions/ADR-0043-load-switch-with-overvoltage-protection.md), [ADR-0036](repo:docs/decisions/ADR-0036-supply-readback-without-a-gate.md).

## Every part of this block

```{include} ../_generated/parts-supply-detection.md
```

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [HW-020](../reference/requirements/hardware.md#hw-020-load-switch-with-soft-start-and-one-fixed-limit) Load switch with soft-start and one fixed limit
- [HW-021](../reference/requirements/hardware.md#hw-021-advertised-current-level-and-supply-valid-readback) Advertised-current level and supply-valid readback
- [SW-009](../reference/requirements/software.md#sw-009-follow-the-hardware-gate-state-and-shed-load-when-the-gate-closes) Follow the hardware gate state and shed load when the gate closes

<!-- requirements:end -->
