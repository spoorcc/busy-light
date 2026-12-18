# LED data

The processor drives 3.3 V signals. The LEDs run from 5 V and compare the data line with a part of
their supply voltage. A buffer on the 5 V rail closes this gap.

```{include} ../_generated/where-led-data.md
```

The signal takes this path:

![The processor sends a 3.3 V data signal to the buffer U11, which repeats it at 5 V. The signal passes the series resistor R10 and enters the first LED, D17. The resistor R11 holds the line low while nothing drives it.](../../diagrams/generated/mermaid/hw-led-data-path.svg)

*Figure: the data path. Source: [hw-led-data-path.mmd](repo:docs/diagrams/mermaid/hw-led-data-path.mmd).*

Background: [HW-002](repo:docs/requirements/hw.md), [ADR-0004](repo:docs/decisions/ADR-0004-led-type-and-drive.md).

## Data protocol

The line carries one wire of pulses. Each bit has a high pulse, then a low pulse. The length of the high pulse sets the bit value.
A 0 has a short high pulse. A 1 has a long high pulse. Both bits end with a low pulse.

![Two bit shapes and a frame of bits 1, 0, 1, then a reset low. A 1 has a long high pulse, a 0 a short one. The line stays low to reset.](../../diagrams/generated/wavedrom/led-data-bits.svg)

*Figure: the bit shapes. Each tick is 0.1 µs. The pulse lengths in the figure lie inside the limits of the table below. They are not settings of a device.*

| Part of a bit | Minimum | Maximum |
|---------------|---------|---------|
| High pulse of a 0 | 0.22 µs | 0.38 µs |
| High pulse of a 1 | 0.58 µs | 1 µs |
| Low pulse of a 0 | 0.58 µs | 1 µs |
| Low pulse of a 1 | 0.58 µs | 1 µs |
| One bit period (high and low) | 1.25 µs | not limited in the datasheet |
| Reset (low between frames) | 280 µs | not limited in the datasheet |

The limits come from the [datasheet record of the LED](repo:hw/evidence/parts/ws2812b-2020-v6.yaml). The record is not yet checked against a copy of the manufacturer datasheet.

Each LED takes 24 bits for its colour: 8 bits for each of the three channels, so 256 levels per channel. The first LED takes the first 24 bits and passes the rest on at its data output. The order of the three channels inside the 24 bits is not yet in the record. It must be confirmed before the firmware is written.

After the last bit, the line stays low for at least 280 µs. The LEDs then show the new frame.

## Try it

Use the controls below the circuit. The values on the right change at once.

```{include} ../_generated/sim-led-data.md
```

### Experiment 1: drive the line

1. Set *Processor pin* to **Low**.
2. Set *Processor pin* to **High**.

The voltage at the first LED goes from 0 V to 5 V. This shows levels only.
A real LED reads timed pulses, not a steady level.

### Experiment 2: the margin without the buffer

1. Set *Processor pin* to **High**.
2. Set *Signal path* to **Without buffer**.
3. Move *Voltage of a high on the pin* to its lowest value.
4. Read what the first LED reads.

Without the buffer a high of 3.3 V is above the threshold on paper. The datasheet minimum of 2.64 V is below it.
With the buffer the LED input stays at 5 V. The datasheet minimum is not a worst case over temperature and supply.
At 5.5 V the threshold is 3.03 V. That supply is above the 5.3 V maximum of the LED.

### Experiment 3: at reset

1. Set *Processor pin* to **Open (reset)**. It starts there.

LED_DATA is at 0 V, because R11 holds the line low. Without R11 the level would be undefined.

The requirement for this buffer, [HW-002](repo:docs/requirements/hw.md), is a draft.
Its reason assumes a higher LED threshold than the datasheet claim of the fitted LED.

## Where the values of the simulation come from

```{include} ../_generated/sources-led-data.md
```

The simulation is not verification evidence. The behaviour of each IC in it is our own simple substitute.

## Every part of this block

```{include} ../_generated/parts-led-data.md
```

<!-- requirements:start -->

Vendor-document values are listed, with their source pages and status, in the [evidence register](../reference/evidence-register.md).

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [HW-002](../reference/requirements/hardware.md#hw-002-led-data-drive) LED data drive
- [NEED-003](../reference/requirements/needs.md#need-003-ring-of-individually-controllable-rgb-leds) Ring of individually controllable RGB LEDs

<!-- requirements:end -->
