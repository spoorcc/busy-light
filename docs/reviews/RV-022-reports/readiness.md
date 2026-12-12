# RV-022 pass 3: implementation readiness of plan 11 (draft 2)

- **Subject:** `docs/plans/11-p1-board-revision-8.md` (plan 08 revision 8), draft 2, and the files it references.
- **Question asked (egm-review step 4):** could the plan be implemented exactly, without asking questions? Paths, data structures, signatures, nets and dimensions verified against the repository; every deliverable checked for a test or verification that can fail.
- **Reviewer:** fresh goldfish subagent (same model family as the author; not independent of the AI-written plan). Date 2026-11-29.
- **Written early and extended as the checks ran;** this is the final text.

## Verdict: NO-GO

The plan is accurate on facts: every path, count, net, dimension and code reference I checked is right (section 2). It is **not** ready to implement exactly, because of **six blocking gaps** (section 1). Four of them are places where following the sentence literally gives a wrong or untested result (the Kelvin symbol, the `+3V3` placer exclusion, the new copper checks on the stored board, the report-only power cases). Two are decisions the plan leaves open (the picker key position, the room test criterion). Each fix is one or two sentences of plan text plus a file in a Files column; none needs a redesign. Eleven further gaps (section 3) are non-blocking: an implementer can resolve them by running the suite or by precedent, but they should be fixed in the same redraft.

Process precondition, not a plan gap: S0 ends with the owner approving the plan, HW-006, HW-009, HW-018 and the amendment texts; CLAUDE.md rule 1 bars any `hw/` or `sw/` change before that. Nothing in S1 to S6 may start before the journal record of the approval exists.

## 1. Blocking gaps

### B1. The Kelvin symbol rule picks a library symbol whose pin meaning contradicts the plan's pad numbers
- **Concerns:** C5, sentence "Four pins (S1 checks whether `Device:R_Shunt` is in the libraries of the pinned image; else a box symbol as for U5), pins 1 and 2 on `VBUS` and `VBUS_IC`, pin 3 on the new net `/VBUS_KS` and pin 4 on `/VBUS_IC_KS`" (plan line 80), and the footprint paragraph (line 78: pads 1 and 2 current, 3 and 4 sense, "3 beside pad 1, 4 beside pad 2").
- **Evidence:** `Device:R_Shunt` is in the pinned image (`/usr/share/kicad/symbols/Device.kicad_sym`, read from the image layer on disk). Its pins: 1 at (0, +5.08) and 4 at (0, -5.08) are the two ends of the resistor body; 2 at (2.54, +2.54) and 3 at (2.54, -2.54) are the side taps (description "Shunt resistor with Kelvin connections"). So in that symbol 1 and 4 carry current and 2 and 3 sense. The plan's condition ("is it in the libraries") is true, so the literal path draws `VBUS_IC` on a sense tap and `/VBUS_KS` on a body end. ERC cannot flag it (all pins are passive), the netlist is "correct", and the schematic misleads every later reader.
- **Why it cannot stay:** the pad numbers 1 and 2 for the current pads are fixed by the plan on purpose (`pcb_rules.MAIN_PATH_PADS` `R22: ("1",)` and `("2",)`, `pcb_power_check.CASES` `("R22", "1")` and `("R22", "2")`, and `tests/test_layout_full.py::DampingLink.test_r22_in_series`).
- **Fix:** replace the criterion by a decision: "use a generated box symbol (pins 1 and 2 current, 3 and 4 sense, as `U5`); do not use `Device:R_Shunt`", or renumber the pads to the library convention and name the changes to `MAIN_PATH_PADS`, `CASES` and `test_r22_in_series`. Add a test that the symbol pin names and pad numbers agree (strict DRC parity, `footprint_filters_mismatch` 0).

