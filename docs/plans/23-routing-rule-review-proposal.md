# 23 -- Review of the routing rules RQ-01 and RQ-05 (proposal)

- **Status:** Draft 2 (proposal for the owner; nothing here is approved, no rule, threshold or hash has changed). Draft 1 was reviewed by
  stateless reviewers (record RV-033); this text answers their findings and drops one of the three first changes and narrows the other two.
  The readiness check of draft 2 answered NO-GO (owner decisions open, details missing); section 10 adds the missing details.
- **Date:** 2026-12-11 **Owner:** Ben Spoor (decides); written by the assistant
- **Area:** hw
- **Requirements addressed:** HW-019 (quality gate); related and **not** amended: HW-017 (path width), HW-020 (current bracket)
- **Would amend, if approved:** `docs/standards/hw-quality-rules.md` (Approved 2026-12-08, D66), `scripts/hwq/policy/busy-light.json`,
  `scripts/hwq/thresholds.py`, `scripts/hwq/rules_pcb.py`, `scripts/hwq/approved-hashes.json` (see section 6 for the hash question)
- **Context:** plan 22 section 4.2 (no board passes; the assistant stops and the owner decides); journal
  `docs/journal/2026-12-09-plan-22-s5-final-route.md`
- **EGM review record:** RV-033 (comprehension, three antagonistic reviews; readiness check recorded there)

## 1. Problem

Twelve fresh four-layer routing runs (batches d288 and d0, 2026-12-11) and earlier batches gave no board that passes the gate. After
three generator changes and a per-chain width smoothing, the findings per finished board are in section 5. This document asks
whether RQ-01 (width steps) and RQ-05 (detour) measure the right thing at the right limit. It does **not** ask to relax the
connection, clearance, power-check or USB-pair checks, and it removes no rule.

**Result in one sentence (read this first):** after the review corrections below, a rule change clears only a part of the RQ-01 and RQ-05
findings (RQ-01: 116 to 83; RQ-05: 17 to 5) and no board would pass, because RQ-03 (3 to 11 per board) and the unconnected items
remain. The proposal is therefore about whether two rules are well set, not about getting a pass.

## 2. What the project's own standard says about these rules

