# Radio and antenna

The unit talks over Wi-Fi. Its radio is a pre-certified module, and the board around it sets how far the radio reaches.
This page says what was decided, what is still a gate, and what has not been measured.

## The module

The processor is an ESP32-C3 in a module (ADR-0002, accepted 2026-11-07). The module was chosen because it is the only
candidate that met the cost, the board area and the shop limits together. It runs Zephyr with Wi-Fi access point
support.

The hardware keeps a thin layer around the radio: Wi-Fi, LED output, button, storage and clock. A later change of
module is possible without a redesign of the rest.

The decision applies to the prototype. Its confirmation for production waits for the quote at 1000 units. On
On 2026-12-16 the owner replaced the module by its successor, the N4X variant, because the N4 is not recommended for new
designs. On 2026-12-18 the N4X had no stock at JLCPCB or LCSC, and the owner chose the H4X variant: the same pins and
size, rated to 105 degC. See [sourcing](repo:docs/contributing/sourcing.md).

## The antenna

The antenna and the housing set much of the range, so the board layout is decided in steps (ADR-0003, accepted
2026-11-07):

1. **Option A first.** The module, with its antenna on the board in the centre of the LED ring.

2. **A measurement gate.** Spike 7.2 measures signal strength and packet loss at three distances ([SYS-038](../reference/requirements/system.md#sys-038-wi-fi-range)).

3. **Fallback B,** if option A fails. The module, with a connector and a small antenna on the housing wall.

4. **Option D,** if B also fails. A second board carries the antenna.

Option C, a bare chip with a chip antenna, is a later volume option with its own ADR.

The keep-out for option A comes from the vendor's hardware design guide. The guide's numbers are copied into the design rules before routing.

The datasheet does not say how much the ring reduces the range.

Spike 7.2 compares the module on its development board with the module inside a mock-up of the ring. The mock-up has LEDs, tracks, a ground plane and a printed housing. The pass criterion is proposed: at most 6 dB of extra loss at every distance. The link must stay up at 10 m through one interior wall. The owner confirms the criterion.

No product layout is made before spike 7.2 passes. Spike 7.2 has no result in the repository. The placement reports
of the board therefore keep their antenna findings open, and they say so.

## The housing and the antenna

The housing is part of the radio path:

- [MECH-003](../reference/requirements/mechanics.md#mech-003-antenna-clearance) (antenna clearance) keeps metal and most parts away from the antenna.

- The back mounting of [the housing](housing.md) is plastic only inside the antenna box. Accessories may contain metal
  only outside the 15 mm box (ADR-0014).

## Rules that apply to every radio change

- The module's approval does not cover the product. The antenna, the housing and the software are part of the conformity
  route (see [regulatory](regulatory.md)).

## What is not verified

- No radiated or conducted measurement of the built board exists in the repository.

- The range requirement ([NEED-001](../reference/requirements/needs.md#need-001-provision-over-the-devices-own-access-point), [SYS-001](../reference/requirements/system.md#sys-001-status-indicator-ring)) has no recorded test result.

- No radio approval test is recorded in the repository.

Background: [ADR-0002](repo:docs/decisions/ADR-0002-wifi-platform.md),
[ADR-0003](repo:docs/decisions/ADR-0003-antenna-and-board-topology.md),
[MECH-003](repo:docs/requirements/mech.md) and the
[applicability assessment](repo:docs/regulatory/applicability.md).

<!-- requirements:start -->

Vendor-document values are listed, with their source pages and status, in the [evidence register](../reference/evidence-register.md).

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [HW-005](../reference/requirements/hardware.md#hw-005-antenna-keep-out) Antenna keep-out
- [HW-018](../reference/requirements/hardware.md#hw-018-local-supply-and-layout-rules-around-the-radio-module-and-the-connector) Local supply and layout rules around the radio module and the connector
- [MECH-003](../reference/requirements/mechanics.md#mech-003-antenna-clearance) Antenna clearance
- [NEED-001](../reference/requirements/needs.md#need-001-provision-over-the-devices-own-access-point) Provision over the device's own access point
- [SYS-001](../reference/requirements/system.md#sys-001-status-indicator-ring) Status indicator ring
- [SYS-038](../reference/requirements/system.md#sys-038-wi-fi-range) Wi-Fi range

<!-- requirements:end -->
