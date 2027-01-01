---
hide-toc: true
---

# Lumnal

:::::{container} hero
::::{container} hero-text
:::{container} hero-title
A status light for your desk.
:::
:::{container} hero-lead
Lumnal is a ring of RGB LEDs with one button. It gets its state over Wi-Fi and its power from USB-C.
No hardware exists yet, and most of the firmware is not written.
:::
:::{container} hero-actions
[Try a live circuit](explanation/usb-input.md) [How it fits together](explanation/system.md)
:::
::::
::::{container} hero-art
```{include} _generated/ring.md
```
:::{container} caption
Illustration. The places of the LEDs come from the board file.
:::
::::
:::::

## Look inside

Select a block to learn how it works, or find one part in [Parts and cost](reference/parts.md).

```{include} _generated/board-map-home.md
```

## Find your way

:::::{container} cards
::::{container} card
[Tutorials](tutorials/run-the-firmware.md)

Run the firmware on your PC, without hardware.
::::
::::{container} card
[How-to guides](how-to/connect-jenkins.md)

Show a Jenkins build or your Teams status.
::::
::::{container} card
[Reference](reference/requirements/index.md)

Look up parts, pins, test points, requirements, tests and risks.
::::
::::{container} card
[Explanation](explanation/system.md)

Understand why each circuit is there.
::::
:::::

```{toctree}
:caption: Tutorials
:hidden:

tutorials/run-the-firmware
tutorials/set-up-lumnal
```

```{toctree}
:caption: How-to guides
:hidden:

how-to/connect-jenkins
how-to/teams-status
how-to/update-the-firmware
how-to/mount-lumnal
```

```{toctree}
:caption: Reference
:hidden:

reference/parts
reference/test-points
reference/processor-pins
reference/project-status
reference/requirements/index
reference/tests/index
reference/risk-register
reference/evidence-register
```

```{toctree}
:caption: Explanation
:hidden:

explanation/system
explanation/web-interface-flow
explanation/usb-input
explanation/supply-detection
explanation/power
explanation/processor
explanation/button
explanation/led-data
explanation/led-ring
explanation/test-and-assembly
explanation/radio-and-antenna
explanation/housing
explanation/security
explanation/regulatory
```
