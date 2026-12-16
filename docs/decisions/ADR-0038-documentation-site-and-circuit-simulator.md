# ADR-0038: Documentation site with Sphinx and a self-hosted CircuitJS simulator

- **Status:** Accepted (owner, Ben Spoor, 2026-12-17, `docs/journal/2026-12-17-plan-28-approval.md`; recorded by the assistant)
- **Date:** 2026-12-17
- **Deciders / reviewers:** Ben Spoor (owner)
- **Related:** NEED-011, NEED-012, plan 28

## Context and problem

The project wants Diátaxis documentation for makers and contributors, with interactive explanations of the board
circuits, published on GitHub Pages (owner answers of 2026-12-17). Existing documents are Markdown. The simulator
must show analog behaviour (current limit, logic thresholds). Not known yet: the CircuitJS1 build effort, its
options (plan 28, spike S0). Read in a clone, not built: it is now TypeScript built with Vite, GPL-2.0-or-later,
loads a dropbox.com script, and its JavaScript interface cannot operate a switch.

## Decision criteria

| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Shows analog behaviour intuitively | 5 | SYS-054 |
| Source is text and can be tested in CI | 5 | NEED-011 |
| Small upkeep | 4 | NEED-011 |
| No third-party requests from the pages | 3 | privacy |

## Alternatives considered (simulator)

### A. CircuitJS1, self-hosted
Real circuit solver with moving current dots, switches and sliders; circuits are text. Cons: GPL program that needs
our patch; recently rewritten; plain look; **every IC is our own substitute**, so the IC behaviour is our formulas
here too (the defect named for B).

### B. Own SVG and JavaScript widgets
Full control of the look, the most intuitive result possible. Cons: the behaviour is our own formulas, which can be
wrong without anyone noticing; each circuit is new code and new tests.

### C. Wokwi
Runs firmware with LED rings and buttons. Cons: not built for analog circuits; an external service; the firmware is
mostly not written.

### D. Frame of the public falstad.com page
No build. Cons: third-party requests, and the program version can change under the circuits.

### E. Do nothing / static figures
No new tooling. Cons: does not meet the owner's request.

## Comparison (scores 0 to 5, the assistant's judgement, not measured)

| Criterion | A | B | C | D | E |
|-----------|---|---|---|---|---|
| Analog, intuitive | 4 | 5 | 1 | 4 | 1 |
| Text and testable | 4 | 4 | 3 | 2 | 5 |
| Upkeep | 3 | 1 | 3 | 4 | 5 |
| No third party | 5 | 5 | 1 | 0 | 5 |
| **Weighted** | **67** | **64** | **35** | **46** | **65** |

## Site generator

| | Sphinx + MyST + Furo | MkDocs Material | Zensical | Markdown on GitHub |
|---|---|---|---|---|
| Fit | Markdown input, warnings as errors, long-lived | Easy, but in maintenance mode since 11/2025 | Successor, young | No embedded simulator |

## Decision

A (CircuitJS1, self-hosted) with Sphinx, MyST and Furo. The score of A is close to B and to doing nothing; the
deciding point is that the solver for the passive network, the current flow and the reader controls already exist.
The scores do not separate A from B or E; the choice rests on the owner's answer for CircuitJS.

## Consequences
- Positive: circuits are small text files with values from the netlist; experiments can be tested.
- **Negative / trade-offs accepted:** a Node build and a patch to maintain; a plainer look than Wokwi; GPL
  distribution duties (licence, notices, patch and source beside the build).
- New risks (add to risk register): a simplified model teaches something wrong; the simulator build breaks.
- Requirements created or changed: SYS-054.

## Verification and revisit
Spike S0 (build, options, JavaScript interface). Revisit if S0 fails, or if the owner finds the two pilots not
intuitive enough (then B for those circuits).

## Critical review notes
Strongest objection: "a solver with idealised substitutes for the real ICs shows the substitute, not the board."
Answer: values, thresholds, the limit and the joined pins come from repository sources; the pages name each
substitute and omission and are not evidence. The objection is not removed.
