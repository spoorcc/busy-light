# 28 -- Diátaxis documentation site with interactive circuit explanations (design doc)

- **Status:** Approved (owner, Ben Spoor, 2026-12-17, `docs/journal/2026-12-17-plan-28-approval.md`; recorded by the assistant)
- **Date:** 2026-12-17  **Owner:** Ben Spoor
- **Area:** project (docs, scripts and CI; no change to product content in `sw/`, `hw/` or `mech/`)
- **Requirements addressed:** SYS-054 (draft text in the annex; not yet in `docs/requirements/system.md`)
- **Decision record:** ADR-0038 (Proposed)
- **EGM review record:** RV-038 (readiness GO; not an approval)

## 1. Problem definition

A maker or contributor who finds the public repository gets process records, requirements and reports. There is no
guided way in, and no page that says why each circuit on the board exists and how it behaves.

The owner asked for Diátaxis documentation with a section that explains the hardware circuits interactively and
intuitively, in a perfect world similar to Wokwi. Owner answers of 2026-12-17 (working session):

| Question | Answer |
|----------|--------|
| Audience | Makers and contributors |
| Simulator | CircuitJS |
| Publishing | GitHub Pages |
| First version | Two pilot circuits, then judge |

**Out of scope:** end-user manuals (`docs/user/` stays as it is), firmware simulation in Wokwi, the other circuits,
moving or rewriting existing documents, any change to the board.

## 2. Constraints and assumptions

- C1: No page states a fact that the repository cannot show. Firmware that does not exist gets no tutorial.
- C2: Existing documents stay the single source. The site links to them; it does not copy them.
- C3: The simulator is an explanation aid, **not verification evidence**. Each circuit page says so.
- C4: Diagrams and circuits are text source (CLAUDE.md rule 9). Build output is not committed.
- C5: The published pages load nothing from a third-party host (no CDN, no analytics, no remote fonts).
- F1 (read 2026-12-17 in a clone of `pfalstad/circuitjs1`, not built): the program is TypeScript built with Vite, not
  Java/GWT. Its page loads a script from dropbox.com and registers a service worker. Its licence is GPL-2.0-or-later.
  Its JavaScript interface reads nodes and elements but has no call that operates a switch, and a missing label reads
  0 V.
- A1 (assumption, test in S0): a pinned commit builds with `npm ci` from its lock file.
- A2 (assumption, test in S0): a small patch removes the Dropbox script, service worker and manifest; the build runs
  under a sub-path, takes a circuit from the URL and can hide its menus.
- A3 (assumption, test in S0): a browser test can operate each switch and slider the way a reader does, and gives the
  same result in 20 runs.
- A4 (assumption, test in S0): the two pilots can be drawn with CircuitJS elements.
- A5 (assumption): the owner can enable GitHub Pages on this public repository.

## 3. Alternatives considered

See ADR-0038. Short form:

| Choice | Picked | Rejected |
|--------|--------|----------|
| Simulator | CircuitJS1, self-hosted | Own widgets; Wokwi; frame of the public falstad.com page; static figures |
| Site generator | Sphinx with MyST and the Furo theme | MkDocs Material (maintenance mode); Zensical (young); plain Markdown on GitHub |

## 4. Technical plan

```
board.net + hw/evidence/parts/*.yaml + ilim_steps.py ─┐
docs/site/circuits/*.py ──────────────────────────────┼─> scripts/docs_circuits.py ──> docs/site/_generated/
                                                      │
docs/site/**/*.md + _generated/ ──────────────────────┴─> sphinx-build -W ──> build/site/ <── CircuitJS1 (patched)
build/site/ ──> browser tests ──> deploy job (main only, after every CI job) ──> GitHub Pages
```

**Site map** (`docs/site/`):

| Quadrant | Pages in version 1 |
|----------|--------------------|
| Tutorials | `tutorials/first-circuit.md` (predict, then run the two simulations); `tutorials/first-checks.md` (clone, run the document checks and the Python tests; lists the tools and the expected skips) |
| How-to | `how-to/run-hardware-checks.md`; `how-to/build-the-site.md`; `how-to/add-a-circuit.md` |
| Reference | `reference/test-points.md`, `reference/processor-pins.md` (generated from the netlist); `reference/documents.md` |
| Explanation | `explanation/system.md`; `explanation/usb-input.md`; `explanation/led-data.md` |

