# How the system fits together

Power and data come in through one USB-C connector. The board measures what the source offers,
protects the source, makes 3.3 V for the radio module, and drives 36 LEDs.

Point at a block to find it on the board. Select it to read how it works.

```{include} ../_generated/board-map.md
```

## Power and signals

![Power runs from the connector through the shunt and the load switch to the LEDs and the regulator. Data lines join the detector, the module, the buffer and the LEDs.](../../diagrams/generated/plantuml/hw-power-signal-path.svg)

*Figure: power (solid) and signals (dashed). Source: [hw-power-signal-path.puml](repo:docs/diagrams/plantuml/hw-power-signal-path.puml).*

Every part of the netlist is in exactly one of these pages.
