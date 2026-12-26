# Housing and mounting

The housing holds the board, diffuses the light of the ring, gives access to the USB-C connector and the button, and
mounts the unit. Most of its numbers are working values. The brackets in the requirements mark the values that stay
open until a test sets them.

## Size

[MECH-001](../reference/requirements/mechanics.md#mech-001-housing-size) sets the largest outer dimension of the printed housing with the board fitted, without cable and plug, from
48 mm to 66 mm ([SYS-028](../reference/requirements/system.md#sys-028-size): between the size of a table-tennis ball and a tennis ball).

The model has a diameter of 65.5 mm and a height of 16.5 mm (ADR-0027, round board of 58.5 mm).

## The concept

The owner accepted concept B for the prototype (ADR-0011, 2026-11-07):

- an opaque base;

- one translucent lid, which diffuses the light of the ring ([MECH-002](../reference/requirements/mechanics.md#mech-002-light-diffuser));

- the label in a shallow recess in the underside of the base ([MECH-006](../reference/requirements/mechanics.md#mech-006-label-area));

- a snap-fit lid, with a screw as the fallback.

The prototype is printed in PETG with fused filament printing. The recommendation of the same ADR was ASA for the base,
if the printer can print it. PLA is excluded by the thermal estimate. The lid can be resin if the printed lid fails the
diffusion test (TC-302).

## The USB side

The wall is flat around the connector. The mouth of the connector stands 0.5 mm in front of the flat face, so the
body of the plug stays outside, and a thick plug also fits (ADR-0045). The opening is 10.6 mm x 5.0 mm.

Two solid stops at the other side of the board take the push of the plug. Two solid lips beside the connector and two
spring hooks hold the board down. A key fits in the notch of the board, so the board goes in one way only.

## Back mounting

Each accessory locks on the back with a turn of 30 degrees (ADR-0014, ADR-0045):

- a groove between 16.3 mm and 21.0 mm from the centre, 1.2 mm deep, with lips and solid stops;

- three lugs on the accessory, in one of three positions;

- a release finger in the accessory. Its nub falls behind a face in the base at the end of the turn.

The antenna box allows plastic only (see [radio and antenna](radio-and-antenna.md)). The coupon test decides if the
lips hold, also when they are warm. A dovetail is the fallback.

## The accessories

| Accessory | Parts | Main property |
|---|---|---|
| Screw ring | 1 | Three screws of 4 mm, outside the antenna box in the marked position |
| Desk stand | 4, and a non-slip ring | Face at 40 degrees, turns 150 degrees to each side. The cable goes through the plate in a loose loop |
| Monitor mount | 3 | Edges of 8 mm to 40 mm. It covers 5 mm of the front |

See [how to mount Lumnal](../how-to/mount-lumnal.md). Accessories print without supports, in the position that
`mech/freecad/print_check.py` has for each part. Print the parts of the stand solid: a light stand tips.

## The centre button

The button sits in the centre of the ring. ADR-0026 is accepted for the working direction (2026-11-29). Two options, A
and C, are to be built in the pre-order coupon gate. The choice is made on the measured click travel, click force, arm
stiffness, disc luminance and appearance. The assistant's scores favoured option C (107 against 94), mainly for look and
feel and tolerance to print variation.

Vendor-document values are listed, with their source pages and status, in the [evidence register](../reference/evidence-register.md).

## Requirements

| ID | Subject |
|----|---------|
| [MECH-001](../reference/requirements/mechanics.md#mech-001-housing-size) | Housing size, 48 mm to 66 mm |
| [MECH-002](../reference/requirements/mechanics.md#mech-002-light-diffuser) | Light diffuser |
| [MECH-003](../reference/requirements/mechanics.md#mech-003-antenna-clearance) | Antenna clearance |
| [MECH-004](../reference/requirements/mechanics.md#mech-004-access-to-usb-c-and-button) | Access to USB-C and the button |
| [MECH-005](../reference/requirements/mechanics.md#mech-005-thermal-and-material) | Thermal and material margin |
| [MECH-006](../reference/requirements/mechanics.md#mech-006-label-area) | Label area on the back |
| [MECH-007](../reference/requirements/mechanics.md#mech-007-back-mounting-interface) | Back mounting interface |
| [MECH-015](../reference/requirements/mechanics.md#mech-015-sharp-ends-of-the-light-arcs) | Sharp ends of the light arcs (Approved 2026-11-28) |

The requirements file has the acceptance criteria of each (`docs/requirements/mech.md`).

## How it is checked

- The working dimensions are in one file, `mech/analysis/housing_params.py`. The FreeCAD generators in `mech/freecad/`
  read it, so the numbers are not typed twice. The accessories have `accessory_params.py`.

- `mech/analysis/check_tolerance.py` checks the tolerance stack and the fit ([MECH-004](../reference/requirements/mechanics.md#mech-004-access-to-usb-c-and-button), [MECH-006](../reference/requirements/mechanics.md#mech-006-label-area), [MECH-007](../reference/requirements/mechanics.md#mech-007-back-mounting-interface), [MECH-009](../reference/requirements/mechanics.md#mech-009-pcb-retention-and-reopening)).
  `scripts/ci_mech.sh` runs it in CI.

- `mech/analysis/check_accessories.py` calculates the loads of the plug, the lock, the stand and the monitor mount
  ([MECH-016](../reference/requirements/mechanics.md#mech-016-loads-of-the-usb-cable) to
  [MECH-018](../reference/requirements/mechanics.md#mech-018-monitor-mount)).

- The generators check that no parts overlap, that the board goes in, that each accessory locks, and that the parts
  print without supports.

- `button_light.py` and `light_edge.py` analyse the light. They are analysis only, not measurements.

- `test_*.py` files in `mech/analysis/` test these checks.

## What is not verified

- No housing and no accessory is printed. Strength, feel, noise of the click and fit are not known.

- The test cases TC-302 (diffusion) and TC-305 (thermal and material) have no written procedure yet (`TBD`). This page
  reports no result of either.

- The coupon tests of the bayonet and of the button are gates before an order. This page reports no coupon result.

Background: [ADR-0011](repo:docs/decisions/ADR-0011-housing-concept.md),
[ADR-0014](repo:docs/decisions/ADR-0014-back-mounting-interface.md),
[ADR-0026](repo:docs/decisions/ADR-0026-centre-button-concept.md),
[mechanical requirements](repo:docs/requirements/mech.md) and the
[mechanical analysis](repo:mech/analysis/README.md).

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [MECH-001](../reference/requirements/mechanics.md#mech-001-housing-size) Housing size
- [MECH-002](../reference/requirements/mechanics.md#mech-002-light-diffuser) Light diffuser
- [MECH-003](../reference/requirements/mechanics.md#mech-003-antenna-clearance) Antenna clearance
- [MECH-004](../reference/requirements/mechanics.md#mech-004-access-to-usb-c-and-button) Access to USB-C and button
- [MECH-005](../reference/requirements/mechanics.md#mech-005-thermal-and-material) Thermal and material
- [MECH-006](../reference/requirements/mechanics.md#mech-006-label-area) Label area
- [MECH-007](../reference/requirements/mechanics.md#mech-007-back-mounting-interface) Back mounting interface
- [MECH-009](../reference/requirements/mechanics.md#mech-009-pcb-retention-and-reopening) PCB retention and reopening
- [MECH-015](../reference/requirements/mechanics.md#mech-015-sharp-ends-of-the-light-arcs) Sharp ends of the light arcs
- [MECH-016](../reference/requirements/mechanics.md#mech-016-loads-of-the-usb-cable) Loads of the USB cable
- [MECH-018](../reference/requirements/mechanics.md#mech-018-monitor-mount) Monitor mount
- [NEED-013](../reference/requirements/needs.md#need-013-3d-printed-housing) 3D printed housing
- [NEED-014](../reference/requirements/needs.md#need-014-size-between-a-table-tennis-ball-and-a-tennis-ball) Size between a table-tennis ball and a tennis ball
- [NEED-022](../reference/requirements/needs.md#need-022-mount-the-device-in-different-ways) Mount the device in different ways
- [SYS-028](../reference/requirements/system.md#sys-028-size) Size

<!-- requirements:end -->
