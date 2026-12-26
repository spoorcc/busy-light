# hw/kicad/hand

The hand-routing flow of plan 22 S5 (owner request of 2026-12-11, "move it to the repository"). The autorouter (Freerouting) did not meet the strict DRC rules, so
the flow draws the copper the way a person does: exact clearance checks, 45 degree candidate paths, no grid search for the nets outside the LED ring.
Plan 24 added the GND patch under the USB pair (HW-025).

| File | What it does |
|------|--------------|
| `kit.py` | Exact clearance model of a pcbnew board (pad polygons, tracks, vias, keep-outs, no-via areas), 45 degree candidate paths (`octi_paths`, `best_path`), string pulling (`pull`) |
| `hand_place.py` | Moves the parts behind the connector to the poses of `plan.json` (functional clusters) and reports courtyard overlaps |
| `rule_files.py` | Writes the project file and the rule file of the board from `gen/pcb_rules.py` |
| `sync_netlist.py` | Brings the placed input board up to a changed netlist: adds and removes parts, sets values and nets, widens tracks, sets the via size |
| `pair_coupled.py` | Draws the USB pair by hand: two coupled lines 0.2 mm apart from the ESD array to the module |
| `fixed_tracks.py` | Tracks drawn at fixed positions for the links that the router does not find or draws with a detour; a new placement needs them checked again |
| `keep_direct.py` | After a repair or clean-up step: puts a net back when the step made a detour (quality gate RQ-13) |
| `route_all.py` | `STAGE=0` fine-pitch escapes (stub and via); `STAGE=B` key nets, CC, `EARLY_NETS` (the U9 strap), other nets longest first, plane fan-out, `MULTI_VIA` (at least five +5V vias at the output pad of U7, HW-018 (3)); `STAGE=C` test points (near their net, no acute join to a track end, not on a via; `TP_PINS` fixes a position) |
| `repair.py` | Joins the islands of every net (grid and kit paths, plane fan-out for pads without a via), removes dangling tracks and redundant T stubs (`--dangling`, own process); run before and after the kink remover |
| `prune.py`, `simplify.py` | Remove vias that one layer uses; kink remover (fewest corners per chain; `--pair` includes the USB pair) |
| `usb_gnd_patch.py` | `--reserve x0,y0,x1,y1`: no-via area for the hop corridor; default step: GND zone on In2 under the B.Cu part of the pair and GND return vias; `--final`: remove the no-via areas, add missing return vias |
| `edge_ground.py` | Narrow GND frame on B.Cu at the board edge with a via at most each 10 mm (not at the antenna); lists the signal vias without a ground via within 2 mm |
| `fill_zones.py` | Fills the zones of a saved board in a fresh load |
| `tidy.py` | Overlapping or collinear pieces of a net become one run, a piece within 0.12 mm beside a parallel piece moves onto it, a plain node with two widths takes the narrower (gate RQ-01, RQ-03, RQ-04) |
| `pair_match.py` | Equal length of the two USB legs: 45 degree bumps in a straight run of the shorter one (gate RQ-06) |
| `drop_loops.py` | Two paths of one net between the same two pads or vias (a closed loop of copper): the longer one is removed, never when it would disconnect; the USB pair is skipped |
| `merge_exits.py` | Two exits side by side from one pad (two stages drew a track out of the same pad) become one exit with a short branch |
| `widen.py` | Full net width for the narrow pieces of VBUS, VBUS_IC and +3V3 where the clearance allows it (the repair step joins with a narrow piece where the full width does not fit) |
| `run_hand.sh` | The whole flow: `sh hw/kicad/hand/run_hand.sh <work dir>` (needs pcbnew; about 30 minutes; `NET=<kicad.net>` names the netlist); `FROM=B` restarts at stage B, `FROM=C` at stage C (test points); result `<work dir>/sF.kicad_pcb` |
| `plan.json` | Hand placement poses (x, y in mm, rotation in degrees) |
| `inputs/ring.*` (`.src` suffix on the KiCad files, so the repository's DRC loop and project tests skip them) | Input board of the flow: the placed board with the LED ring cells drawn (see below) and its placement record |

## Input board and its origin
`inputs/ring.kicad_pcb.src` is a work-folder board of 2026-12-11 (the generator's placement run followed by the hand-drawn ring cells and the first inner-area routing). It is stored
as an input because a fresh run of the ring step does not reproduce it exactly (359 tracks against 405). It holds no routing of the nets that `run_hand.sh` draws.
The ring-cell and inner-area scripts are not in the repository yet.

## What is verified
`hw/kicad/tests/test_hand_flow.py` tests the geometry, the candidate paths, the clearance model, the patch step, the via pruning and the placement on synthetic boards.
The result of a full run is judged by the strict DRC (`scripts/hwq/drc_strict.py`), by `hw/kicad/gen/gnd_coverage.py` (HW-025) and by the hardware quality gate; the numbers are in the journal.
Check a new board with `scripts/ci_hw.sh` too: its fab check finds vias in solder pads, which the gate does not look at.
The stored board (`hw/kicad/board/`) is the output of this flow followed by `gen/run_finish.sh` and `gen/store_board.sh` (2026-12-16, owner decision D88; `run_meta.json` records the commit and the hashes). The flow itself stores nothing: a new board is stored only through the finishing and store scripts and on the owner's word.
