# How the system fits together

Power and data come in through one USB-C connector. The board measures what the source offers,
protects the source, makes 3.3 V for the radio module, and drives 36 LEDs.

![Power runs from the connector through the shunt and the load switch to the LEDs and the regulator. Data lines join the detector, the module, the buffer and the LEDs.](../../diagrams/generated/plantuml/hw-power-signal-path.svg)

*Figure: power (solid) and signals (dashed). Source: [hw-power-signal-path.puml](repo:docs/diagrams/plantuml/hw-power-signal-path.puml).*

| Block | Question it answers |
|-------|---------------------|
| [USB input](usb-input.md) | How does 5 V get in, and what limits the current? |
| [Supply detection](supply-detection.md) | How much may the board draw from this source? |
| [Power](power.md) | Where does 3.3 V come from? |
| [Processor](processor.md) | What runs the product, and how does it start? |
| [Button](button.md) | How does a press reach the processor? |
| [LED data](led-data.md) | How does a 3.3 V signal drive 5 V LEDs? |
| [LED ring](led-ring.md) | How do 36 LEDs share one data line? |
| [Test and assembly](test-and-assembly.md) | How can the board be measured? |

Every part of the netlist is in exactly one of these pages.
