# 23 -- Review of the routing rules RQ-01 and RQ-05 (proposal)

- **Status:** Draft (proposal for the owner; nothing here is approved, no rule, threshold or hash has changed)
- **Date:** 2026-12-11 **Owner:** Ben Spoor (decides); written by the assistant
- **Area:** hw
- **Requirements addressed:** HW-019 (quality gate), HW-017 (power path width), HW-020 (current bracket)
- **Amends, if approved:** `docs/standards/hw-quality-rules.md` (Approved 2026-12-08, D66), `scripts/hwq/thresholds.py`,
  `scripts/hwq/rules_pcb.py`, `scripts/hwq/approved-hashes.json`, and for item B `hw/kicad/gen/pcb_power_check.py`
- **Context:** plan 22 section 4.2 (no board passes; the assistant stops and the owner decides); journal
  `docs/journal/2026-12-09-plan-22-s5-final-route.md`
- **EGM review record:** none yet (offer: run `egm-review` on this text before the owner decides)

## 1. Problem

Twelve fresh four-layer routing runs (batches d288 and d0, 2026-12-11) and four earlier batches produced no board that passes the
gate. After three generator changes (pad exits, USB pair, corners) and a per-chain width smoothing, the remaining findings are:

| Rule | Findings per finished board | Cause |
|------|----------------------------|-------|
| RQ-01 width steps | 0 to 21 (116 on the 12 boards) | the router narrows a rail by 25 % where the neighbours are too close |
| RQ-05 detour | 0 to 2 | GPIO8 strap, CC1/CC2, LED data, GATE_OK_RB, GPIO0 |
| RQ-03 hairpins | 3 to 11 | real sharp corners (not in this proposal) |
| unconnected items | 0 to 9 | not a rule question (not in this proposal) |

This document asks whether RQ-01 and RQ-05 measure the right thing at the right limit. It does **not** ask to relax the
connection, clearance, power-check or USB-pair checks, and it does not remove any rule.

## 2. What the project's own standard says about these rules

