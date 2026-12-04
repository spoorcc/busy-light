# Hand-off 2026-12-04: routing quality research, plan 14 (route-lint stage) in Draft 1

Branch `ccr-fff92b31-b7kqlu`. One commit of this session (hash in `git log`): research note, plan 14, HW-020 and TC-318 as Drafts, this note. The owner asked, after the stored P1 board failed 21 of 23 plan 12 rules: find stricter ERC rules and other design guidelines; the routing is not clean (rails change width, sidesteps and staircases, tracks not parallel); add deterministic lint rules or inputs after routing so the result looks professionally routed. This note is **not** an approval and changes no requirement, ADR or risk.

## What exists now (all Draft, nothing Approved)
| File | Content |
|------|---------|
| `docs/verification/reports/hw-rule-candidates-2026-12-04.md` | Research note: verified KiCad facts (59 ERC keys, default pin matrix, native DRC constraint names), TI SPRAAR7J rules, candidate list E1 to E5, N1 to N4, G1 to G10, P1 to P4 with fit (adopt, defer, reject) |
| `docs/plans/14-route-lint-stage.md` | Plan 14 Draft 1: signed routing spec, rules RQ-08 to RQ-15, increment I3 (RQ-16 to RQ-19, PL-01, SL-01), picker and store-script gate with a ratchet, steps S0 to S6, tests, risks R1 to R8, owner questions 1 to 7 |
| `docs/requirements/hw.md` | HW-020 Routed copper conforms to the routing spec (Draft) |
| `docs/verification/test-cases-hw-mech.md` | TC-318 Route lint (Draft, not run) |

No code, board, schematic, generator, policy or threshold was changed. The goldfish review of plan 14 (`egm-review`, record RV-025 reserved) has **not** run. ADR-0030 is reserved for the choice "lint in the loop with a ratchet" and is not written.

## Findings to keep (sources and dates)
- **The plan 12 rules are not in the loop** (read 2026-12-04): `src/pcb_pick.py` ranks by strict-DRC score, layout misses, power-check FAIL, tidiness and never calls `scripts/hwq`; `store_p1.sh` checks file presence only; `scripts/ci_hw.sh` is report-only.
- **Width constants** live in `hw/kicad/spike-gate/src/pcb_rules.py` (`NET_WIDTH`, `BRANCH_WIDTH` 0.2, `STITCH_W` GND 0.25, `TRACK` 0.15) and again as net classes in `.kicad_pro` (VBUS_IC class 0.6, its branches routed at 0.2 by `pcb_dsn.py`). Declared, so not defects: VBUS_IC branches at 0.2, GND stitch at 0.25. **Unexplained** (no table I read declares them; the stitcher uses 0.6 for +5V): `+5V` at 0.25 (128 mm), 0.45 pieces, a 0.225 piece on `+3V3`, 0.15 pieces on VBUS and VBUS_IC. Which script writes them is open (plan 14 step S1). My first answer of 2026-12-04 called the VBUS_IC 0.2 mm a defect; that was wrong, it is declared.
- **Measured on the stored P1 board** (`hw/kicad/spike-gate/board-p1/busy_light_spike.kicad_pcb`, `scripts/hwq/pcb.py` loader, scratch scripts in the session scratchpad, **not stored**, detector approximate, validated by hand on `Net-(D8-DOUT)` only): 877 mm of signal track all at 0.15 mm; USB pair within 0.76 mm of other nets in 57 segment pairs, 2 of 15 pair corners under 135 degrees, vias 2 on D+ and 4 on D-; 647 of 1746 segments under 0.2 mm; 337 sidesteps on 51 nets, 72 runs with two or more; 69.9 bends per 100 mm; layer direction mix F.Cu 33 % H, 24 % V, 35 % diagonal, In2.Cu 57 % H, B.Cu 48 % V; 79 of 150 part origins off the 0.5 mm grid, 72 of 150 rotations not multiples of 90 degrees (ring parts not separated), 223 of 223 vias off a 0.5 mm grid; 869 of 1473 track ends inside SMD pads off the pad centre. Plan 14 step S4 replaces these with a stored, tested baseline.
- **ERC:** the stored `.kicad_pro` states 4 of 59 ERC keys, all `warning` (the four `ignore` defaults of KiCad `master` raised to `warning`); no `pin_map` override. ERC does not judge routing.
- **Tool limits found:** no `kicad-cli` in the container; `docs.kicad.org` is not reachable; `gitlab.com` raw files of KiCad `master` are (the facts above are `master`, not the 10.0.6 of CI); a TI PDF fetched by the web-fetch agent is readable with the `Read` tool and the `pages` argument (the agent itself could not read it).

## Owner questions (plan 14 section 7), none answered
1 Approve HW-020. 2 Approve the width table (makes VBUS_IC branch 0.2 and GND stitch 0.25 official). 3 Keep 0.76 mm keep-out and 135 degree corners for a full-speed USB pair. 4 Rank position of the lint (after power check, before tidiness, recommended). 5 May signals use In2.Cu (the stored board does; ADR-0020 Proposed says signals stay off the ground plane). 6 Ratchet now and zero at revision 8, or zero now. 7 Which I3 conventions become rules (recommended: RQ-16 and RQ-17 now, PL-01 after a ring-parts list). Also asked and open: bends per 100 mm as a reported number; thresholds 4 times width (RQ-14) and 2.0 mm (RQ-15); access to `docs.kicad.org` or a KiCad 10 canary run on the owner's side for the native constraints; whether USB is full speed only (keeps the stub and 5 W rules rejected).

## Next steps in order
1. Run `egm-review` on plan 14 (comprehension, three antagonistic goldfish, readiness), record RV-025, resolve the findings in the plan. Not done.
2. The owner answers questions 1 to 7; only then S0 (the owner approves HW-020 and the spec table, hashes in a journal file; `regulatory-check` runs). Nothing under `scripts/hwq/` or `hw/` is built before S0.
3. Plan 15 (pre-routing of the USB pair, CC lines and LED data by script before Freerouting) is proposed in plan 14 section 3 (option O4) and is not drafted.
4. Plan 12 questions 1, 2 and 4 and its canary step S6 (a KiCad run) are still open; the research note recommends answering them before new blocking rules.

## Not done, not claimed
Nothing was run in KiCad (ERC, DRC, strict rule file, native constraints). No Freerouting batch ran. No render of the layers was read. TI SPRAAR7J Appendix A and the KiCad manual were not read. No commit before the owner's instruction of 2026-12-04: an earlier commit and push was blocked by the permission classifier and was not retried until the owner said "commit". The Stop hook asked for commit and push several times in between.
