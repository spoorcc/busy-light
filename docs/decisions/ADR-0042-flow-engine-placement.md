# ADR-0042: Flow engine placement: domain core inside the hexagon, wire formats outside

- **Status:** Accepted (owner, Ben Spoor, 2026-12-20, chat answer "Accept option a"; recorded by the assistant, `docs/journal/2026-12-20-adr-0042-owner-acceptance.md`). The goldfish review was not run; the owner accepted the draft as written.
- **Date:** 2026-12-20 (drafted; accepted the same day)
- **Deciders / reviewers:** Ben Spoor (owner)
- **Related:** SW-012, SW-013, SW-014, SW-015, SW-017, SW-022, SYS-056, SYS-057, SYS-058, SYS-059, SYS-060, SYS-061, SYS-062, SYS-063, ADR-0040 (flow engine), ADR-0041 (ports and adapters), ARCH-020 (flow engine detailed design), plan 30 (flow programming)

## Context and problem

ADR-0040 accepts the flow engine: a user-built flow is parsed, validated, stored and run on the device. ADR-0041 fixed the firmware structure as a hexagon: a pure C core that owns role ports, with Zephyr behind adapters. The detailed design (ARCH-020, section 3) was first drafted with the text parser and exporter inside the core, next to the engine.

Reviewing that draft against domain-driven design (the flow is the aggregate of the light's domain) showed a problem. The core would know the JSON key names, the text limits, the colour names and the compact form's CRC and schema number. A change to any wire format, for example a second schema, would reopen the engine's tests. The core would hold a delivery detail, which is not a domain concept.

The question is where the flow's domain model and rules end, and where the wire and storage formats begin.

Not known yet: the exact command set of the builder port (it must cover every node type in the descriptor table, `flow_desc.c`); whether the retained store (increment 1b) needs more than bytes in and bytes out; the text position of a domain error (F6), which the adapter finds from the node id.

## Decision criteria

| Criterion | Weight (1-5) | Source requirement |
|-----------|--------------|--------------------|
| Domain rules host-testable without any wire format | 5 | ADR-0041 criterion (core runs on the host); ARCH-020 section 12 test seams |
| A format change (text or compact) stays outside the core | 5 | ADR-0040 (text and compact forms); SW-013, SW-017 |
| Same ports serve later sources and the button | 3 | SYS-003 to SYS-040 (draft); ADR-0041 criterion (named by intent) |
| Port count proportionate | 3 | ADR-0041 criterion (port count) |
| Size and risk of the change now | 3 | Process: change only against approved requirements |
| Traceable to approved SW-012 to SW-022 and SYS-056 to SYS-063 | 4 | CLAUDE.md rule 1 |
| Toolchain and coding standard fit | 3 | ADR-0001, CLAUDE.md rule 5 |

## Alternatives considered

### A. Domain core inside the hexagon, wire adapters outside, builder port (chosen)
The flow model (nodes, wires, typed parameter values) and the domain rules (`flow_validate`: unique ids, required parameters, port types, fan-in, cycles, ranges, state names) are in the core, with the engine, effects, safety stage and frame mux. Adapters `flow_json` (text) and `flow_compact` (binary, CRC, schema number) sit outside the hexagon. They translate wire input into commands of the inbound builder port (begin, add node with typed values, add wire, commit), and they read the committed flow through a read-only port to write it out.
- Pros: the aggregate's invariants are tested with no format at all; a text or schema change touches only an adapter; matches DDD (aggregate, invariants in the domain, anti-corruption layer); the same builder serves the text and the compact form.
- Cons: one more port to agree before code; the builder's command set must cover every node type; the adapter has to map domain errors back to text positions (F6).

### B. Parser and exporter inside the core (the first draft of ARCH-020)
`flow_parse`, `flow_validate` and `flow_export` in the core beside the engine, with the text and compact forms as core modules.
- Pros: fewer files; no builder port; the first draft needed no new design.
- Cons: the core knows the wire format, the limits of the text and the compact CRC; every format change reopens the engine's tests; the hexagon is not a hexagon, and the rule of ADR-0041 (the core names no transport) is broken for the wire formats.

### C. Wire format as a core domain language
The flow's text form is a core module with its own vocabulary, separate from the engine, but still in the core.
- Pros: the format is a first-class concept with its own tests.
- Cons: the same coupling as B under another name. The format is a delivery detail of the device's configuration, not a domain concept of the light.

### D. Engine inside the Zephyr thread
The engine calls Zephyr services directly, and the flow is built and validated on the device only.
- Pros: no ports for the flow.
- Cons: the engine cannot be tested on the host; the test seams of ARCH-020 section 12 cannot run; the approved SW-012 to SW-022 tests would need the chip. Breaks ADR-0041.

### E. Defer: keep the design as drafted, decide at increment 1a
- Pros: no decision now.
- Cons: increment 1a is the next code; the placement decides the file layout and the test seams, so deferring it means writing code that may be moved.

## Comparison

Scores 1 (poor) to 5 (good); weighted total = sum of weight x score. Scores are the author's judgement and are not reviewed. Alternative E is not scored: it fixes no structure.

| Criterion (weight) | A | B | C | D |
|--------------------|---|---|---|---|
| Domain rules host-testable without any wire format (5) | 5 | 5 | 5 | 1 |
| A format change stays outside the core (5) | 5 | 1 | 2 | 3 |
| Same ports serve later sources and the button (3) | 4 | 2 | 3 | 2 |
| Port count proportionate (3) | 3 | 4 | 3 | 4 |
| Size and risk of the change now (3) | 2 | 4 | 2 | 2 |
| Traceable to approved requirements (4) | 5 | 4 | 3 | 2 |
| Toolchain and coding standard fit (3) | 5 | 5 | 4 | 3 |
| **Weighted total (maximum 130)** | **112** | **91** | **83** | **61** |

Weights sum to 26, so the maximum is 130.

## Decision

We choose A: the flow model and its domain rules are the core of the hexagon; the JSON text and the compact form are adapters outside it; the core accepts a flow only through the builder port, which runs the domain rules at commit.

Inbound ports for increment 1a: `flow_builder` (begin, add node, add wire, commit; the read view for writers) and `flow_engine_post` (events from sources and the button). Outbound ports: time and the LED output, which exist. The retained flow store is an outbound port in increment 1b and is designed then.

Error split: domain errors are returned by the core at commit; wire errors (syntax, JSON types, key names, input size, compact magic, CRC, schema number) are returned by the adapter before any command reaches the core.

The Zephyr adapters are `flow_thread.c`, `main.c` and the LED driver adapter. They are the only files that include Zephyr.

## Consequences
- Positive: the core is tested on the host with no format at all; a new text or schema version changes only an adapter; the builder is one entry point for every flow source.
- **Negative / trade-offs accepted:** one more port and a command set to agree before code; the adapter maps domain errors to text positions; the first increment has a little more code than B.
- New risks (add to risk register): none from this decision. A flow that the builder accepts but the engine cannot run would be a defect of the domain rules, covered by the test plan of ARCH-020 section 12.
- Requirements created or changed: SW-012 statement amended on the owner's choice of option b (2026-12-20): the validator reports the id of the node at fault (for a wire, its source and destination nodes); the text adapter gives the byte offset. The owner approved the wording on 2026-12-20. A requirement for the adapter's offset is still to be written. The other approved requirements (SW-013 to SW-022, SYS-056 to SYS-063) are met by the same modules, with the wire checks in the adapters.
- Code affected when accepted: the flow files of increment 1a are created in the core and the adapters (no flow code exists today). The status core already follows this placement after the move of 2026-12-20 (`adapters/status_json`, `adapters/status_mapper`, `adapters/status_push`, `adapters/status_source`).

## Verification and revisit
- Host tests (planned for increment 1a, not yet written): the domain rules are tested through the builder with no wire format; the text and compact adapters are tested against the same corpus. Planned: `scripts/check_port_boundary.py` lists the increment 1a core files and fails if a core file includes `flow_json.h` or `flow_compact.h`. Neither check exists today.
- Revisit this decision if: the builder's command set grows beyond the node descriptor table (ARCH-020 section 3.2); a second wire format is needed that the adapters cannot express; or the retained store (increment 1b) needs the core to see bytes.

## Open points for the owner (found in the comprehension check, 2026-12-20)

These conflict with approved documents. The owner decided point 2 (option b); point 1 is still open.

1. **Plan 30 (Approved), sections 5.1 and 5.2,** place `flow_parse`, `flow_export` and `flow_import_compact` in `sw/app/src/flow/` as core files with text signatures. This ADR moves them to adapters. Plan 30 needs an amendment, and only the owner approves it. The ADR's "Requirements created or changed: none" is true for requirement text, but plan 30 changes.
2. **Resolved by the owner, 2026-12-20: option b.** SW-012 (Approved) said the validator returns "the node and the offset". This ADR says the core holds no text and the adapter finds the text position from the node id. The design's F6 proposal stored a byte offset (`src_off`) in the core. Under option b the validator reports the id of the node at fault (for a wire, its source and destination nodes); the text adapter maps that to the byte offset recorded while parsing. No offset is stored in the core. The SW-012 wording change was approved by the owner on 2026-12-20. Plan 30 section 5.2 (`struct flow_error`, one `node` field) needs a second node field for wires; that is part of open point 1.

## Critical review notes
Strongest objection: the builder port adds a layer that the first increment does not need, and a wrong command set is expensive to move. Answer: the command set is taken from the same hand-written descriptor table that the text and compact forms already use (ARCH-020 section 3.2), and `check_flow_annex.py` keeps it in step with the annex; the cost is one port and one set of tests, which the first increment needs anyway to test the domain rules without a format. This objection was not reviewed by a goldfish subagent; the owner accepted the decision on 2026-12-20 without that review.