- `hw-quality-rules.md`, labels paragraph: "All thresholds are project choices: no fabricator or standard demands them."
- RQ-01 is a tidiness rule. Its note says the minimum width of a power path stays in `pcb_power_check.py` (voltage drop,
  full-width path) and that "RQ-01 finds the visible defect" (the origin is an external design review of 2026-11-30: "tracks that
  change width in the middle of a run").
- RQ-05 carries the labels [measured] [project]: the 1.5 ratio and the 3 mm distance were set from the stored board, not from a source.
- RQ-06 (USB pair, 0.5 mm skew) says the same: a project choice that "can change by owner decision".

So the rules are ours to change, with your approval, and the electrical safety of a narrow piece has its own check.

## 3. What outside sources say

Quality labels: **P** = primary (vendor datasheet or the standard); **S** = secondary (a vendor's tutorial, calculator or blog);
**C** = commercial content with a sales interest. "Read" means the assistant read the text on 2026-12-11; a model-written
summary of a page is marked.

| # | Source | What it supports | Label, what was read |
|---|--------|------------------|----------------------|
| 1 | IPC-2221 / IPC-2221A conductor current formula, I = k dT^0.44 A^0.725 (k = 0.048 external, A in mil^2, dT in degC), as quoted by [Digi-Key's trace-width calculator](https://www.digikey.com/zh/resources/conversion-calculators/conversion-calculator-pcb-trace-width) and the [pcb-toolkit source](https://docs.rs/crate/pcb-toolkit/latest/source/src/current.rs) | width and current of a conductor; used for the numbers in section 4 | S. The standard's own text was **not** read (not available to the assistant) |
| 2 | [Altium, "IPC 2221 vs. 2152: The Truth About PCB Trace Current Ratings"](https://resources.altium.com/p/ipc-2221-vs-2152-truth-about-pcb-trace-current-ratings) (a podcast transcript with a former IPC-2152 task group member) | IPC-2221 data come from traces "taken off the board and tested in free air"; IPC-2152 was measured on a 0.7 mm polyimide board with no planes; "The 10-degree C rise concept is really only good for a given technology"; the peak temperature of a trace varies along its length | S. About 55 % read verbatim, the rest a summary. It does not discuss short narrow sections |
| 3 | [Altium, SMT rule "SMD Neck-Down"](https://altium.com/documentation/altium-designer/pcb-smt-rule-smd-neck-down) | a commercial CAD tool has a neck-down rule: "the maximum ratio of the track width to the SMD pad width, expressed as a percentage" | P (tool documentation); page text came through a model extraction. It gives no electrical reason |
| 4 | [Altium knowledge base, "Automatic Trace Width Reduction in Connector Escape Areas"](https://www.altium.com/documentation/knowledge-base/altium-designer/automatic-trace-width-reduction-in-connector-escape-areas) | reduced width where the preferred width does not fit is normal practice (8 mil to 6 mil in the example); a separate "Routing Neck-Down" rule can "define and validate the maximum permitted length of routing that is narrower than the preferred width"; the page says nothing about current | P. Read in full. The page leaves the current check to the designer |
| 5 | [Pulsonix, "Auto Necking"](https://pulsonix.com/docs/options/idh_auto_necking) | a second commercial tool narrows a track at a pad as a percentage of the pad | P. Search snippet only |
| 6 | [DEV Community, teardrops and trace necking](https://dev.to/abc_8b09c7009ee0029b85665/teardrop-pads-and-trace-necking-the-dfm-trick-that-cut-our-drill-breakout-defects-by-60-1dgk) | width transitions should be gradual (taper under 30 degrees, at least three times the width change in length) | C. Snippet only; numbers not verified |
| 7 | [TI TUSB4041I datasheet, section 7.4.1.3 "Differential Pairs"](https://www.ti.com/document-viewer/TUSB4041I/datasheet/GUID-2D68BDD7-9C40-4540-A0C6-3B06E0C5189B) | USB 2.0 pair: "do not exceed 50 mils relative trace length difference" (1.27 mm), "Eight inches is the maximum recommended trace length", 90 ohm +/-10 %, avoid 90 degree turns (bends of 135 degrees or more) | P. Read. A TI Precision Labs video and the TUSB7320 datasheet quote 150 mil for the same limit (search snippets, not read) |
| 8 | Acid traps and acute angles: [Cadence, "Are Acid Traps Still a Problem for PCBs?"](https://resources.pcb.cadence.com/blog/are-acid-traps-still-a-problem-for-pcbs), [NextPCB](https://www.nextpcb.com/blog/acid-traps) | the old rule "avoid acute angles"; fabricators differ and the risk is judged from the final copper | C. Cadence body text did not load (only the heading); NextPCB snippet only |
| 9 | [Espressif ESP32-C3 hardware design guidelines](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/pcb-layout-design.html) | the chip's own layout rules (power traces, strapping pins) | P. **Not read.** Open question, section 8 |

**Not obtained:** the text of IPC-2221B, IPC-2152 and IPC-7351, the USB 2.0 specification and the fabricator's own rules for the
limits asked about. No source read says how much current a short narrow section of a longer wide track may carry; source 2 says the
peak temperature along a trace is what counts, which favours a length limit, and source 4 shows that tools provide one.

What this supports, in plain words:
1. Narrowing a track where the neighbours leave no room is ordinary practice in commercial tools (sources 3 to 5). Tools offer a
   rule for the **length** of the narrow region (source 4), and they leave the current to the designer.
2. The current rating of a narrow piece is a question about the peak temperature (source 2). It needs a calculation, not a ban
   on any change of width.
3. The USB pair limit of the project (0.5 mm) is already tighter than the TI limit of 50 mil (1.27 mm). No change is proposed.
4. The "no acute angle" rule (RQ-03) matches common fabricator advice (source 8, commercial). No change is proposed.

## 4. Evidence from our boards

The 116 RQ-01 findings of the 12 finished boards (after the per-chain smoothing; script `post2.py` and the counting scripts are in the work
folder, not committed):

- The narrow pieces are 75 % of the rail width in 100 of 116 cases (0.4874 / 0.65, 0.45 / 0.6, 0.225 / 0.3). The router does this
  by itself at tight spots (`pcb_rules.clamp_track_width` documents it). 75 % is also the share that `pcb_power_check.WIDTH_SHARE` has used since
  2026-11-19 (batch p1b7), before the present runs.
- Lengths of the narrow pieces: 66 of 116 at most 0.6 mm, 89 at most 1 mm, 100 at most 2 mm; the longest are 5.7, 6.1, 7.1 and 15.3 mm.

Calculation (source 1, outer layer, 1 oz = 1.378 mil, dT = 10 degC). These are the assistant's own numbers; the formula was not checked
against the standard text:

| Rail | Class width | Rating at class width | Narrow width | Rating at narrow width | Current needed |
|------|-------------|-----------------------|--------------|------------------------|----------------|
| +3V3 | 0.30 mm | 1.00 A (as in `pcb_rules.py`) | 0.225 mm | 0.81 A | about 0.35 A (same file) |
| +5V | 0.60 mm | 1.65 A | 0.45 mm | 1.34 A | per the power check cases (drop 13 mV on the best board, limit 50 mV) |
| VBUS, VBUS_IC | 0.65 mm | 1.75 A | 0.4874 mm | 1.42 A | up to 1.72 A (HW-020 bracket) |

A long piece of 0.4874 mm at 1.72 A would rise about 15 degC instead of 10 degC (same formula). A piece of 1 mm between wide tracks is
cooled by the wide copper on both sides (source 2: the temperature varies along the trace), but I have **no source and no
simulation** that quantifies it. For the USB rails the length limit is therefore kept short and a thermal analysis in
`hw/sim/` is part of the verification plan (section 7).

A separate finding (item B): on the best board (d288/run4) `pcb_power_check` reports `full_width_path: false` for VBUS with a drop of only
10 mV. The router wrote 0.4874 mm; the check requires at least 0.75 x 0.65 = 0.4875 mm. A difference of 0.1 micrometre makes the check fail.

## 5. Proposed changes

**A. RQ-01: a second kind of neck-down on rails (amends the standard text and `rq01_width_continuity`).**
A narrower piece inside a run is accepted when all of these hold:
1. the net is a rail with a current-based width (`pcb_rules.NET_WIDTH`);
2. the piece is at least 0.75 of the rail's class width (the share of the power check; tolerance 1 micrometre);
3. the piece is at most L long, L = 1.0 mm for VBUS and VBUS_IC and 2.0 mm for +5V and +3V3;
4. the full-width path of the power check passes (checked by the gate run, not by `hwq`, which stays free of KiCad).
The old neck at a pad (at most 0.6 mm, ends in a pad) stays as it is. A width step that does not meet 1 to 3 is still a finding.

Sensitivity (of the 116 findings, ratio at least 0.75 and the length limit; the limit is not fitted to a pass, the table lets the owner pick):

| Length limit | VBUS | VBUS_IC | +5V | +3V3 | Sum |
|--------------|------|---------|-----|------|-----|
| at most 1.0 mm | 16 | 8 | 18 | 32 | 74 |
| at most 2.0 mm | 17 | 8 | 22 | 38 | 85 |
| proposed (1.0 / 1.0 / 2.0 / 2.0) | 16 | 8 | 22 | 38 | 84 |

32 findings stay (narrower than 75 % or longer than the limit); they remain findings.

**B. Power check: tolerance of 1 micrometre on `WIDTH_SHARE`** (`hw/kicad/gen/pcb_power_check.py`, a hash-controlled file). It removes
a failure that no engineering reason supports. Small, independent of A.

**C. RQ-05: an absolute allowance next to the ratio.** A two-pad signal net is accepted when its ratio is at most 1.5 **or** the routed
length exceeds the pad distance by at most 5 mm. The ratio alone fails a net of 4.3 mm that is routed 7.3 mm for no electrical reason. The
findings on the 12 boards have these excesses: GPIO8 strap 2.8 to 4.6 mm, CC1_IC 2.2 and 4.1 mm, CC2_IC 2.5 mm, GATE_OK_RB 4.3 mm, D17 DIN 4.1 mm,
LED_BUF 3.7 and 5.7 mm, GPIO0 19.1 mm. A limit of 5 mm accepts all but one LED_BUF case and GPIO0 (a real detour: stays a finding).
Reason: the nets are DC or slow (strap, CC, 800 kHz LED data); a signal travels about 6 to 7 ps per mm on FR-4 (a general figure,
not sourced here), so 5 mm costs about 35 ps. The pairs of the policy (USB) keep RQ-06. **No outside source was found that sets a
detour limit**; the proposal rests on the calculation, and source 9 (Espressif) is open.

**Unchanged:** RQ-02, RQ-03, RQ-04, RQ-06, RQ-07, all DRC checks, the unconnected-items check, the power check (except B).

## 6. Alternatives

| Option | Effect | Against |
|--------|--------|---------|
| 1. Do nothing | the frozen rules stay; the best board still fails RQ-01 (about 19), RQ-03 (7), RQ-05 (2) | no board passes with the present router and clean-up; more work with an unknown end |
| 2. Amend A, B, C (recommended) | removes the rule-side part of RQ-01 and RQ-05; keeps a check on the current | RQ-03 and the unconnected items remain; the change is easy to read as "tuned to pass" (section 8) |
| 3. Waive each finding by a deviation (`DEV-nnn`, ceilings as DQ-05) | the rules stay; each board gets a waiver list | a waiver per board and per run does not state a rule; the guardrail asks that a waiver has a reason |
| 4. Remove RQ-01 and RQ-05 | no findings | loses the check against real defects (a 0.15 mm piece in a 0.65 mm rail) |

## 7. Verification plan (if approved)

- `hwq` tests with a passing and a failing synthetic board for each new branch (ratio just below 0.75, length just above L, a rail and a
  signal net, a piece with and without a pad); a test that the standard's threshold table equals `thresholds.py` (exists).
- A test for item B (0.4874 mm on a 0.65 mm rail passes, 0.48 mm fails).
- The gate on the 12 finals: the table of section 1 again, with the change in counts. The effect is reported even if no board passes.
- A thermal estimate for a 1 mm piece of 0.4874 mm between 0.65 mm tracks at 1.72 A (a result in `hw/sim/`, with the method and its limits).
  Until it exists, A for VBUS and VBUS_IC is **not** established, and the owner can approve A for +5V and +3V3 only.
- Hashes: `approved-hashes.json` is updated only with the owner's approval of this document. The generator is not changed in the same commit
  (guardrails section 8).

## 8. Risks and limits, stated plainly

- **Fit to the data.** The length limits were chosen with the finished boards at hand. The 0.75 share was not (it dates from 2026-11-19); the
  5 mm limit and L are judgement. Section 5 shows the sensitivity so you can choose another value.
- **Sources.** The standards themselves were not read; the current figures come from the formula as quoted by calculators. No source
  says how much a short narrow piece may carry. The thermal estimate (section 7) is needed before VBUS is accepted.
- **Independence.** The assistant wrote the rules, the thresholds and now this change. The standard asks that a pass is not independent evidence until
  the owner approves the thresholds; an `egm-review` of this text by stateless reviewers is offered before you decide.
- **Not solved.** Even with A, B and C, RQ-03 (3 to 11 per board) and the unconnected items remain; no board would pass yet.
- **Fab.** The fabricator's minimum width and the effect on yield were not checked for 0.225 mm pieces (the JLCPCB capability pages are in the
  guardrails list but were not re-read for this proposal).

## 9. Questions for the owner

1. Approve A, B and C, a subset, or none? (B alone is a small correction.)
2. For A: the limits L of 1.0 and 2.0 mm, or other values, and VBUS and VBUS_IC only after the thermal estimate?
3. For C: the 5 mm allowance, or leave RQ-05 as it is?
4. Run `egm-review` on this text first?