**Each circuit page** has: the problem the circuit solves; the simulator; three experiments with the expected
observation; what the model leaves out; the source of each value with its status (requirement or ADR approval state;
evidence claim `verified` or `unverified`). Approval states and values are generated, not typed.

**Banner on every page:** "Design phase. Not an order candidate. Not certified. Do not build or change hardware from
these pages: the limits are paper analysis and no bench test has run."

**Claim boundary (SYS-049).** A section that lists incident or intervention use carries the required sentence.

### 4.1 What the model is

The netlist gives the part values and which pins are joined. Thresholds come from named evidence claims of the
fitted part, or are model values that name the report they were taken from. The switch limit comes from
`power_budget.u7_bracket` (`hw/sim/scripts`, which uses `hw/kicad/sim/ilim_steps.py`) with the netlist resistor **and
the drift class of the fitted part**: R_ILIM1 is Yageo `RT0603BRD0716K2L`, class "Yageo RT, 0.1 %, 50 ppm/K, 1.0 %
drift" in `DRIFT_CLASSES`. That gives 1465 to 1701 mA. The 1478 to 1687 mA of HW-020 is for the AT or MCT design
basis. The page shows the fitted figure, names the other, and says that the drift record for this resistor is an open
owner item (board README). **The behaviour of
each IC is still our own substitute** built from CircuitJS elements. Each substitute is named on the page.

### 4.2 Pilot 1, USB input

Modelled: J1 (source with switches), R22, U7, R_ILIM1, R24, R25, U1, R_SU1, R1, R28, U2, R23, R6, R29, U5 (only as a switch
"detector supply valid"). The load and the short are switches. **Every other part on a drawn non-rail net is listed
on the page as left out** (the connectivity check enforces this). The page also names TVS1, U16, DZ1, R8, R21 and the
capacitors as not modelled, and says that the list of parts on the supply rails is not complete.

| Experiment | Reader does | Expected observation (TC-343) |
|------------|-------------|-------------------------------|
| E1 Who stops an overload? | sets the CC voltage to 0.55 V (default source), then 0.75 V; connects a 1.35 A load | 1.35 A +/- 0.05 A flows in both cases. The page says: on a default source this overloads the source; only the firmware prevents it, and that firmware has not run on hardware |
| E2 Short circuit | closes the short switch | current settles inside the analysed range for the fitted resistor (1465 to 1701 mA, generated; minimum rounded down, maximum up) |
| E3 What the processor reads | 0.55 V then 0.75 V; then turns "detector supply valid" off | level low (below 0.4 V), then high (above 2.475 V, the processor input minimum at 3.3 V); with the switch off and CC at 0.75 V, HOLD_OK is low and the level still reads high: the level must be ignored. The switch acts on U5 only; the supply of U1 is not switched |

Before E2 the page has: **WARNING** do not short a real board. It then says that the model shows a steady state only.
The real switch has a current peak, heats, turns off and retries, and reports a fault; 3V3 and +5V fall.
Left out also: hold-off timing, the 3 A advertisement, surge and ESD.

### 4.3 Pilot 2, LED data

Modelled: U9 data pin (a selector: low (0 V source), high (source with a level slider, 2.64 to 3.3 V), or open), R11, U11, R10, input of D17 (the
first LED). Source facts, all from the evidence files and all shown with their status: GPIO high is at least 0.8 x VDD,
2.64 V at 3.3 V (25 degC, high-impedance load; **not** a worst case over temperature and supply); the fitted LED, WS2812B-2020-V6, needs 0.55 x its supply, which is 2.75 V at 5.0 V and
3.03 V at 5.5 V (5.5 V is above the 5.3 V maximum of this LED, RISK-056; the page says so); the buffer input needs 2.0 V. So a 3.3 V high passes without the buffer on paper, and the datasheet
minimum of 2.64 V does not (0.11 V short at 5.0 V). The page teaches exactly that. The other LED family file (`ws2812b.yaml`, 0.7 x VDD)
is not the fitted part.

