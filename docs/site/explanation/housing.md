# Housing and mounting

The housing holds the board, diffuses the light of the ring, gives access to the USB-C connector and the button, and
mounts the unit. Most of its numbers are working values. The brackets in the requirements mark the values that stay
open until a test sets them.

## Size

MECH-001 sets the largest outer dimension of the printed housing with the board fitted, without cable and plug, from
48 mm to 66 mm (SYS-028: between the size of a table-tennis ball and a tennis ball).

The working values in the analysis are a diameter of 53.0 mm and a height of 16.5 mm, or 17.45 mm with feet. They
are redone for horizontal and vertical mounting (MECH-001 rationale).

## The concept

The owner accepted concept B for the prototype (ADR-0011, 2026-11-07):

- an opaque base;

- one translucent lid, which diffuses the light of the ring (MECH-002);

- the label in a shallow recess in the underside of the base (MECH-006);

- a snap-fit lid, with a screw as the fallback.

The prototype is printed in PETG with fused filament printing. The recommendation of the same ADR was ASA for the base,
if the printer can print it. PLA is excluded by the thermal estimate. The lid can be resin if the printed lid fails the
diffusion test (TC-302).

## Back mounting

The back takes the accessories: a stand, a wall clip, a screw plate, or a blank plate. ADR-0014 (accepted 2026-11-07)
chose a printed bayonet with these working values:

- a round recess of 30 mm diameter and 1.5 mm depth, centred on the back;

- three lugs at 120 degrees, a lock turn of 30 degrees, and a small detent;

- no supports, because the lug undersides are chamfered.

The antenna box allows plastic only (see [radio and antenna](radio-and-antenna.md)). The bayonet must hold the unit under
load and when warm. The acceptance test is a coupon test, and a dovetail is the fallback.

## The centre button

The button sits in the centre of the ring. ADR-0026 is accepted for the working direction (2026-11-29). Two options, A
and C, are to be built in the pre-order coupon gate. The choice is made on the measured click travel, click force, arm
stiffness, disc luminance and appearance. The assistant's scores favoured option C (107 against 94), mainly for look and
feel and tolerance to print variation.

## Requirements

| ID | Subject |
|----|---------|
| MECH-001 | Housing size, 48 mm to 66 mm |
| MECH-002 | Light diffuser |
| MECH-003 | Antenna clearance |
| MECH-004 | Access to USB-C and the button |
| MECH-005 | Thermal and material margin |
| MECH-006 | Label area on the back |
| MECH-007 | Back mounting interface |
| MECH-015 | Sharp ends of the light arcs (Approved 2026-11-28) |

The requirements file has the acceptance criteria of each (`docs/requirements/mech.md`).

## How it is checked

- The working dimensions are in one file, `mech/analysis/housing_params.py`. The FreeCAD generators in `mech/freecad/`
  read it, so the numbers are not typed twice.

- `mech/analysis/check_tolerance.py` checks the tolerance stack and the fit (MECH-004, MECH-006, MECH-007, MECH-009).
  `scripts/ci_mech.sh` runs it in CI.

- `button_light.py` and `light_edge.py` analyse the light. They are analysis only, not measurements.

- `test_*.py` files in `mech/analysis/` test these checks.

## What is not verified

- The test cases TC-302 (diffusion) and TC-305 (thermal and material) have no written procedure yet (`TBD`). This page
  reports no result of either.

- The coupon tests of the bayonet and of the button are gates before an order. This page reports no coupon result.

Background: [ADR-0011](repo:docs/decisions/ADR-0011-housing-concept.md),
[ADR-0014](repo:docs/decisions/ADR-0014-back-mounting-interface.md),
[ADR-0026](repo:docs/decisions/ADR-0026-centre-button-concept.md),
[mechanical requirements](repo:docs/requirements/mech.md) and the
[mechanical analysis](repo:mech/analysis/README.md).
