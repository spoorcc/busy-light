# USB input

A USB source is not an unlimited supply. A short or a fault on the board must not overload it,
and a discharge on the connector must not destroy the parts behind it.

```{include} ../_generated/where-usb-input.md
```

The current takes this path:

1. It enters at the connector J1 on VBUS.
2. It passes the shunt R22, which lets a meter measure it.
3. It passes the load switch U7, which holds it at its limit.
4. It leaves as the +5 V rail.

The limit of U7 is a fault limit of one value. It does not follow what the source offers.
On a default USB source, only the firmware keeps the current low enough.

The protection parts do nothing in normal use.

Background: [HW-020](repo:docs/requirements/hw.md), [ADR-0035](repo:docs/decisions/ADR-0035-esd-array-usb-c-signal-lines.md).

## Try it

The upper half of the drawing is the current path. The lower half is what the processor reads.
Use the controls below the circuit. The values on the right change at once.

```{include} ../_generated/sim-usb-input.md
```

### Experiment 1: who stops an overload?

1. Look at *Source offers*. It starts at **Default USB**.
2. Set *Heavy load* to **On**.

About 1.45 A flows. The load switch U7 does not stop it, because its limit is higher.
The same current flows when the source offers 1.5 A. On a default source this overloads the source.
Only the firmware can prevent this, and that firmware has not run on hardware.

### Experiment 2: a short circuit

**WARNING: Do not short a real board.** A real short circuit makes parts hot.

1. Set *Short circuit* to **On**.

The current rises only to the limit of U7. The model shows one steady value inside the analysed range.
A real TPS2553 behaves differently. It has a short current peak, heats up, turns off and tries again.
It also reports a fault, and the +5 V and 3.3 V rails drop.

### Experiment 3: what the processor reads

1. Read **CC_OK**.
2. Set *Source offers* to **1.5 A**.
3. Read **CC_OK** again.
4. Set *Detector supply* to **Lost**.

CC_OK is low for a default source and high for a source that offers 1.5 A.
With the detector supply lost, HOLD_OK goes low and CC_OK does not change.
The processor must then ignore CC_OK. This control acts on U5 only, not on the supply of U1.

The model leaves out: the delay of U5, the 3 A level, surges, discharges and heat.

## Where the values of the simulation come from

```{include} ../_generated/sources-usb-input.md
```

The simulation is not verification evidence. The behaviour of each IC in it is our own simple substitute.

## Every part of this block

```{include} ../_generated/parts-usb-input.md
```

<!-- requirements:start -->

Vendor-document values are listed, with their source pages and status, in the [evidence register](../reference/evidence-register.md).

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [HW-003](../reference/requirements/hardware.md#hw-003-usb-c-power-input) USB-C power input
- [HW-010](../reference/requirements/hardware.md#hw-010-hardware-current-limit-on-the-usb-input) Hardware current limit on the USB input
- [HW-020](../reference/requirements/hardware.md#hw-020-load-switch-with-soft-start-and-one-fixed-limit) Load switch with soft-start and one fixed limit
- [HW-025](../reference/requirements/hardware.md#hw-025-ground-reference-under-the-usb-data-pair) Ground reference under the USB data pair
- [SW-008](../reference/requirements/software.md#sw-008-tolerance-of-power-delivery-traffic-and-source-changes-on-the-cc-line) Tolerance of Power Delivery traffic and source changes on the CC line

<!-- requirements:end -->