### B2. The `+3V3` pad exclusion in the placer has no test, and the Files column puts it in the wrong module
- **Concerns:** C2 "Copper rule" (line 68: "the placer gets an exclusion for every `+3V3` pad (either side) in the 3 mm band (pad extents; S4 winners can then pass S5), and TP2 follows it"); S3 row (line 122: `pcb_full.py` (exclusion)); section 8 (no row for it).
- **Evidence:** `pcb_place.Placer.legal(ref, st)` (src line 129) calls `self.region_ok(st[3], *rect)` with the part rectangle only. `pcb_full.build.region_ok(side, x0, y0, x1, y1)` (src line 741) therefore knows neither the part nor its pads nor their nets. A net-specific pad exclusion cannot be written in `pcb_full.py` alone: the placer needs a new argument (per-part pad offsets and net, rotation, side flip, which `pad_xy` already computes) and a new check in `legal`. `pcb_place.py` and `tests/test_pcb_place.py` are in no Files column. Section 8 has no row for this deliverable; the only indirect check is the `strip` check on a finished board, and the S4 gate (31 of 31 rules) does not include it.
- **Why blocking:** a code change without a test of its own (CLAUDE.md rule 6) in the module that decides whether S4 winners can pass S5.
- **Fix:** add `pcb_place.py` and `tests/test_pcb_place.py` to S3; name the interface (for example `place(..., pad_keepouts=...)`); add a section 8 row: synthetic part with a `+3V3` pad whose edge is 2.90 mm from the strip is illegal and 3.05 mm is legal, on side F and side B, rotated and flipped; a non-`+3V3` pad at 2.90 mm is legal; TP2 follows. State that S4 also reports `copper_checks` `strip` on the placed (unrouted) board.

