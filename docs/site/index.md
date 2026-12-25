---
hide-toc: true
---

# Lumnal

:::::{container} hero
::::{container} hero-text
:::{container} eyebrow
A Wi-Fi status ring · design phase
:::
:::{container} hero-title
A quiet object that glows.
:::
:::{container} hero-lead
Lumnal is a ring of RGB LEDs with one button, powered over USB-C. See how every part of it works,
and try the circuits in your browser.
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

:::::{container} facts
::::{container}
**36**
RGB LEDs on one data line
::::
::::{container}
**1**
button, in the centre
::::
::::{container}
**58.5 mm**
round, two-layer board
::::
::::{container}
**USB-C**
for power and data
::::
:::::

No hardware exists yet, and most of the firmware is not written.

## Look inside

Point at a block to find it on the board. Select it to learn how it works.

Looking for one part? [Parts and cost](reference/parts.md) shows each part on the board, its price and what can replace it.

```{include} _generated/board-map-home.md
```

## Find your way

:::::{container} cards
::::{container} card
[Tutorials](tutorials/set-up-lumnal.md)

Follow a lesson from start to finish.

Preview: [set up Lumnal on your Wi-Fi network](tutorials/set-up-lumnal.md), with pictures of the setup page.
::::
::::{container} card
[How-to guides](how-to/connect-jenkins.md)

Use the device: show a Jenkins build, or show your Teams status.
::::
::::{container} card
[Reference](reference/requirements/index.md)

Look up a fact: every part with its price and its candidates, test points, processor pins, the requirements, the risks, the evidence, the project status.
::::
::::{container} card
[Explanation](explanation/system.md)

Understand why each circuit is there.
::::
:::::

```{toctree}
:caption: Tutorials
:hidden:

tutorials/set-up-lumnal
```

```{toctree}
:caption: How-to guides
:hidden:

how-to/connect-jenkins
how-to/teams-status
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
