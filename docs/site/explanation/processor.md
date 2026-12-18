# Processor

One module holds the processor, the flash memory, the radio and the antenna.
Its USB pins connect to the data lines of the connector.

```{include} ../_generated/where-processor.md
```

At power-up the chip reads some pins to choose how to start. Resistors give these pins a defined level.

See also the [processor pins](../reference/processor-pins.md).

## Every part of this block

```{include} ../_generated/parts-processor.md
```

<!-- requirements:start -->

Vendor-document values are listed, with their source pages and status, in the [evidence register](../reference/evidence-register.md).

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [SYS-024](../reference/requirements/system.md#sys-024-version-and-build-identity) Version and build identity
- [SYS-025](../reference/requirements/system.md#sys-025-host-testable-logic) Host-testable logic
- [SYS-026](../reference/requirements/system.md#sys-026-resource-margin) Resource margin

<!-- requirements:end -->
