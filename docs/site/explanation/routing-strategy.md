# Routing strategy

Routing is the drawing of the copper tracks, vias and zones that join the pads. The stored board is routed by hand.
A script draws each track the way a person does, and the rules are checked by the gate. The project does not use an
autorouter for the stored board.

## The decision in short

- The owner chose a scripted design flow (ADR-0012, option B). The generator writes the schematic, the placement and
  the checks. CAD files are never edited by hand, and a GUI edit is not part of the flow.

- The autorouter Freerouting was tried. It did not meet the strict design rules of the board (plan 22, step S5), so
  the copper is drawn by the hand flow in `hw/kicad/hand/` instead.

- The fallback that ADR-0012 names is an owner routing in the KiCad GUI. It is not used. A GUI route would need a
  deviation record first.

The board that the hand flow produced is stored in `hw/kicad/board/`. It is round, 58.5 mm across, with 36 LEDs and
four copper layers (F.Cu, In1.Cu, In2.Cu and B.Cu). The current state is in the
[board notes](repo:hw/kicad/board/README.md).

## How a board is routed

The order of work is in the hardware skill of the project. It has these steps:

1. **Trace.** The work traces to an approved requirement. A new rule or decision needs a draft and an owner approval.
2. **Read the vendor pages** of every part. The reference circuit and the layout example come first.
3. **Place.** The poses of the parts are in `hw/kicad/hand/plan.json`. The script `hand_place.py` moves the parts to
   them. One change at a time.
4. **Route.** `sh hw/kicad/hand/run_hand.sh <work dir>` runs the stages in order. It takes about 30 minutes. It needs
   the KiCad Python module. A stage can be restarted (`FROM=B` or `FROM=C`).
5. **Finish.** `hw/kicad/gen/run_finish.sh` runs the finishing passes on the routed board.
6. **Gate.** `scripts/ci_hw.sh` runs the checks. The results are written to the reports.
7. **Look at the pictures.** The copper layers and the schematic are exported and read against the layout intent
   below. A passing check is not enough.
8. **Record.** The result goes into the board report and the change log.

