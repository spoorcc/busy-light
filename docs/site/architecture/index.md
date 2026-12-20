# Architecture

This part describes how the Lumnal software is built. It is the design view: the elements of the
system, how they are split into layers, and the decisions behind them. The requirements say what
Lumnal must do; the [requirement pages](../reference/requirements/index.md) hold their text.

:::{admonition} Status
:class: note

The system elements below are a **draft**, not approved. The firmware structure (ports and
adapters) is **proposed** in ADR-0041. The owner decides it.
:::

## System elements

The blocks of the product. Each row is one `ARCH` element of
[docs/architecture/blocks.md](repo:docs/architecture/blocks.md).

![Draft blocks: the phone browser and Jenkins reach the Lumnal module, with its web server, adapters, mapping and display engine.](../../diagrams/generated/plantuml/arch-system-blocks.svg)

*Figure: draft system blocks. Source: [arch-system-blocks.puml](repo:docs/diagrams/plantuml/arch-system-blocks.puml).*

```{include} ../_generated/architecture-blocks.md
```

## Firmware structure

The firmware is C on Zephyr. The power cap and the LED limiter are the first code. Its structure
follows ports and adapters (ADR-0041): the domain and the application know nothing about the
platform. Every external dependency is reached through a port, and an adapter implements the port
on the target.

![Inputs (supply edges, timing tick, and planned operator and status ports) enter the hexagonal core. The core owns its ports: outbound ports for supply state, power-state store, LED frames and device services.](../../diagrams/generated/graphviz/sw-ports-adapters.svg)

*Figure: firmware layers. Source: [sw-ports-adapters.dot](repo:docs/diagrams/graphviz/sw-ports-adapters.dot).*

The rules that follow from the figure:

- Input adapters (the button, the Jenkins poll and push, and today the GPIO edges) call the core through inbound ports. Dashed boxes are planned.
- The domain and the application include no Zephyr header.
- The application reaches the GPIO inputs, the interrupts, the retained store, the watchdog, the
  clock and the log only through the port table.
- The LED frame output has one call site, in `led_out.c` ([SW-011](../reference/requirements/software.md#sw-011-cap-table-and-single-output-point-for-the-led-frames)).
- The requirements behind the structure are [SW-005](../reference/requirements/software.md#sw-005-raise-the-current-limit-only-after-a-stable-advertised-current-reading) to [SW-011](../reference/requirements/software.md#sw-011-cap-table-and-single-output-point-for-the-led-frames) in the
  [software requirements](../reference/requirements/index.md).

Code and tests: [sw/app/src](repo:sw/app/src), [sw/app/tests](repo:sw/app/tests). Design record:
[plan 30](repo:docs/plans/30-firmware-ports-and-adapters.md).

## Decisions

Each significant choice is an architecture decision record (ADR). A record is not changed once it
is accepted; a new record replaces it.

```{include} ../_generated/architecture-decisions.md
```

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [SW-005](../reference/requirements/software.md#sw-005-raise-the-current-limit-only-after-a-stable-advertised-current-reading) Raise the current limit only after a stable advertised-current reading
- [SW-011](../reference/requirements/software.md#sw-011-cap-table-and-single-output-point-for-the-led-frames) Cap table and single output point for the LED frames

<!-- requirements:end -->