| Experiment | Reader does | Expected observation |
|------------|-------------|----------------------|
| E1 Drive the line | switches the pin low, then high | D17 input below 0.5 V, then above 4.5 V |
| E2 Margin without the buffer | closes the bypass switch; moves the pin level from 3.3 V to 2.64 V | D17 input above the 2.75 V threshold, then below it; with the buffer it stays above 4.5 V |
| E3 At reset | opens the data pin | line below 0.4 V (R11 holds it) |

The E3 text says that without R11 the level is undefined; the model has no R11 removal. Protocol timing is left out:
a high level is not a data bit. HW-002 is Draft. Its rationale assumes a threshold of about 3.5 V; this conflicts
with the V6 datasheet claim (open point O4).

### 4.4 Generator, tests and publishing

**Circuit source:** a small Python description per pilot. Each value comes from the netlist, a named evidence claim,
an analysis function or a model value with a reason. A missing reference or claim fails the build. Each modelled IC
and each claim-bearing part states the exact MPN that the netlist must hold (for example `WS2812B-2020-V6`); a change
fails the build. No automatic MPN matching.

**Connectivity:** terminals carry netlist pin numbers. The generator joins terminals and wires that share a grid point,
as CircuitJS does, and so gets the drawn nets. For each drawn net with a netlist pin, the drawn (ref, pin) set must
equal the netlist net minus the pins of the refs in `left_out`. Rail nets (GND, +3V3, +5V, VBUS_IC) are declared in
`rails`; for them each modelled pin must be on the rail, and no omission list is needed. So a swapped pin or a rewired
board fails the build. The inside of a `StandIn` is not checked.

**Value sources and states:** the generator reads claim status from `hw/evidence` and the status of each named
requirement or ADR from `docs/`, and writes the source table of each circuit page.

**Links** to repository documents use one MyST link scheme that writes a permalink to the built commit. The
repository URL is set once, with one allow entry for the product-name check.

**Publishing:** jobs `site` (build and tests) and `deploy-pages` in `ci.yml`. `deploy-pages` runs only on a push to
`main`, `needs:` every other job, and alone has `pages: write` and `id-token: write`. The `github-pages` environment
allows only `main`. **Failure behaviour:** a failed job publishes nothing; the last site stays. Without JavaScript a
circuit page still shows its text, the expected results and links to the schematic images.

**Non-functional.**
- Security: a meta Content-Security-Policy (`default-src 'self'`; exact directives fixed in S0) on the site and the
  simulator; unused URL load features removed by the patch or recorded in S0; actions pinned by hash.
- Privacy: no cookies and no analytics from this project. The simulator can use browser storage; the page says so.
  GitHub, as host, logs visitors. The `github.io` origin is shared with the owner's other project sites.
- Licence: the simulator is GPL-2.0-or-later. Its source is not committed. The site publishes its licence text, the
  notices of bundled code and fonts, our patch, the build script and the exact source archive. The patch is GPL.
- Accessibility: text carries the message; light and dark theme readable.

### 4.5 Amendment 1: every component is explained (owner, 2026-12-17)

Owner: "Can you ensure you show the purpose and functioning of each hw component", then "Start with 1 later 2":
explain all parts now with two simulations; add simulations for the other circuits later.

- One explanation page per circuit block in `docs/site/explanation/`: `usb-input.md`, `supply-detection.md`,
  `power.md`, `processor.md`, `button.md`, `led-data.md`, `led-ring.md`, `test-and-assembly.md`.
- `docs/site/circuits/blocks.py` puts every netlist reference in exactly one block and holds its "how it works" text
  (parts with the same role share one text). It states only what the netlist, a requirement, an ADR, an evidence
  claim or a report shows.
- The generator writes one table per block: reference, value, purpose (the netlist `Function` field), how it works.
- TC-349: a missing, unknown or doubled reference, or an empty text, fails.
- This is part of step S1 (`scripts/docs_circuits.py`: `block_table(block, net) -> str`,
  `check_coverage(blocks, net) -> None`).

## 5. Detailed implementation plan

**Files to create:**
- `docs/site/conf.py`, `docs/site/index.md`, the pages of the site map, `docs/site/_static/custom.css`
- `docs/site/circuits/usb_input.py`, `docs/site/circuits/led_data.py`
- `docs/site/browser_tests/test_experiments.py`, `docs/site/browser_tests/test_built_site.py`
- `scripts/docs_circuits.py`, `scripts/docs_netlist_compare.py`, `scripts/tests/test_docs_circuits.py`,
  `scripts/tests/test_docs_netlist_compare.py`
