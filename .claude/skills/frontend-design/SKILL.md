---
name: frontend-design
description: Make or change any page that a person sees in a browser (documentation site, web interface, setup pages, simulator page, dashboards) to the project's design guide, then render it, measure it and look at it. Use before the first line of HTML or CSS, and for any request about layout, spacing, alignment, buttons, colours or how a page looks.
---

# Design and check a page

1. Read `DESIGN.md` in the project root, completely. It has one source for each rule. Do not bring in another design system.
2. Say in one sentence what the user of this page must see or do first. Give that thing the best place and the most space.
3. Use the tokens of `docs/site/_static/tokens.css` for space, type size, radius and control height. Use `42rem` and `66rem` as breakpoints.
   A page that must be one file (the simulator) repeats the tokens that it uses.
4. Follow section 3.7: write less, use fewer boxes, and give a badge only to an exception.
   Use the parts that exist (cards, facts, pills, figures in `custom.css`) before you make a new one. For a chart, read the skill `dataviz` also, if it is available.
5. If you need a value that is not a token, first try the next token up or down. If the shape itself needs the number,
   write `/* token-exempt: reason */` on that line.
6. Run `python3 -I scripts/check_design_tokens.py`.
7. Build the site. Then run `python3 scripts/design_shots.py [page ...]`. It needs `scripts/requirements-docs.txt`. It finds new pages itself. Add the states of a page with states to `STATES` in that script.
   For a page outside the site, open it with Playwright at the same sizes.
8. Open the pictures in `build/design` and look at each size and both themes. Use the list in `DESIGN.md` section 9.
   The script does not see a ring that is off centre, an oval button or an icon that is lost on its background.
9. Correct what you find, without asking. Then delete one more thing that the page does not need. Do steps 6 to 8 again until nothing is left.
10. Report what you looked at, what you corrected and what you did not check. Show the user a picture.

A change to colours, fonts or a token changes every page: change `DESIGN.md` in the same change and say it to the user.
Text on a page follows `docs/standards/writing.md`. A change to `sw/` needs an Approved requirement (project rule 1).