- `hw-quality-rules.md`: "All thresholds are project choices: no fabricator or standard demands them."
- RQ-01 is a tidiness rule ("RQ-01 finds the visible defect"). The origin is an external design review of 2026-11-30 ("tracks that
  change width in the middle of a run"). RQ-05 is labelled [measured] [project]: its numbers come from the stored board.
- **What the power check does and does not cover** (corrected from draft 1): `pcb_power_check.py` solves the DC drop of each case and
  re-solves it without tracks narrower than 0.75 x the class width (`full_width_path`; plus `nominal_width_path` for VBUS and VBUS_IC,
  which needs tracks of at least the class width minus 1 micrometre). Its own docstring lists "temperature, copper thickness tolerance,
  current crowding at pads" as not covered. **No check in the project tests the temperature of a narrow piece.**
  `hw/sim/scripts/ampacity.py` is a screening by the IPC-2221 formula and says that it ignores "the length of a narrow stub".

## 3. What outside sources say

Labels: **P** = primary (datasheet, the standard, or the vendor's own tool documentation); **S** = secondary (a tutorial, calculator or
transcript); **C** = commercial content with a sales interest. "Read" says how much of the text the assistant read on 2026-12-11.

| # | Source | What it supports | Label and what was read |
|---|--------|------------------|-------------------------|
| 1 | IPC-2221 / 2221A current formula I = k dT^0.44 A^0.725 (k = 0.048 outer, 0.024 inner; A in mil^2), as quoted by [Digi-Key's calculator](https://www.digikey.com/zh/resources/conversion-calculators/conversion-calculator-pcb-trace-width) and the [pcb-toolkit source](https://docs.rs/crate/pcb-toolkit/latest/source/src/current.rs) | the numbers of section 4 | S. The standard's text was **not** read |
| 2 | [Altium, "IPC 2221 vs. 2152"](https://resources.altium.com/p/ipc-2221-vs-2152-truth-about-pcb-trace-current-ratings), a podcast with a former IPC-2152 task group member | IPC-2221 data are from traces "taken off the board and tested in free air"; the "10-degree C rise concept is really only good for a given technology"; the temperature varies along a trace and the peak is what counts. It does **not** say which way IPC-2221 errs for these boards and does not discuss short narrow sections | S. About 55 % read verbatim, the rest a summary |
| 3 | [Altium, rule "SMD Neck-Down"](https://altium.com/documentation/altium-designer/pcb-smt-rule-smd-neck-down) | a CAD tool limits the track width at an SMD pad as a percentage of the pad. This is the neck **at a pad**, which our RQ-01 already allows | P. Model extraction of the page |
| 4 | [Altium knowledge base, escape-area width reduction](https://www.altium.com/documentation/knowledge-base/altium-designer/automatic-trace-width-reduction-in-connector-escape-areas) | reduced width where the preferred width does not fit is normal practice (8 mil to 6 mil in the example); a separate "Routing Neck-Down" rule can set "the maximum permitted length of routing that is narrower". The page says nothing about current and gives no length value | P. Read in full. **The only source that supports a rule on the length of a narrow stretch; it gives no number** |
| 5 | [TI TUSB4041I datasheet, 7.4.1.3](https://www.ti.com/document-viewer/TUSB4041I/datasheet/GUID-2D68BDD7-9C40-4540-A0C6-3B06E0C5189B) | USB 2.0 pair: "do not exceed 50 mils relative trace length difference" (1.27 mm); 90 ohm +/-10 %; avoid 90 degree turns | P. Read. Supports **no change** of RQ-06 (ours is 0.5 mm) |
| 6 | Acid traps: [NextPCB](https://www.nextpcb.com/blog/acid-traps), [Cadence](https://resources.pcb.cadence.com/blog/are-acid-traps-still-a-problem-for-pcbs) | the old rule "avoid acute angles"; fabricators differ | C. NextPCB snippet; Cadence body not loaded. Supports **no change** of RQ-03 |
| 7 | [Espressif ESP32-C3 hardware design guidelines](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/pcb-layout-design.html) | layout advice for the module (power traces, strapping pins) | P. **Not read.** To be read before the owner decides on C |

Not used (draft 1 listed them): the Pulsonix page and the DEV Community blog (snippets only, no support for any number here).
**Not obtained:** the text of IPC-2221B and IPC-2152, the USB 2.0 specification, the fabricator's rules for narrow tracks. **No source
gives a length limit for a narrow piece, a current limit for a short narrow piece, or a detour limit.** The values in section 5 are
therefore project judgement supported by calculation, and are labelled so.

## 4. Evidence from our boards

All counts come from committed scripts and data (section 8): `hw/sim/scripts/neck_pieces.py` and `detour_excess.py`, results in
`docs/verification/reports/plan-23-data/`. They were run on **post-processed copies** of the 12 finals (the per-chain width smoothing of
commit cd38fa5 applied; no finishing passes), not on finished boards. The 12 boards share one netlist, placement family and router: the
steps repeat at the same places, so the 116 findings are not 116 independent samples (77 narrow pieces; the table in section 5 shows the run to run spread).

**Findings are not pieces.** A narrow piece between two wide tracks gives two findings. A piece is the maximal chain of segments of one net,
layer and width that meet in plain two-segment nodes (no pad, via or branch); its length is the sum over the chain. 116 findings are 77
pieces; 47 pieces have two segments, 27 one, 3 more than two. (Draft 1 measured one segment only; that overstated what rule A clears:
84 of 116 against 60 by chain length.)

Minimum widths by IPC-2221 (outer layer, 35 um, 10 K rise; `ampacity.width_mm`), against the currents of `pcb_power_check` and `pcb_rules`:

| Rail | Design current and its source | IPC-2221 minimum width | Class width (rating) | Router's narrow piece (rating) |
|------|-------------------------------|------------------------|----------------------|--------------------------------|
| +3V3 | 0.5 A, the +3V3 case of the power check (analyst assumption; `pcb_rules` says about 0.35 A for the ESP32-C3 alone: 0.071 mm) | 0.115 mm | 0.30 mm (1.00 A) | 0.225 mm (0.81 A) |
| +5V | 1.0 A for the U7 to U8 case (analyst assumption); the LED ring cases use `RING_CURRENT_A` = 1.72 A (the HW-020 maximum) and the plane carries it | 0.30 mm at 1.0 A; 0.635 mm at 1.72 A | 0.60 mm (1.65 A) | 0.45 mm (1.34 A) |
| VBUS, VBUS_IC | up to 1.72 A (HW-020 bracket maximum) | 0.635 mm | 0.65 mm (1.75 A): **margin 2 %** | 0.4874 mm (1.42 A); about 15.5 K rise for a long piece |

- The class width of VBUS and VBUS_IC already sits at the IPC-2221 minimum for the current. A 25 % narrower piece has no margin at 10 K.
  HW-017 (Approved) says the VBUS_IC path "is as wide as the VBUS path before it", and `pcb_pick` rejects a board whose VBUS path has a track
  narrower than the class width (`nominal_width_path`).
- The class width of +5V (0.6 mm, 1.65 A) is already below the 1.72 A of the ring cases; the power check says the plane carries that
  current. Which current is steady and which is the 10-minute fault test of HW-020 (6) is not separated in the project texts I read.
  This is an **open question for the owner that exists today, independent of this proposal.**
- Layers: the table is for outer layers. Inner layers at 0.5 oz (15.2 um, k = 0.024) rate about half; on the 4-layer board the +5V plane
  shunts narrow outer pieces, which is not true on 2 layers.
- The 0.75 share that draft 1 used is **not** an independent argument: the power check chose it on 2026-11-19 so that it "keeps the router's
  neck-down at pads", and the router narrows to 75 % every time. The reasoning was circular and is dropped. A current-based minimum replaces it.

## 5. Proposed changes (draft 2)

**A. RQ-01: a neck-down on the +3V3 rail only.** A narrow piece (the whole chain, section 4) is accepted when:
1. the net is +3V3 (named in the policy, with its minimum width and length limit; any other rail stays strict, which is also the default
   for a rail that is added later);
2. the piece is on F.Cu or B.Cu;
3. its width is at least **0.173 mm**: 1.5 times the IPC-2221 width for the 0.5 A case at 10 K (judgement: the factor 1.5 has no outside source);
4. its summed length is at most **2.0 mm** (judgement: Altium's escape-area page supports a length rule but gives no number).
The old neck at a pad (at most 0.6 mm, ends in a pad) stays. There is **no** condition on the power check (draft 1's condition 4 only
repeated condition 2 and `hwq` cannot read the power check). The current of the rail is the stated reason; the heating of the piece is
covered by the 1.5 margin and by the screening in section 7, not by a new check.

*+5V, VBUS and VBUS_IC are not proposed.* VBUS and VBUS_IC have no margin (section 4) and HW-017 conflicts. +5V needs the current basis first.
They stay as they are, so a narrowing there stays a finding; the other ways to remove it are in section 6.

Effect on the 12 boards: +3V3 pieces that qualify clear 33 of the 116 findings (to 83). The first draft (75 % share, four rails, chain length) would
have cleared 60 (to 56). Per run:

| Run | RQ-01 after smoothing | after A (+3V3) | (draft 1, four rails) | RQ-05 now | RQ-05 with C | RQ-03 | RQ-02 | RQ-04 | RQ-06 |
|-----|----|----|----|----|----|----|----|----|----|
| d288/run1 | 7 | 3 | 3 | 2 | 1 | 6 | 0 | 0 | 0 |
| d288/run2 | 7 | 7 | 6 | 2 | 0 | 8 | 1 | 0 | 0 |
| d288/run3 | 8 | 4 | 3 | 1 | 0 | 10 | 0 | 1 | 0 |
| d288/run4 | 19 | 10 | 7 | 2 | 1 | 7 | 1 | 0 | 0 |
| d288/run5 | 0 | 0 | 0 | 1 | 0 | 11 | 1 | 1 | 0 |
| d288/run6 | 5 | 5 | 4 | 1 | 1 | 4 | 0 | 0 | 0 |
| d0/run1 | 19 | 15 | 6 | 0 | 0 | 9 | 0 | 0 | 0 |
| d0/run2 | 9 | 9 | 8 | 2 | 1 | 3 | 0 | 0 | 0 |
| d0/run3 | 21 | 13 | 8 | 2 | 1 | 4 | 0 | 2 | 3 |
| d0/run4 | 7 | 5 | 4 | 2 | 0 | 6 | 1 | 0 | 0 |
| d0/run5 | 7 | 7 | 3 | 1 | 0 | 9 | 0 | 0 | 0 |
| d0/run6 | 7 | 5 | 4 | 1 | 0 | 4 | 0 | 0 | 0 |
| Sum | 116 | 83 | 56 | 17 | 5 | 81 | 4 | 4 | 3 |

(RQ-02 to RQ-06 and RQ-05 "now" are from the gate run of each run, before the smoothing; RQ-01 columns are on the smoothed copies. Unconnected
items are not in the table: 0 to 9 per run.) **No run would pass.**

**B. Power check tolerance (draft 1, item B): withdrawn.** On the best board the router wrote 0.4874 mm for VBUS and the check needs
0.4875 mm, so `full_width_path` fails by 0.1 micrometre. But `nominal_width_path` fails for any narrowed VBUS piece in any case
(it needs the class width minus 1 micrometre), so a tolerance on `full_width_path` alone changes no verdict of `pcb_pick`. The
observation is kept for the owner: a VBUS path narrowed by the router fails two power-check outputs, and fixing the rounding alone would not
help. A tolerance would also have to be defined for `nominal_width_path`, and it touches a hash-controlled file, which draft 1 did not allow for.

**C. RQ-05: an absolute allowance for three named slow nets.** The ratio stays at 1.5 for every net. A net named in the policy list
`detour_slow_nets` (**GPIO8 strap, CC1_IC, CC2_IC**) is also accepted when its routed length exceeds its pad distance by at most **5 mm**
(judgement). Nets of a policy diff pair are never in the list. The list is closed: LED data, GATE_OK_RB (firmware safety, SW-009), GPIO0
and any new net keep the ratio only.
- Reason (calculation, no outside source): these nets are DC or slow (strap level, CC detection, the gate level). On FR-4 a signal needs
  about 6 to 7 ps per mm (general figure, not sourced), so 5 mm is about 35 ps against edges of the order of a nanosecond. Crosstalk, loop area
  and ESD behaviour of an extra 5 mm were **not** estimated; the CC lines are near the connector.
- Why a closed list and not "all signal nets": draft 1 said "DC or slow nets" but applied the allowance to every two-pad net, including
  any future fast net, and the OR rule would accept a ratio of 2.7 on a 3.1 mm net (allowance max(0.5 d, 5 mm)). With the list, the effect is limited to three
  nets that the generator already routes first (`ROUTE_FIRST`) and that still fail in a seed dependent way.
- Effect: RQ-05 17 to 5 findings on the 12 boards (the five left are LED_BUF 2, GPIO0 1, D17 DIN 1, GATE_OK_RB 1).
- **Hold-out** (29 earlier boards of batches b0, b96, b192, b288 and c288, not used to choose the value): 35 findings; the three listed nets
  account for 27 (GPIO8 20, CC1_IC 4, CC2_IC 3); at 5 mm, 26 are cleared and one CC1_IC case (5.62 mm) is not; the other 8 findings are on unlisted nets and stay.
  The value is therefore not tuned to the fresh 12; the hold-out is close to the same.

**Unchanged:** RQ-02, RQ-03, RQ-04, RQ-06, RQ-07, all DRC checks, the unconnected-items check, the power check, HW-017.

## 6. Alternatives and open decisions

| Option | Effect | Against |
|--------|--------|---------|
| 1. Do nothing | the rules stay; best board RQ-01 19, RQ-03 7, RQ-05 2 and a failing power check (VBUS, two outputs) | no board passes with the present router and clean-up |
| 2. A (+3V3) and C, as above | RQ-01 116 to 83, RQ-05 17 to 5; no board passes | modest gain; RQ-03 and unconnected remain; a rule change made while nothing passes can look like tuning (section 7) |
| 3. Change the source instead: class widths (`pcb_rules.NET_WIDTH`) or a two-tier preferred and minimum width per rail, so the router's 75 % falls inside the rule; or room for the rail (clearance or placement) | removes the cause, not the rule | a generator change that needs its own plan; the 75 % step remains a step for RQ-01 |
| 4. A deviation (`DEV-nnn`) per rule with waiver ceilings (as DQ-05) | rules unchanged | a waiver per board states no rule |
| 5. Remove RQ-01 and RQ-05 | no findings | loses the check against a real 0.15 mm piece in a 0.65 mm rail |

**Open for the owner (independent of A and C):**
- the +5V class width (0.6 mm, 1.65 A) against 1.72 A in the ring cases, and which current is steady and which is the HW-020 test;
- VBUS and VBUS_IC: HW-017 and `nominal_width_path` say the path is as wide as the class width; the router narrows it by 25 %. Either the
  router is stopped from narrowing these two nets (placement, clearance, routing first with room) or the requirement and the check change; this
  needs an ADR, not a threshold.

**Which files control what (answer to a review finding):** the thresholds file and the policy are hash-controlled; `rules_pcb.py`, where the
rule logic sits, **is not** (`approved-hashes.json` lists the policy, `thresholds.py`, `strict.kicad_dru`, `known-open-violations.json`, the
criteria file, `gnd_coverage.py`, `pcb_power_check.py` and `pcb_layout_check.py`). A and C change logic in `rules_pcb.py`. The proposal therefore
puts every new number (minimum width, length limits, the slow-net list and its allowance) in the policy file (hashed; `thresholds.py` gets no new field) and asks the owner
to decide whether `rules_pcb.py` joins the controlled files (and the gate's `tool_files` and HW-019 (5)). Until then an approval of A and C
is an approval of the hashed numbers plus a code change that is not covered by a hash.

## 7. Verification plan (if approved)

Tests (each with a passing and a failing case; the boundary values in the list are the ones to test):
- **A, in `hwq`:** a piece of several segments measured as a chain (1.0 mm in two segments passes, 2.01 mm fails); width 0.173 passes and 0.17 fails;
  a piece on an inner layer fails; a narrow piece on VBUS, VBUS_IC, +5V and a signal net is not accepted; a step at a node with three ends
  (a limit of the existing check, stated in the standard) is still not seen. The first tests exist in `hw/sim/scripts/test_neck_pieces.py` (analysis
  side); the rule's own tests go to `scripts/tests/`.
- **C:** excess 5.0 mm passes and 5.01 mm fails on a listed net; the same excess on an unlisted net fails; a diff-pair net is never relaxed;
  the ratio branch still works; pad distance exactly 3 mm.
- **Policy and generator numbers:** a test that the rail names and class widths used by the rule (the policy key `rail_necks` names the rails; the class
  width of a rail is read from `pcb_rules.NET_WIDTH` **by the test only**, as text) agree, and that the numbers in the standard text equal the policy values
  (the existing standard-versus-`thresholds.py` test covers scalars of `thresholds.py` only; it needs a second test for the policy numbers).
- **Regression:** the gate on the 12 finals and the 29 hold-out boards before and after (counts by rule), and on the stored board
  (`hw/kicad/board/busy_light.kicad_pcb`), with the difference reported even when no board passes; the committed scripts reproduce the
  tables of this document.
- **Not covered, stated:** no thermal analysis of a short narrow piece exists; a 1-D estimate for the +3V3 piece at 0.5 A with the numbers of
  `ampacity.py` and the copper of `pcb_power_check` can be added (`hw/sim/`); the fabricator's minimum width and etch tolerance for 0.225 mm
  pieces were not checked (the JLCPCB capability pages are in the guardrails list and were not re-read); `regulatory-check` was not run.

Process if approved: new Draft revision of the standard with a decision row in the journal (new hashes in the same row, as the hash test
requires), a `CHANGELOG.md` entry, `check_traceability.py`, an ADR-0033 note or a new ADR for the rule change, and the checker change in its own
commit (the generator does not change: guardrails section 8 is met).

## 8. Evidence and its limits

- Scripts (committed with tests): `hw/sim/scripts/neck_pieces.py` (+ test), `hw/sim/scripts/detour_excess.py` (+ test). Data:
  `docs/verification/reports/plan-23-data/` (per-piece and per-net results, with the work-folder paths of the boards as provenance).
  The boards themselves are not stored (nothing is stored); the counts can be reproduced only with the work folder
  `~/Programming/busy-light-tools/s5-2026-12-09/`.
- **Fitting.** Three numbers are judgement and were chosen with the boards in view: 0.173 mm (a margin factor on a current), 2.0 mm, 5 mm. The 5 mm
  was checked on 29 boards that were not used to choose it; the others were not. The sensitivity of A to the length limit can be read in the data file.
- **Independence.** The assistant wrote the rules, the thresholds and this change; the review by stateless reviewers (RV-033) is one input.
- **Sources.** The standards were not read; the current figures are the assistant's calculation with a formula as quoted by calculators.
- **Sequence.** Plan 22 section 4.2 says the owner decides when no board passes. A rule change made now would not give a pass.

## 9. Questions for the owner

1. A (+3V3 only) and C (three named nets, 5 mm): approve, change the numbers, or leave the rules as they are?
2. Should `rules_pcb.py` join the hash-controlled files (needed if A and C are approved)?
3. VBUS, VBUS_IC and +5V: open an ADR on the router narrowing and on the +5V current basis (section 6), or leave them as findings?
4. Read the Espressif guidelines (source 7) and run the +3V3 thermal estimate before you decide?

## 10. Implementation addendum (answers the readiness check; applies only after the owner approves section 9)

**Policy file `scripts/hwq/policy/busy-light.json` (hashed).** Two new top-level keys; `policy.KEYS` and the `Policy` dataclass get the same
two names (an unknown key is an error today, `_check_keys`):
- `"rail_necks": {"+3V3": {"min_width_mm": 0.173, "max_length_mm": 2.0}}` -- parsed to `Policy.rail_necks: dict[str, tuple[float, float]]`
  (net name without the leading slash, as the other keys; `min_width_mm` and `max_length_mm` positive, else `PolicyError`). A rail that is not
  a key stays strict.
- `"detour_slow_nets": {"nets": ["CC1_IC", "CC2_IC", "Net-(U9-GPIO8_(strap))"], "max_excess_mm": 5.0}` -- parsed to
  `Policy.detour_slow_nets: tuple[tuple[str, ...], float]`. The strings are the names as `hwq` prints them (the board file has `/CC1_IC`; the
  loader drops the slash, see the RQ-05 findings in `plan-23-data`). A listed net that is also in a `diff_pairs` leg is a `PolicyError`.

**`scripts/hwq/thresholds.py`:** no change. **`scripts/hwq/rules_pcb.py`:**
- `rq01_width_continuity`: a flagged node (width step, not a pad neck) is cleared when its narrow side belongs to a *piece* that is on F.Cu or B.Cu,
  whose net is a key of `policy.rail_necks`, whose width is at least `min_width_mm` (tolerance 1e-6 mm, `WIDTH_EPS`) and whose summed length is at
  most `max_length_mm`. The piece is found as in `hw/sim/scripts/neck_pieces.py::_chain` (segments of one net, layer and width joined in plain two-segment
  nodes); the function moves into `rules_pcb.py` and the analysis script imports it from there. The existing neck at a pad (at most `neck_max_mm`, far end
  on a pad) is tested first and is unchanged. The signature of `rq01_width_continuity(board, policy, th)` is unchanged (the policy was `del`eted
  there; it is now used).
- `rq05_detour`: `skip` stays rails and ground. A net is not a finding when its name is in `policy.detour_slow_nets` and routed length minus pad
  distance is at most `max_excess_mm`; a net in a `diff_pairs` leg is never exempted by this branch.

**Standard `docs/standards/hw-quality-rules.md`:** a new Draft revision (Draft 4), rows RQ-01 and RQ-05 reworded, labels [project] [measured], a note naming the
policy keys; the owner's decision gets the next journal row after D78 in `docs/journal/2026-12-08-plan-22-hardware-gate.md`'s numbering
(the number is taken when the decision is made) with the new SHA-256 of the policy file in the same row (the hash test requires it). ADR: a note in
ADR-0033; no new ADR for A and C. If the owner opens the VBUS, VBUS_IC and +5V question (section 9, 3), that is a separate ADR.

**Tests (written with the code, in `scripts/tests/`):** `test_hwq_rules_pcb.py` (or the file that holds the RQ tests) gets the boundary cases of
section 7; `test_hwq_policy.py` gets the two keys (valid, missing, unknown net, a listed net in a diff pair); a new test compares the policy numbers with the
standard text. `hw/sim/scripts/test_neck_pieces.py` keeps testing the analysis. Review record: RV-033 exists (this review).
