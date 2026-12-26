# 2026-12-25: design guide and design tokens

The owner asked in the chat to read six public design guides, to choose the most suitable one, and to make `DESIGN.md`, a skill and
one set of design tokens from it. The owner also asked that each later page change follows the guide, with a look at the rendered page.

- Basis: IBM Carbon. `DESIGN.md` section 2 gives the reasons, and section 10 the pages that were read.

- `docs/design.md` moved to `DESIGN.md`. The colours, the fonts and the shapes did not change.

- Four style files use the tokens: the site, the web interface prototype, the setup prototype and the simulator page.

- The six pictures of the setup pages are new, because the sizes changed a little.

## Faults found by the new checks and by looking

| Fault | Found by | Correction |
|-------|----------|------------|
| Tables were 8 px wider than their column on each page | Measure | Corrected |
| Controls that were too low for a finger: colour fields, folded sections, cost bars | Measure | Corrected |
| The disc in the web interface was off centre after the change to tokens | Looking | Corrected |
| Oval quantity buttons, square corners in the colour list, a dark icon and a dark slider on a dark field | Looking | Corrected |
| The home page said "two-layer board". The board has four layers | Looking | Corrected |

## Follow-up requests of the same day

- **All pages follow the guide.** `scripts/design_shots.py` now finds every page of the site itself and measures it.

- **The "deslop" principle.** The rules are in `DESIGN.md` section 3.7. Removed: capitals for labels, small lines above titles, gradients under
  titles, coloured card edges, shadows, moving arrows, badges for the normal state, and figures that ask for no action.

- **Tutorials.** Checked against the requirements, the prototype and the firmware. The setup steps of the new tutorial were run in a fresh copy of
  the repository, and each step in the browser. The device tutorials cannot be run, because no hardware and no Wi-Fi firmware exist.

- **Links between the parts list and the registers.** `scripts/docs_links.py` makes them. The rules are in `docs/contributing/documents.md`.

| Tutorial fault | Correction |
|----------------|------------|
| The time between polls was 5 to 300 s, default 30 s. SYS-006 says 10 to 3600 s without a default | Guides and prototype corrected |
| "No firmware exists" | The text says what the firmware does not have |
| Screen names in the text were not the names on the screens | One name for each screen |
| The end of the setup network after 10 minutes, the silent push source and the answer codes were missing | Added |
| The reader compared the certificate after the password | The comparison comes first |
| No tutorial that a reader can do today | "Run the Lumnal firmware on your PC" added |

Open: the setup prototype does not show the certificate fingerprint that ADR-0008 item 3 asks for. SYS-017 (Draft) says 3 s and 10 s for the
button; the owner chose 5 s on 2026-12-17, so SYS-017 needs an amendment. The evidence files of TPS3808G01 and RLM12 still say `candidate`,
although both parts are on the board.

## Test results

Host runs on the working tree of this commit.

| Test | Result |
|------|--------|
| `scripts/tests` | 1278 passed, 21 skipped |
| `scripts/test_*.py` | 69 passed |
| Browser tests of the site (dashboard, built site, layout check) | 103 passed, 2 failed: both need the circuit simulator, which was not built here |
| `sw/app/sim_tests` with the changed simulator page | 50 passed |
| `scripts/design_shots.py`, 46 pages, 3 sizes, light and dark | no findings |
| `scripts/check_design_tokens.py` | no findings |

Not run: `docs/site/browser_tests/test_experiments.py` (needs the circuit simulator). CI builds it and runs these tests.