The flow is a chain of scripts. `route_all.py` draws the connections. `repair.py` joins the islands that remain.
`tidy.py` and `simplify.py` remove small defects that the rules measure. `usb_gnd_patch.py` adds the ground patch under
the USB pair ([HW-025](../reference/requirements/hardware.md#hw-025-ground-reference-under-the-usb-data-pair)). Each script and its stage is listed in [hw/kicad/hand/README.md](repo:hw/kicad/hand/README.md).

## What the rules measure

The routing rules ([HW-023](../reference/requirements/hardware.md#hw-023-routed-copper-conforms-to-the-routing-spec)) are the RQ rules of [the hardware quality standard](repo:docs/standards/hw-quality-rules.md). The
standard was approved on 2026-12-08 and amended on 2026-12-16. Every rule has a script check, and its numbers are in
`scripts/hwq/thresholds.py`. The rules are project choices. No fabricator or standard asks for them.

| Rule | What it checks | Limit |
|------|----------------|-------|
| RQ-01 | A run keeps one width. A change is allowed only at a pad or a via, or as a short neck. | No change, except a neck of at most 0.6 mm at a pad |
| RQ-02 | Segments run at multiples of 45 degrees. | Off-grid only for a jog of at most 0.3 mm |
| RQ-03 | No hairpin. | At least 90 degrees between two segments |
| RQ-04 | A straight run is one segment. | No split without a pad or via |
| RQ-05 | A two-pad signal net is not routed much longer than its pads are apart. | At most 1.5 times, for pads more than 3 mm apart |
| RQ-06 | The two legs of the USB pair have the same length and the same vias. | Skew at most 0.5 mm |
| RQ-07 | An ESD or TVS part sits close to the connector pad it protects. | At most 10 mm |
| RQ-08 | A track is not narrower than the preferred width, except a short neck at a pad. | 0.2 mm for signals and rails |
| RQ-09 | The USB pair is coupled along its run. | Gap at most 0.25 mm over at least 80 % |
| RQ-10 | Each IC supply pin has a small capacitor near it. | Within 4 mm, and at most 100 nF |
| RQ-11 | A protection array passes each line through, on two of its pads. | No open line |
| RQ-12 | No acute fork where three track ends meet. | At least 90 degrees |
| RQ-13 | Two pads of a multi-pad net are not joined by a much longer path. | 1.5 times the distance, ground excepted |
| RQ-14 | No surface-mount part on the bottom side, except test points, fiducials and holes. | None |

The standard names the source of each limit. Some numbers come from a review, some from a measurement of the stored
board, and some are project choices.

## Layout intent

The rules do not cover everything. The layout intent (`docs/standards/hw-quality-rules.md`, `design-hw.md`) sets the
rest for a person to check:

- **Width.** Signals are 0.2 mm or wider. 0.15 mm is the floor, allowed only as a short neck at a fine-pitch pad.

- **Decoupling.** Each IC supply pin has its own capacitor. The smallest value is nearest to the pin.

- **ESD arrays.** The route goes through the part: one side in, the other side out.

- **USB pair.** The legs stay together over the whole run. Skew is removed where it starts, at the pad exits or the
  via order, not with bumps in a straight run.

- **Placement follows the signal.** A V-shaped detour means a part is turned or placed wrong. The part is moved, not
  the track.

- **Joints.** No 45-degree forks and no jogs next to a pad.

## What the gates say

- The **strict design rule check** and the **strict electrical rule check** decide whether a package is made. They
  block (see [fabrication output](../reference/fabrication-output.md)).

- The **quality gate** of the RQ and SQ rules ([HW-019](../reference/requirements/hardware.md#hw-019-hardware-quality-gate)) runs in `scripts/ci_hw.sh`. It reports only. It fails the job when
  `HWQ_BLOCKING=1` is set. The owner decides when it blocks.

- Waivers are kept in `hw/kicad/board/known-open-violations.json`, each with its decision number. The change log of
  2026-12-16 names one rule waiver, DEV-012. The courtyard overlaps of DEV-004 are tolerated.

The board's copper has been checked against the rules, not on a bench. Nothing in this page is a measurement of the
built board.

## Open points

- The default track width in `hw/kicad/gen/pcb_rules.py` is still 0.15 mm, below the 0.2 mm preferred width of the
  layout intent (plan 27, action A3).

- The quality gate is report only. Until the owner sets `HWQ_BLOCKING=1`, a failing RQ rule does not stop a job.

## Background

- [ADR-0012](repo:docs/decisions/ADR-0012-hardware-design-flow.md): the scripted design flow and its fallback.

- [ADR-0028](repo:docs/decisions/ADR-0028-stackup-and-layer-use-as-built.md): the layer stack as built.

- [ADR-0020](repo:docs/decisions/ADR-0020-pcb-fab-rules-and-inner-layer-use.md): fabricator rules and inner-layer use.

- [Plan 22](repo:docs/plans/22-blocking-hardware-gate.md): the blocking hardware gate. Its step S5 produced the stored hand-routed board.

- [Plan 24](repo:docs/plans/24-in2-gnd-plane.md): the ground plane on the inner layer under the USB pair.

- [Plan 23](repo:docs/plans/23-routing-rule-review-proposal.md): a proposal on RQ-01 and RQ-05. It is a draft, not
  approved.

<!-- requirements:start -->

## Requirements

The requirements this page covers. Their text is on the [requirement pages](../reference/requirements/index.md).

- [HW-009](../reference/requirements/hardware.md#hw-009-design-checks) Design checks
- [HW-019](../reference/requirements/hardware.md#hw-019-hardware-quality-gate) Hardware quality gate
- [HW-022](../reference/requirements/hardware.md#hw-022-schematic-conforms-to-the-strict-schematic-lint) Schematic conforms to the strict schematic lint
- [HW-023](../reference/requirements/hardware.md#hw-023-routed-copper-conforms-to-the-routing-spec) Routed copper conforms to the routing spec
- [HW-025](../reference/requirements/hardware.md#hw-025-ground-reference-under-the-usb-data-pair) Ground reference under the USB data pair

<!-- requirements:end -->