- `scripts/build_site.sh`, `scripts/build_circuitjs.sh` (git commit hash in the script), `scripts/circuitjs.patch`
- `scripts/requirements-docs.txt` (hashed)

**Files to change:** `.github/workflows/ci.yml` (jobs `site`, `deploy-pages`; netlist compare step in `hardware`),
`pyproject.toml` (group `docs`; the browser tests stay outside `testpaths`; `ci.yml` runs `mypy docs/site/circuits`),
`scripts/tests/test_workflow_actions.py` (the Pages actions, pinned by hash), `scripts/tests/test_ci_workflow.py`
(`deploy-pages`: main only, `needs:` every other job, permissions), `LICENSES/GPL-2.0-or-later.txt`,
`scripts/check_docs_style.py` and its test (also `docs/site/`, same limits; the glossary is checked by inspection; skip `_generated`; check
text inside colon-fence directives), `scripts/check_license_map.py` (suffixes `.patch`, `.js`, `.css`; confirm no
other file is caught), `REUSE.toml` (`scripts/circuitjs.patch` GPL; `docs/site/**/*.py` and `docs/site/_static/*.css` Apache-2.0), `scripts/product_name.toml` (one allow entry for the repository URL),
`scripts/tests/test_concept_wording.py` (also `docs/site/explanation/system.md`), `.gitignore`, `docs/README.md`,
`README.md`, `CHANGELOG.md`, `docs/risk/risk-register.md` (wrong teaching; simulator build breaks),
`docs/requirements/system.md` (SYS-054 after approval), `docs/verification/` (TC-340 to TC-348).

**Signatures (`scripts/docs_circuits.py`):**

```python
Point = tuple[int, int]
def read_netlist(path: Path) -> Netlist: ...     # ref -> (value, mpn); net -> [(ref, pin, pinfunction)]
@dataclass(frozen=True)
class Value:    source: Literal["netlist", "evidence", "analysis", "model"]; key: str; why: str
                stat: Literal["min", "typ", "max", "value"] = "value"; ids: tuple[str, ...] = ()
                args: tuple[str, ...] = ()   # analysis: ref of the resistor, drift class key
    # key: ref (netlist), claim id (evidence), function name (analysis), own name (model); ids: HW-nnn, ADR-nnnn
@dataclass(frozen=True)
class Terminal: at: Point; pin: str | None       # netlist pin number; None for a model-only terminal
@dataclass(frozen=True)
class Part:     kind: str; terminals: tuple[Terminal, ...]; ref: str | None; value: Value | None
@dataclass(frozen=True)
class Wire:     a: Point; b: Point
@dataclass(frozen=True)
class Node:     label: str; net: str; at: Point
@dataclass(frozen=True)
class StandIn:  ref: str; mpn: str; terminals: tuple[Terminal, ...]; parts: tuple[Part | Wire, ...]; simplifies: str
@dataclass(frozen=True)
class Circuit:  elements: tuple[Part | Wire | StandIn, ...]; nodes: tuple[Node, ...]; rails: tuple[str, ...]
                left_out: dict[str, str]; mpns: dict[str, str]     # ref -> reason; ref -> required MPN
@dataclass(frozen=True)
class Emitted:  text: str; index: dict[str, int]; labels: tuple[str, ...]   # ref -> element index
def emit(c: Circuit, net: Netlist) -> Emitted: ...
def check_connectivity(c: Circuit, net: Netlist) -> None: ...
def read_status(docs: Path, evidence: Path, v: Value) -> str: ...
def source_table(c: Circuit, docs: Path, evidence: Path) -> str: ...
def pin_table(net: Netlist, ref: str) -> str: ...
def testpoint_table(net: Netlist) -> str: ...
```

S0 result (`docs/journal/2026-12-17-plan-28-s0-circuitjs.md`): A1 to A4 hold. `kind` values and dump codes: `source` v,
`switch` s, `resistor` r, `wire` w, `ground` g, `label` 207, `vccs` 213, `slider` 38; more are added in S2 with a test.
Browser tests click switches and sliders; the patch adds one JavaScript call for the screen position of an element.

