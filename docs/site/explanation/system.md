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

<!-- requirements:start -->

Vendor-document values are listed, with their source pages and status, in the [evidence register](../reference/evidence-register.md).

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [NEED-004](../reference/requirements/needs.md#need-004-show-levels-and-status-from-external-data) Show levels and status from external data
- [NEED-005](../reference/requirements/needs.md#need-005-receive-pushed-events-first-source-jenkins) Receive pushed events (first source: Jenkins)
- [NEED-006](../reference/requirements/needs.md#need-006-poll-a-rest-endpoint-first-source-jenkins-status-api) Poll a REST endpoint (first source: Jenkins status API)
- [SYS-001](../reference/requirements/system.md#sys-001-status-indicator-ring) Status indicator ring
- [SYS-002](../reference/requirements/system.md#sys-002-status-model) Status model
- [SYS-003](../reference/requirements/system.md#sys-003-push-input) Push input
- [SYS-006](../reference/requirements/system.md#sys-006-rest-polling) REST polling

<!-- requirements:end -->
