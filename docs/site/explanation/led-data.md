# LED data

The processor drives 3.3 V signals. The LEDs run from 5 V and compare the data line with a part of
their supply voltage. A buffer on the 5 V rail closes this gap.

The signal takes this path:

1. It leaves the processor, where R11 holds it low while nothing drives it.
2. The buffer U11 repeats it at 5 V.
3. It passes the series resistor R10.
4. It enters the first LED, D17.

Background: [HW-002](repo:docs/requirements/hw.md), [ADR-0004](repo:docs/decisions/ADR-0004-led-type-and-drive.md).

## Try it

Click a switch to operate it. The slider sets the voltage of a high level on the processor pin.

```{include} ../_generated/sim-led-data.md
```

### Experiment 1: drive the line

1. Click the switch at the processor pin once, to drive the line low.
2. Click it again, to drive the line high.

The voltage at D17_DIN goes from 0 V to 5 V. This shows levels only.
A real LED reads timed pulses, not a steady level.

### Experiment 2: the margin without the buffer

1. Drive the line high.
2. Click the switch "with or without buffer".
3. Move the slider to its lowest value.
4. Compare D17_DIN with THRESHOLD.

Without the buffer a high of 3.3 V is above the threshold on paper. The datasheet minimum of 2.64 V is below it.
With the buffer D17_DIN stays at 5 V. The datasheet minimum is not a worst case over temperature and supply.
At 5.5 V the threshold is 3.03 V. That supply is above the 5.3 V maximum of the LED.

### Experiment 3: at reset

1. Set the switch at the processor pin to the open position. It starts there.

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
