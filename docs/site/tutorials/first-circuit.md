# Your first circuit simulation

In this tutorial you predict what two circuits of the board do, and then you check your prediction.
You need only a browser. Allow about 10 minutes.

## Predict a short circuit

1. Open [USB input](../explanation/usb-input.md).

2. Guess the current that flows when the +5 V rail is shorted. Write it down.

3. Set *Short circuit* to **On** below the circuit.

4. Read **Current drawn**.

The current stops at the limit of the load switch, not at what a wire could carry.
Set *Short circuit* to **Off** again.

## Predict the LED data level

1. Open [LED data](../explanation/led-data.md).

2. Guess the voltage at the first LED when the processor drives a high level.

3. Set *Processor pin* to **High**.

4. Read **At the first LED**.

The buffer makes 5 V from 3.3 V.

## Next step

Do the experiments on both pages, then read [how the system fits together](../explanation/system.md).
