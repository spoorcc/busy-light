# 33 -- Compliance file: way in by product part, and print (design doc)

- **Status:** Draft
- **Date:** 2026-12-24  **Owner:** Ben Spoor
- **Area:** project (documentation)
- **Requirements addressed:** SYS-054 (documentation site, Approved). No `sw/`, `hw/` or `mech/` content changes.
- **EGM review record:** none. No goldfish review was run.

## 1. Problem definition
The compliance file has 21 controlled documents and about 30 000 words. They follow the order of the law. A reader who
asks "what about the USB connector?" must open six of them. The owner asked (2026-12-24) for a way in that is easy,
intuitive and unexpected, that stays valid as the formal file, that can become a stack of PDF pages, and that has
visuals which explain and do not look machine-made.

Out of scope: any change of an assessment, a score or a status; a claim of conformity; section 02 (drawings do not exist).

## 2. Constraints and assumptions
- **C1, one source.** The Markdown files in `docs/regulatory/` stay the only controlled text. The view copies them at build time.
- **C2, nothing falls out.** Each hazard, each line of the requirements checklist and each open point is reachable from
  at least one part. The build fails if one is not.
- **C3, no second truth.** A sentence or number that is typed for the view names a `proof`: words that must stand in the
  controlled text. The build fails if they do not.
- **C4, honest state.** Views show "no evidence" where none exists.
- **C5** A paper or electronic file on request is what RED Art. 10(12) asks for *(verify)*, so both forms come from the same text.
- **C6** Design language: `docs/design.md`. Line drawing, thin leaders, colour only for the part in focus.

## 3. Alternatives considered

| Way in | For | Against |
|--------|-----|---------|
| A. Do nothing | No work | The problem stays |
| B. A better index and search | Cheap | Still the order of the law; expected |
| C. A graph of all links | Complete | Hard to read; 160 requirements make a hairball |
| D. **The product as an assembly drawing; each part opens its sheet** (chosen) | Anybody can point at a part; engineers and assessors know balloons and part lists; the drawing comes from the housing and board data | Duties of the company have no place on a product (solved: the manufacturer box of the title block is item 10) |

| Print tool | For | Against |
|------------|-----|---------|
| **Chromium through Playwright** (chosen) | Already pinned for the site tests; same drawings as the site | No page numbers in a contents list; solved with one count pass |
| LaTeX (Sphinx) | Good typesetting | Large install; SVG and wide tables need work |
| WeasyPrint | Contents page numbers built in | New dependency with system libraries |

The print tool is cheap to change, so no ADR is written.

## 4. Technical plan
- `docs/regulatory/navigation.yaml`: the ten parts, the questions, the dates, the figures, each with IDs or proofs.
- `scripts/docs_compliance_data.py`: reads the controlled files, checks C2 and C3, turns IDs, issue numbers, file names and
  section numbers into links.
- `scripts/docs_compliance_art.py`: the drawings, from `mech/analysis/housing_params.py`, the board file and the tables.
- `scripts/docs_compliance.py`: writes the pages at each site build, and the committed stub pages (`--check` in the tests).
- `scripts/build_compliance_pdf.py`: one PDF with cover, document register (SHA-256), contents with page numbers, divider
  sheets with thumb tabs, the controlled text, and annexes with each requirement, risk and test case that the file names.
- `scripts/update_compliance.sh`: one repeatable command after any change (owner, 2026-12-24: updating later must be easy and
  repeatable). Dates and counts are read, not typed. The table of changes and actions is in `docs/regulatory/README.md`.
- Ways in on the start page: by part, by question, by stack (the nine sections), by date. One page for an assessor in the
  order of RED Annex V and Annex III.

## 5. Order of work
Data and checks, drawings, pages, PDF, tests, look at the result on a wide screen, a phone, in dark mode and in print.

## 6. Test and verification plan
TC-344 and TC-345 (site builds, content) cover the new pages. New tests: `scripts/tests/test_docs_compliance.py`
(completeness, proofs, unchanged words, drawings, stubs up to date) and, in the site job,
`docs/site/browser_tests/test_compliance_print.py` and checks of links and the PDF in `test_built_site.py`.

## 7. Risks and open questions
- A reader can take a clean view for a finished file. The cover, the drawing and each part sheet state that no evidence exists.
- The drawing shows housing working values. The product housing is not designed (issue #42); the caption says so.

## 8. Rollout and rollback
Remove the pages, the scripts and the YAML file. The controlled documents do not depend on them.
