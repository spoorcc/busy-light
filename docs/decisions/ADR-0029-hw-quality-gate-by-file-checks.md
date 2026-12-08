# ADR-0029: Hardware quality gate by independent file checks

- **Status:** Accepted (owner, Ben Spoor, 2026-12-08, plan 22 gate G0, decision D66 in `docs/journal/2026-12-08-plan-22-hardware-gate.md`; recorded by the assistant). Its report-only clause no longer applies (ADR-0033). Was Proposed (written after the goldfish review RV-023 asked for the choice to be recorded)
- **Date:** 2026-12-02
- **Deciders / reviewers:** Ben Spoor (owner, decides); assistant (author); RV-023 (AI reviewers, not independent of the author)
- **Related:** HW-019, HW-009, HW-008, plan 12 (`docs/plans/12-stricter-hw-quality-gate.md`), `docs/standards/hw-quality-rules.md`, `docs/process/hw-generated-design-guardrails.md`. ADR number 0028 is reserved by plan 11.

## Context and problem
An external design review of the stored P1 board found a schematic and a layout that pass ERC and DRC but are not tidy,
not explained and not consistent (plan 12 section 1). The existing gate asks whether the design is legal. The project
needs a gate that asks whether the design is tidy and explained, that a generator cannot switch off (guardrails section 2),
and that runs in CI. Not known yet: whether KiCad loads the strict rule file (plan 12 S6), and which numbers are right.

## Decision criteria
| Criterion | Weight (1-5) | Source |
|-----------|--------------|--------|
| Independent of the generators (cannot be satisfied by the code that made the design) | 5 | guardrails section 2 |
| Fails on a rule, with a number (not advice) | 5 | CLAUDE.md rule 4 and 6; review findings F1 to F8 |
| Runs without KiCad (this session, a lean CI job) and with it | 3 | plan 12 A1 |
| Testable with negative cases | 4 | CLAUDE.md rule 6 |
| Cost to build and to maintain | 2 | - |
| Evidence that the checker reads the file the way KiCad does | 4 | guardrails rule 4 |

## Alternatives considered
### A. Do nothing; fix the findings by hand in a revision
No tooling cost. The next board repeats the class of finding. Rejected on criteria 1 and 2.
### B. Checklist text only
Cheap, and the review items that no script can check stay here anyway (standard section 5). A rule without a check is not a gate. Rejected as the only means.
### C. Extend the generator-side checks (`pcb_quality.py`, `pcb_layout_check.py`)
Reuses `pcbnew` code. They import the generators, need KiCad and cannot run without it; a tie-break score is not a limit. Rejected on criterion 1.
### D. Independent file-based checks in `scripts/hwq/` with a standard, a policy file, a strict rule file and a project-file lint
Reads KiCad's own files as text; imports nothing from `hw/`; negative tests per rule; the net model is compared with the KiCad netlist export. Cost: a hand-written parser that can drift from KiCad's format; thresholds are project choices.
### E. An external tool (KiBot filters, a community rule-file generator)
Existing code. Only secondary sources were read (guardrails section 7); not pinned; does not know the project's policy. Not rejected for good: a later revision can wrap one.
### F. KiCad's own constraints and the ERC pin-type rules only
KiCad 10 lists native checks (`track_angle`, `track_segment_length`, `connection_width`, `skew_out_of_range`, `diff_pair_gap_out_of_range`, `length_out_of_range` appear in the project's rule severities). They cover part of RQ-01 to RQ-06 with no parser of ours. They cover no schematic rule (a `Function` field, frames, text overlap, name visibility are not KiCad checks), they need KiCad to run, and their custom-rule syntax is not proven here. Not enough alone; the S6 canary should test the native names and the gate should use them where they prove out.
### G. The `kiutils` library (already pinned in `pyproject.toml`, hw group) as the parser inside D
Removes the hand-written parser. `kiutils` 1.4.8 is pinned; from memory it was written for KiCad 6 to 8 formats (not re-read here), while the stored board is KiCad 10 format (`version 20260206`) and the stored schematic is KiCad 8 style. Whether it reads both, and every element, was not checked; a silent skip is the failure that the loader's fail-closed rule must prevent. A candidate for a later step if its read of both files is shown equal to our model.

## Comparison
| Criterion | A | B | C | D | E | F | G in D |
|-----------|---|---|---|---|---|---|--------|
| Independent of generators | - | yes | no | yes | yes | yes | yes |
| Fails on a numbered rule | no | no | tie-break | yes | partly | partly | yes |
| Runs without KiCad | - | yes | no | yes | unknown | no | yes |
| Negative tests | - | - | partly | yes | unknown | no | yes |
| Cost | none | low | low | medium | medium | low | lower than D |
| Reads files as KiCad does | - | - | yes | model checked against the netlist; arcs, sheets, unknown versions refused | unknown | yes (KiCad itself) | unchecked |

## Decision
We choose D, with the parser fail-closed (unknown file version, unknown element, mirrored and rotated symbol, arc track, hierarchical sheet: NOT RUN), the checks
compared with the KiCad netlist (SQ-00), and the policy and thresholds approved by the owner before a pass counts as evidence. F and G are follow-ups, tested in the S6 canary. D is chosen because it is the only option that
is independent of the generators, fails on numbers and runs in this session.

## Consequences
- Positive: schematic and routing form become gate items; the 33 `warning` severities and the loose floors become findings; the next revision starts with a list.
- **Negative / trade-offs accepted:** a parser of ours to maintain; thresholds are project choices (plan 12 question 4); proxies miss what a person sees (standard section 5 keeps the human review); the gate and the policy were written by the same assistant that wrote the project's generators, so until the owner reads the policy a pass is not independent evidence.
- New risks (add to risk register): none opened here; plan 12 section 7 lists them (a gamed policy, a parser drift, a rule file that KiCad ignores).
- Requirements created or changed: HW-019 (new, Draft); HW-009 unchanged.

## Verification and revisit
`scripts/tests/test_hwq_*.py` (negative case per rule, netlist comparison, fail-closed loaders, waiver rules). Revisit when: the S6 canary shows KiCad ignores `strict.kicad_dru`; a KiCad update changes the file versions (the allow-lists fail closed); `kiutils` is shown to read both stored files; the owner rejects a rule.

## Critical review notes
Strongest objection (RV-023): an AI wrote the gate and the design, so the gate is not independent evidence. Answer: partly accepted. The gate reads files, not the generators; the net model equals KiCad's netlist on the stored board; the policy hash is printed; and HW-019 requires the owner-approved policy. Until then the gate is a tool for the assistant and the owner, not an audit.
