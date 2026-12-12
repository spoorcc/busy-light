# Criteria of the two-layer trial (plan 22 S4)

- **Status:** Approved by the owner at gate G3 on 2026-12-09 (decision D74 in `docs/journal/2026-12-09-plan-22-s3-generator.md`),
  together with the hashes of the tools it names (plan 22 section 4.1). It is frozen: the trial (S4) reads it as written.
- **Traces to:** HW-019 (criteria (2) and (5)), HW-005, HW-017, HW-018, ADR-0028, ADR-0033, ADR-0036 (only if the
  trial passes), plan 22 S3 item 12 and S4, decisions D54, D58, D64 in `docs/journal/2026-12-08-plan-22-hardware-gate.md`.
- **What it decides:** whether the board can have two copper layers. All five criteria must hold on the finished
  two-layer board. One failed criterion means four layers (S5). A criterion that gives exit code 2 is **inconclusive**:
  the assistant does not read it as a pass or as a fail (plan section 4.2).

## 1. The trial

- Runs: `run_best.sh <full dir> <out> 6 2 B` with `SEED_OFFSET` 0 and 96, then `run_finish.sh` on the winner of the picker
  (`hw/kicad/gen/pcb_pick.py`, key order of plan 22 S3 item 10).
- Fixed for the trial and listed in the report: the pinned Freerouting jar (SHA-256 in `run_meta.json`), the pinned KiCad image,
  `RING=0` on two layers (the router routes the whole ring, `run_pcb.sh`), the USB pair routed and locked before the
  router (`pcb_usb_pair.py`; the J1 ties lie on opposite layers because they cross: D+ on F.Cu, D- on B.Cu), the layer
  derived waiver profiles `placed-2l`, `routed-2l` and `stitched-2l` of the trial copy of the waiver file.
- The trial copy of the waiver file sets `courtyards_overlap` and `items_not_allowed` of `stitched-2l` to the counts of
  the trial board when they are at most 4 and 1 (the DEV-004 classes, `refs_any` U9, copied from `stitched-4l`); the ratchet
  of DQ-05 checks the counts, criterion 1 checks the limits.

## 2. The criteria (all must hold)

1. **Connected and strictly clean.** 0 unconnected items, and
   `python3 -I scripts/hwq/drc_strict.py <board> --allow <trial copy of the waiver file> --drc-profile stitched-2l`
   exits 0 (this needs `LOAD_PROVEN` set at gate G1). The findings are at most the DEV-004 classes and counts.
2. **The gate.** `gate.py` with no `--only` and a copy of the policy with `layers.count = 2` exits 0:
   `python3 -I scripts/hwq/gate.py --policy <trial policy copy> --sch <work>/busy_light.kicad_sch --pcb <work>/busy_light.kicad_pcb
   --pro <work>/busy_light.kicad_pro --dru <work>/busy_light.kicad_dru --netlist <full>/kicad.net --known-open <trial waiver copy>
   --drc-profile stitched-2l --drc-report <work>/drc3.json --out <work>/gate.json`, `<work>` being the work folder of `run_finish.sh`.
3. **Power.** The power check in its two-layer mode (`pcb_power_check.py`, `mode` is `two-layer`): every rail within 50 mV
   and a full-width path (the 0.75 share of the net width of `pcb_rules.NET_WIDTH`; C6 of the plan).
4. **Placement and fabrication checks.**
   - HW-005 antenna strip check (`pcb_layout_check.py`, check `strip`).
   - HW-018 rules (1) and (2), and the U2/U10 capacitor part and the ESD-distance part of the statement (`pcb_layout_check.py`
     placement rules).
   - The +5V via part of HW-018 (3) is **not applicable** on two layers (no +5V plane); `pcb_layout_check.py` reports it as
     `not applicable: no +5V plane`, outside `missing` and `copper_failed`. In the trial it is replaced by criterion 3 for
     the net `+5V`: drop and full-width path from U7 pin 6. The amendment of HW-018 is written for the owner in
     `docs/requirements/hw.md` (ADR-0036 cites it).
   - `scripts/fab_check.py` passes.
5. **Ground reference.** `hw/kicad/gen/gnd_coverage.py` on the finished board:
   `fraction >= 0.80` (owner decision D64), `islands = 0`, `usb_pair_over_gnd = True`. Definitions are in the header of
   `gnd_coverage.py`: filled GND copper on B.Cu divided by the board area minus the antenna strip; GND polygons on B.Cu
   that no GND track on B.Cu joins to the largest one; every 0.1 mm point of the D+ and D- tracks (points inside a pad or
   via of the pair skipped) over filled GND on an adjacent layer.

## 3. The report of the trial

`docs/verification/reports/two-layer-trial.md` names: the runs and seeds, the jar and tool hashes (below), the result of each
criterion with its command and exit code, and the exact text `hw/kicad/board/busy_light.kicad_pcb` as the board the trial is for
(DQ-06). Not measured, and written so in the report: EMC behaviour, antenna performance, thermal margin, USB eye. The trial
measures layout rules only.

## 4. Files frozen at gate G3

The owner approves the SHA-256 of these files together with this text (the values are recorded in the journal decision of the
gate, as for `scripts/hwq/approved-hashes.json`):

- `docs/verification/plan-22-two-layer-criteria.md` (this file)
- `hw/kicad/gen/gnd_coverage.py`
- `hw/kicad/gen/pcb_power_check.py`
- `hw/kicad/gen/pcb_layout_check.py`

## 5. Waiver profiles (added by the G3 commit, approved by the owner at G3, D75)

`hw/kicad/board/known-open-violations.json` is a controlled file (`scripts/hwq/approved-hashes.json`). The G3 commit added:

- `drc.placed-2l` and `drc.routed-2l`: the class lists and ceilings of `placed-4l` and `routed-4l`;
- `drc.stitched-2l.strict_allow`: every class with `max` 0 of `stitched-4l`, plus the DEV-004 entries `courtyards_overlap`
  (`max` 4, `refs_any` U9) and `items_not_allowed` (`max` 1, `refs_any` U9), with the `reason` and `dev` text of `stitched-4l`.
  No entry of DEV-002 or DEV-003 (library findings, ignored checks, footprint filters): none is expected on two layers.