### B3. The new copper checks would break the stored board's gates between S3 and S6; the plan does not say they are profile-gated
- **Concerns:** "Where the new board checks live" (line 95), S3 gate "`strip` red on the stored board" (line 122), section 8 `strip` row (line 142), risk 5 (line 173: "The stored board stays the only fully gated board until S6"), S2 gate (line 121: stored-board tests "unchanged and green").
- **Evidence:** `.github/workflows/fab-release.yml` line 89 runs `scripts/fab_p1.sh` on `hw/kicad/spike-gate/board-p1/busy_light_spike.kicad_pcb` at the default profile; `fab_p1.sh` lines 105 to 109 call `pcb_layout_check.py` and treat exit 2 as `die` and exit 1 as a failed gate. I measured the stored board: the `+3V3` copper is 0.612 mm from the strip (a 0.3 mm F.Cu segment 13.0 mm long at x = 16.866; this confirms the plan's figure), U7 pad 6 has exactly one stub and one via, and there is no TP9. If `copper_checks` is part of `pcb_layout_check.main` for every profile, the stored board returns `strip` and `vias` red and `tp9` "missing" (exit 2): `fab_p1.sh` dies, `fab-release` goes red at the S3 commit and stays red to S6. That is exactly what the profile design (section 4) exists to prevent, and it contradicts risk 5 and the S2 gate.
- **Fix:** state that the three copper checks run only under profile `r58r8` (or behind an explicit flag that `fab_p1.sh` sets for that profile). Get the S3 "red on the stored board" evidence by a direct call of `copper_checks` on the stored board inside a test, not through the default flow. Add a test that `pcb_layout_check.py` on the stored board at the default profile still exits 0 and that its JSON has no `copper` key.

### B4. "Report-only" far-load `+3V3` cases: no file, no mechanism, no test, and the step that carries them is a run step
- **Concerns:** C2 "Track width" (line 69: "S5 adds report-only cases from U8 pin 5 to the far loads (U3 and U10) and the report prints the trunk length"); S5 row (line 124: Files is the report only); acceptance (e) (line 129); section 8 `Power` row (line 149).
- **Evidence:** `pcb_power_check.main` puts every entry of `cases()` into `res["nets"]`. Two consumers gate on every key there: the inline Python of `scripts/fab_p1.sh` (lines 86 to 96: `if not v["within_50mv"] or v.get("full_width_path") is False: bad.append`) and `pcb_pick.power_fails_from` (counts every net with `within_50mv` false). So a case added to `CASES` is not report-only: if a far-load drop exceeds 50 mV it fails the order package and the picker. (A key such as `+3V3:U3` itself works: `case_net` splits at the colon, as for the ring cases.) The change needs `pcb_power_check.py`, `tests/test_pcb_power_check.py`, `pcb_pick.py`, `scripts/fab_p1.sh`; none is in a Files column, S5 is a run-and-report step, and section 8 says only "reported", which cannot fail.
- **Fix:** specify a separate JSON section (for example `report_only`) that both consumers skip, a trunk-length field, the current used for the far-load cases, and a test that a report-only case over 50 mV does not fail `fab_p1.sh`'s snippet or `power_fails_from` and does appear in the JSON. Move the work to S3 and list the four files.

### B5. The picker key position is not stated, and the pass criterion is unsatisfiable for most positions
- **Concerns:** "Where the new board checks live" (line 95: "S3 adds `copper_failed` to its key, test first, because otherwise a run that fails a copper check can win"); section 8 `Picker` row (line 146: "a run with `copper_failed` above 0 never beats one with 0").
- **Evidence:** `pcb_pick.pick` builds a lexicographic key `(unconnected, strict FAIL, hard, rule misses, power, tidy...)`; `tests/test_pcb_pick.py` line 66 pins that order. `main()` returns 0 only when `s[0] == s[1] == s[2] == 0` and prints `% s[:5]`, `s[5:]`. "Never beats" holds only if `copper_failed` is the first element (then a fully routed board with a strip fault loses to a board with open nets, and `main`'s `s[0..2]` exit logic and the print slices all shift), or the criterion is read "with equal earlier elements". The plan states neither.
- **Fix:** state the position and the reading. Recommended: after `hard` and before rule misses (keeps `main`'s `s[0..2]` test), criterion "among runs with equal unconnected, strict and hard counts"; list `pick`, `main` print format and `test_pcb_pick.py` changes.

### B6. The room test has no pass criterion that can fail on the thing it is meant to show
- **Concerns:** C2 "S1 test and S4 report" (line 67), A4 (line 40: "S1 turns the ones that decide a limit into tests (C2, C4); a test value wins over this text"), section 8 `Room` row (line 139: "printed per part and jointly; reproducible (two runs equal)").
- **Evidence:** the row's only criterion is reproducibility; no value is pinned and there is no floor. The claim the limits depend on (15, 15, 6 and 9 legal centres on the 1.0 mm grid for U8, C6, C55 and U6; 639 joint combinations) is the reviewer's, "not reproduced by the author". Nothing at S1 would fail if a limit leaves zero legal centres; that surfaces only after a placement batch (9.5 minutes each, S4). I recomputed the U6 figures independently (part alone, rectangle = extent only, no placer margin, `mech_outline.movable_region_ok`, 0.05 mm cells). With 2.0 mm along x and 2.4 mm along y I get 3.2 / 13.5 / 26.5 / 41.8 / 79.9 mm2 at 3 / 4 / 5 / 6 / 8 mm, against the plan's 3.0 / 13.2 / 26.2 / 41.5 / 79.6; the other orientation gives 1.8 / 11.4 / 24.1 / 39.2 / 76.8. So the plan's figures are right to about 0.3 mm2 for one orientation, but the plan ("extent 2.4 x 2.0 mm") does not say which orientation or margin it used, and I did not check the grid counts or the joint count.
- **Fix:** pin the S1 values as assertions with a tolerance and add floors (each part at least 1 legal centre; the three module rules jointly at least 1 non-overlapping combination; fail with the numbers printed). Or say in section 8 that the room test is a report and not a verification, and name which verification can fail for the limits (the S4 gate).

## 2. What I verified (all true unless a gap above says otherwise)

| Claim in the plan | Check | Result |
|---|---|---|
| 144 parts, 78 named nets, 91 incl. unconnected, 150 footprints on the board | parsed `tests/data/full-r58.net` and the stored `.kicad_pcb` | exact |
| R max 27, C max 54, TP max 7; R28, C55 to C59, TP8 to TP12 free | netlist refs | exact |
| 134 assembled refs; 134 to 140 | 144 - 7 TP - J1 - C4 - C32 = 134; 155 - 12 - 1 - 2 = 140 | exact |
| 22 rules today, nine new gives 31, one limit tightened | `pcb_full.LAYOUT_RULES` (16) + `INPUT_PATH_RULES` (6); `("U6", "J1:VBUS", 8.0)` exists; nine new rules counted | exact |
| 69 movable parts become 80 | 69 + R28 + 5 caps + 5 TPs | exact |
| U9 pad 3 at mech (-19.896, -5.9), pad 0.4 x 0.8, 3.80 mm from strip edge x = -23.896 | stored board; footprint file; `MO.antenna_strip()` | exact |
| Stored `+3V3` fails strip: 13.0 mm stretch at 0.61 mm | F.Cu segment (16.866, 46.405) to (16.866, 33.400), 0.3 wide, edge distance 0.612 (plus a 1.3 mm diagonal at the same distance and a 0.225 mm track at 0.649) | exact |
| Land beside the module 10.2 mm at x = -15 to 4.1 mm at x = -19.9 | R 12.2 to r_move 22.72, module + 0.3 | exact |
| J1 VBUS pads A4/A9/B4/B9 at x 23.04 and 24.39, |y| 2.12 | stored board (2.125) | exact |
| R22 land 1.125 x 1.75 at x = +-1.4625 (not 1.475); split gives 0.80 + 0.15 + 0.80 | library `R_1206_3216Metric` from the image; comment in `pcb_full.py` line 228 says 1.475 | exact; gap equals `CLEARANCE` with zero margin (note, section 3) |
| B3U-1000P footprint: pads 0.9 x 1.7 at +-1.7, courtyard 4.8 x 3.3 (+-2.4, +-1.65), Fab 3.0 x 2.5 | library file from the image; TL3342 courtyard 8.5 x 6.0 | exact |
| `_centre_radius` gives 6.4 (TL3342) and 4.2 (B3U); 4.0 for the old 4.0 x 3.5 working court | ran `mech_outline._centre_radius` | exact |
| "No cap pose changes with the B3U courtyard" | ran `led_cells.cap_assignment()` for all 36 cells with both courtyards | identical |
| U7 pad 6: one 0.6 mm F.Cu stub, 1.6 mm long, one via; 223 vias | stored board | exact |
| In2 `+5V` zone and In1 GND zone filled; B.Cu has no copper pour | zones in the stored board | exact |
| TP1 to TP7 on B.Cu, 1.5 mm pads, min spacing 3.6 mm, B.SilkS reference text on all | stored board | exact; the bottom-side non-overlap rule already gives about 2.54 mm |
| R1 pin 1 on `VBUS_IC`, pin 2 on `/CC_OUT1_N`, `s.pw("VBUS_IC", ("R1","1"))` | netlist; `layout_full.py` line 504 | exact |
| `R1` is in `fab_check.MUST_PLACE` | `scripts/fab_check.py` line 68 | true; the plan's R28 decision stands, R1 stays mandatory |
| `stitch_pad`, `stitch_at` second branch, `via_ok`, `unconnected_pads`, `vialess_island_pads`, `RIPUP_KINDS` | `pcb_stitch.py`, `pcb_fix.py` | match the description of C7 |
| `pcb_layout_check` JSON keys `rules`, `missed`, `missing`; exit 0/1/2; `"U9:+3V3"` resolves | source; `+3V3` pad 3 only on U9 | exact |
| `pcb_pick.layout_misses` ranks by `missed + missing` | source | exact |
| `fab_p1.sh` labels exit 1 "placement rules"; calls `pcb_layout_check` | source | exact |
| Sourcing keyed by value and footprint: 100n 0402 and 100k 0402 resolve | `sourcing_fields` | exact (R22 statement wrong, N7) |
| HW-006 and HW-009 Draft; HW-001 parenthesis, HW-017 "footprint stays" sentence, `rlm12.yaml` line 86, TC-206 "TBD", TC-217 "its 1206 footprint" exist | read | exact |
| Compliance matrix "22 of 22" and "134 assembled refs"; hard-coded counts in the READMEs and `p1-board.md` | grep | exact |
| Owner answers A-1 to A-11 and B-4 as cited | journal | exact |
| B3U stock 49,545 (2026-11-23) in ADR-0026 and the stock report | read | exact |
| JLCPCB capabilities page (141,971 bytes) has no 0.2104 / 1.065 / 0.0175; `jlcpcb.com/impedance` lists JLC04161H-1080, -2116, -3313, -7628 | fetched | exact |
| Freerouting 2.5.0 jar and sha256 pinned in `run_pcb.sh` (Maven Central, `repo1.maven.org`) | read | present |
| Precedent for a second profile with two markers, two CI steps | git: two CI steps in `7d3e2a9`, markers `r46` and `r58` in `pyproject.toml` from `6fe8146`, both deleted in `4bb9d9d` | exists |

## 3. Non-blocking gaps (fix in the same redraft)

- **N1 Test selection under two profiles (S1 row, line 119; section 8 `Suites`, line 152).** The plan names one marker, `r58r8`. Today `scripts/tests/test_ci_workflow.py` lines 108 to 112 forbid any `markers` entry and any `pytest.mark.r58` (a substring that also matches `pytest.mark.r58r8`), and `check_one_run` requires exactly one spike-gate pytest line without `-m "not`. `test_mech_outline.py` line 57 asserts `MO.P1_PROFILE == "r58"` and the stored-board tests call tools that refuse another profile, so under `P1_PROFILE=r58r8` they must be deselected: that needs an `r58` marker too (precedent used `r46` and `r58`, step 1 `-m "not r58"`, step 2 `P1_PROFILE=... -m "not r46"`). So "stored-board tests unchanged" (S2 gate) is false: each needs a marker. State both markers, both `-m` expressions, and the list of tests per marker.
- **N2 `tests/test_layout_full.py` is in no Files column.** It builds the active profile and asserts exact sets that change under `r58r8`: test point nets (lines 276 to 278), `DampingLink.test_r22_part` (line 396, footprint), `test_switch_side_members` (line 410, `VBUS_IC` members), the `+3V3` and `CC_OUT1_N` membership tests. Also check `test_lib_tables.py`, `test_pcb_ring.py` (both use `netlist_path`). Add them to S2 with markers or per-profile expectations.
- **N3 Names of the per-profile data structures are missing.** `LAYOUT_RULES` and `INPUT_PATH_RULES` live in `pcb_full.py` (not `pcb_rules.py`) and `all_rules()` takes no argument and is called as such by `test_board_p1`; `PIN_TIES`, `BLOCKS` are module constants; `layout_full.SHEET` is keyed `{"r58": ...}`; `tests/netlist_path.NETLISTS` and `build_env` hard-code `"r58"` (P1=1 is set only for r58). The plan says "per-profile rule lists" and names no function, dict or signature. Also say that `PROFILES["r58r8"]` equals `PROFILES["r58"]` (same geometry, `centre_r` 6.4).
- **N4 `tp9` wording (C6 line 86, section 8 line 144).** "No copper of any net, GND included, closer than 0.5 mm" literally includes the `/ILIM` track and via that must leave the pad. Write "any net other than `/ILIM`" and say how the pad's own copper is recognised. There is also no router or fix lever for `tp9` (only the `+3V3` lever is designed); say what happens when no run passes `tp9`.
- **N5 `vias` check (C7 line 90).** "The main In2 `+5V` fill" is undefined: the stored zone has one filled polygon, but a fill can have islands. Define "main" (largest filled outline) and how a via is tested against it.
- **N6 S4 run environment (S4 row, line 123).** "`PLACE_GRID` as in plan 08 S3" is the only variable named. The stored batches used `P1_PROFILE=r58 P1=1 PLACE_GRID=1.0 PLACE_ANT_KEEPOUT=1 PLACE_BLOCKS=3 PLACE_ORIENT=1.5` (`p1-placement-r58.md` line 6). `PLACE_BLOCKS` matters for the new R28 block entry, `PLACE_ANT_KEEPOUT` for the module. List the full line.
- **N7 `sourcing.py` for R22 (C5 line 80).** The R22 entry is keyed by value `"5m 1% 1W"` and carries no footprint name; `sourcing_fields("5m 1% 1W", "CUSTOM:R_1206_Kelvin")` already returns the RLM12 data. "`sourcing.py` ... get the new footprint name (test first)" has nothing to change and no red run. The real change is a new `SOURCING["B3U-1000P"]` entry (today it returns empty fields for that value and footprint); TP values for TP8 to TP12 are also unnamed.
- **N8 `fab_p1.sh` function-level test (S3 row, line 122; section 8 line 147).** The script has no function to test and cannot be sourced (it runs on load). Exit 1 means both a missed rule and a failed copper check, so the label must come from `layout_rules.json` (`missed`, `copper_failed`), not from the exit code. Name the extracted function or helper and its file.
- **N9 Evidence checks (S1 row).** `sw-tl3342.yaml` "until S1 removes it or records the double claim" leaves two options. `check_part_evidence.py` is not in CI; `used_in` entries that name R28 or C55 fail `--netlist full-r58.net` until S2. The reverse check (`EVIDENCE_REQUIRED_FOOTPRINTS`) covers only the LED and C_0603; the plan's "or ... extended to 0402 parts and test points" is a choice, not a spec.
- **N10 Order of G-K1 (section 7).** The table puts it between S1 and S2, the text says "before S4", and "on a rejection K3 and a new S2" only makes sense if S2 is already done. Fix one reading.
- **N11 Smaller items.** `PIN_TIES` and the U1 block have no test; the 140 count has no assertion before the S5 package run; the "room per rule and per part already in each land" printout (S4) has no file; CHANGELOG is scheduled only at S6 (rule 13); the 0.15 mm Kelvin gap equals `CLEARANCE` with zero margin (strict DRC at equality not run); library R22 pads are `roundrect` and the plan does not say what shape the halves take; the S3 router lever is an experiment ("toy board", no pass criterion beyond the final `strip` check), which the plan admits.

## 4. Deliverable to verification map (can it fail?)

| Deliverable | Verification in the plan | Can it fail? |
|---|---|---|
| Counts 155 / 80 / 31; 144 / 78 / 22 unchanged | netlist tests | yes |
| R28 (connectivity; not in `MUST_PLACE`) | connectivity test with R1 removed, then R28 | yes |
| C55 to C59 on `+3V3` and GND; rules resolve | netlist and resolution tests | yes |
| U6 limit 4.0 | `pcb_layout_check` on every placed board | yes (placement outcome) |
| Room test | reproducibility only | **weak (B6)** |
| `R_1206_Kelvin` footprint | envelope, gap, courtyard, DRC filter | yes |
| Kelvin symbol | none stated | **no (B1)** |
| Sense nets two pads each | netlist and geometry test | yes |
| `+3V3` pad exclusion (placer) | none | **no (B2)** |
| `strip`, `vias`, `tp9` checks | synthetic and red/green tests | yes; stored-board effect **B3** |
| Picker key | picker test | criterion unsatisfiable as worded (B5) |
| `fab_p1.sh` label | "function-level" test | design missing (N8) |
| Report-only far-load cases | "reported" | **no (B4)** |
| Test points TP1 to TP12 | finished-board test | yes |
| SW1 B3U (constants, golden, sourcing) | container and unit tests | yes (golden poses verified equal today) |
| `MULTI_VIA` and `pcb_fix` keeps both vias | unit tests, red then green | yes |
| Stackup block | conditional on ADR Accepted; readback test | yes if written |
| S4 placement, S5 route | gates (31 of 31, all zero) | yes (stochastic; stop rules exist) |
| Records (HW-018, amendments, ADR-0028, DEV, procedure, TC-206) | `check_traceability.py`, owner approval | document checks only |

## 5. Not run, and how I read the library files

- No KiCad on the host (`import pcbnew` fails) and the Docker daemon is down: **no container test, ERC, DRC, placement or routing was run.** The KiCad library facts (B3U, R_1206, `Device:R_Shunt`) were read from the image layer that is on disk under `/var/lib/docker/containerd/...` (read-only), which is the pinned image's file set.
- I recomputed with pure Python only: counts, pad and strip geometry, `_centre_radius`, `cap_assignment`, the stored `+3V3` distance, the U6 room (alone). I did **not** reproduce the reviewer's grid counts (15 / 15 / 6 / 9), the 639 joint combinations, the placement feasibility or the K1 paste behaviour.
- Reachable by `curl` through the proxy: `datasheet.lcsc.com` (B3U PDF), `jlcpcb.com/impedance`, `lcsc.com`, `ti.com`. The B3U PDF is not in the repository (datasheets live outside it, ADR-0015 item 8; the default folder `/home/ben/...` is absent here), so S1 must download it. An Espressif documentation URL I tried gave no answer (the plan already expects "unreadable").
- The environment recipe for S1 onward (dockerd, KiKit packages, jar) exists only in the journal, not in the repository.

## 6. What flips this to GO

Edit the plan so that: (B1) the Kelvin symbol is a box symbol with the stated pin numbers, or the pads are renumbered with the named table changes; (B2) the placer exclusion has its file (`pcb_place.py`), interface and test row; (B3) copper checks are profile-gated and the stored-board flows keep exit 0; (B4) the report-only power cases have a mechanism, files and a test, and move to S3; (B5) the picker key position and the criterion wording are stated; (B6) the room test has pinned values and floors, or is called a report. Then add N1 to N3 (markers, `test_layout_full.py`, data-structure names), which an implementer would otherwise find only by running the suites. A second readiness pass on the redraft is cheap and should be run by a fresh reviewer.