`scripts/docs_netlist_compare.py OLD NEW`: exit 1 on any difference in references, values, MPNs or net pins, or when
a file is missing or empty.

**Order of work** (each step is committed, pushed and reported):
Approval of the plan, SYS-054 and ADR-0038 (O1) comes before every step. The tutorial clones into a folder named
`lumnal`, so that its commands pass the product-name check.

1. **S0 spike** (scratch area, result in `docs/journal/`): A1 to A4, URL features, storage, CSP, build time, the
   bundled licences. **Stop point:** if A1 to A4 fails, return to the owner; do not switch simulator alone.
2. **S1** site skeleton, Diátaxis pages without circuits, generated reference tables, netlist compare, `site` job.
3. **S2** generator, simulator build, pilot 1 and its tests.
4. **S3** pilot 2 and its tests.
5. **S4** `deploy-pages` job. **Owner gate:** the owner decides O2, enables Pages (source: GitHub Actions), then judges
   the two pilots before any further circuit.

## 6. Test and verification plan

| TC | Check | Level / tool | Pass criterion |
|----|-------|--------------|----------------|
| TC-340 | Generator: values and states from their sources; unknown reference, missing claim, changed MPN fail | unit, pytest | all pass, with a failing fixture for each |
| TC-341 | Connectivity: drawn (ref, pin) sets equal the netlist nets, less the listed omissions | unit, pytest | all pass; a rewired fixture and a swapped-pin fixture fail |
| TC-342 | Reference tables match the netlist (every TPn, every connected U9 pin) | unit, pytest | all pass |
| TC-343 | Each experiment gives the written observation | Playwright, headless Chromium | before each observation: every label and expected element type exists and a known rail reads 5 V; a deliberately broken circuit fails |
| TC-344 | Site builds with warnings as errors; links, anchors and repository targets resolve | `sphinx-build -W`, pytest | exit 0 |
| TC-345 | Built site: four parts present, banner on every page, "not evidence" on circuit pages, licences, source and patch present, commit in the footer, CSP present, no external resource URL | pytest on `build/site` | all pass |
| TC-346 | No request leaves the site's origin while the experiments run, served under a sub-path | Playwright request log | 0 foreign requests |
| TC-347 | Netlist export of the stored schematic equals `board.net` (today no test shows this) | blocking step in the hardware job | no difference; a failed export fails the job |
| TC-348 | Both tutorials followed verbatim on a clean clone; repeat when a tutorial step changes | demonstration by the owner or another person (not the writer) | pass, findings recorded |

The browser tests run by name in the `site` job and fail on any skip. Also: `check_docs_style.py`,
`check_traceability.py`, `check_product_name.py`, `check_license_map.py`, `reuse lint`, `ruff`, `mypy`.
No hardware simulation or analysis is added: the circuits repeat existing analysis and are not evidence.

## 7. Risks and open questions

| Risk | Effect | Mitigation |
|------|--------|-----------|
| A substitute model teaches something wrong | A reader believes a false behaviour | Omission list, page text, TC-340 to TC-343, owner review. **Not removed:** the tests check the model against what we wrote, not against the board |
| Prose drifts from the design | Wrong documentation | Values and states generated; free prose can still drift |
| The simulator source changes much (recent TypeScript rewrite) | The patch breaks on a new pin | Pin one commit; update only on purpose |

Open for the owner:
- O1: decided 2026-12-17: plan, SYS-054 and ADR-0038 approved.
- O2: before S4: the site shows the name "Lumnal" publicly while name clearance (plan 25, O4) is not verified, and a
  repository rename (plan 25, O3) changes the site address. Publish now, or wait?
  Decided 2026-12-17: publish as Lumnal; no repository rename now.
- O3: simulations for the other circuits come after the pilots (decided 2026-12-17, amendment 1); open: whether Wokwi is wanted later for the LED ring when firmware exists.
- O4: HW-002 rationale against the V6 claim (4.3). The buffer stays justified by the worst case; the text needs your
  decision. This plan does not change HW-002.

## 8. Rollout / rollback and traceability

New IDs: SYS-054, ADR-0038, TC-340 to TC-348. (ADR-0037, TC-330 to TC-334 belong to plan 26; SYS-050 to SYS-053 are
used on the unmerged branch of PR #15.) Rollback: remove `docs/site/`, the two jobs and the scripts, and switch Pages
off. No product file depends on them. Published pages can stay in third-party caches.

## Annex: draft requirement (to copy into `system.md` after approval)

**SYS-054 Documentation for makers and contributors**

- Statement: The project shall publish documentation for makers and contributors that is divided into tutorials,
  how-to guides, reference and explanation, and that explains the USB power input and the LED data drive with
  interactive simulations. More circuits are added by a later amendment.
- Rationale: Owner request of 2026-12-17. A source-available design is of little use if it cannot be understood.
- Parent: NEED-012 (publication), NEED-011 (auditable)
- Acceptance criteria: TC-340 to TC-348 pass. Each circuit page states that the simulation is not verification
  evidence.
- Verification method: Test, Demonstration
- Category: Functional
- Priority: Should
- Status: Draft

## Implementation notes, S2 and S3 (2026-12-17)

- The circuit generator is its own module, `scripts/docs_sim.py`, not part of `docs_circuits.py`.
- The two pilots were built together (S2 and S3).
- The load switch substitute has no `max()` term: with it the solver settled at a wrong voltage (5.16 V on a 5 V rail).
- The simulator changes a `+` in a label, so the 5 V node is `RAIL_5V`.
- Addition asked by the owner on 2026-12-17: light and dark mode, with the colours of `docs/design.md` (draft).
  The simulations and their side panel follow the mode. Tests are in `test_experiments.py`.

## Implementation notes, redesign (2026-12-17)

The owner found the first look ugly and asked for a professional one. Added within SYS-054:

- `scripts/docs_art.py` writes the logo, a ring illustration (LED places from the board file), a clickable
  board map and a highlighted board view for each block, from the stored 3D renders.
- Part tables became cards. The value tables of the circuits are folded.
- Each circuit has a control panel with live values (`_static/lab.js`). The simulator patch gained functions to
  operate a switch and to set a supply voltage, a background colour, and no padlock or time text when embedded.
- Fonts Nunito and Inter (OFL-1.1) are stored in the repository; the site still loads nothing from another host.
- The system diagram is laid out top to bottom, in the colours of the style guide.
- Not done: a check by the owner of the new look; the circuit drawing is small on a phone ("Open large" helps).

## Amendment 2: user how-to guides and board callouts (owner, 2026-12-17)

Owner: "In the new documentation I want how-to's: how to connect to Jenkins, how to setup as teams busy light. The
articles are a little to hardware focussed, that is good for explanation. For the red pins I don't want table but a
picture of the board with text boxes or arrows showing the info in context". The assistant reads "the red pins" as the
pin tables of the reference pages (processor pins and test points).

- Two how-to pages: `how-to/connect-jenkins.md` and `how-to/teams-status.md`. Neither function exists, so this
  departs from C1 for how-to pages only. Owner answer to the question how to show them: preview pages. Each says
  "Not available yet" (test in `test_built_site.py`).
- The Teams page is an idea. Owner, same day: "lumnal should not be dependent on a PC program, it should fetch status
  or have it pushed". The page and SYS-055 (Draft) now let the device fetch the status. No ADR yet for the sign-in.
- The reference pages show callouts on the stored board renders (`scripts/docs_art.py`) instead of tables. Places come
  from the board file, texts from the netlist. TC-342 now checks the labels.

## Implementation notes, S4 (2026-12-17)

- The owner enabled GitHub Pages with the source "GitHub Actions" (shown by the API: build type `workflow`). The
  `github-pages` environment allows only the branch `main`.
- `ci.yml`: the `site` job keeps `build/site` as the Pages artifact (push to `main` only). The new job `deploy-pages`
  runs on a push to `main`, needs every other job, and alone has `pages: write` and `id-token: write`. Actions are
  pinned by hash (tests in `test_workflow_actions.py` and `test_ci_workflow.py`).
- Not run: the deploy itself. It runs the first time after a merge to `main`. The address will be
  `https://spoorcc.github.io/busy-light/`. The site then shows the name Lumnal (O2, decided: publish).

