# 2026-12-17 Plan 28 step S0: CircuitJS trial

Scratch work outside the repository. This records what was tried; it is not verification of any product property.

- Source: `github.com/pfalstad/circuitjs1` commit `602b43ac2c3b17ca7afcd6a2649ead84bec6054f` (2026-11-22, "5.0.6ts").
- Build: `npm ci --ignore-scripts` in `ts/` (63 packages), `npm run build`, about 8 s, 4.9 MB. Node 26.13.1, npm 12.2.2.
- Patch tried: in `ts/circuitjs.html` remove the dropbox.com script and the manifest link and make `/style.css`
  relative; in `ts/main.ts` turn both `'serviceWorker' in navigator` tests into `false`.
- Browser: headless Chromium (Playwright cache, build 1248) driven by Playwright 1.65. Served under `/busy-light/sim/`.

| Assumption | Observed | Result |
|------------|----------|--------|
| A1 build from the lock file | built | holds |
| A2 patch, sub-path, circuit in URL (`ctz`), hidden menus | ran; no request left the local server; `localStorage` empty | holds |
| A3 operate controls as a reader does | a mouse click on a switch in read-only mode (`editable=false`) worked 20 of 20 times; a click on a sidebar slider changed the value | holds, with clicks |
| A4 the pilot elements | switch, resistor, source, labelled node, slider, and a current limiter (`VCCS`, `-min((a-b)/0.05,1.58)`): 1.580 A into 1 ohm, 0.498 A into 10 ohm | holds for these; the buffer and inverter stand-ins were not tried |

Findings that the implementation must respect:
- Keyboard keys do not reach switches in read-only mode. A first probe "passed" 10 of 20 while the switch never moved.
- A label that does not exist reads 0 V.
- A test needs screen coordinates of a switch. The JavaScript interface does not give them; the patch adds one call.
- Sliders are in the sidebar, so a page with a slider cannot use `hideSidebar=true`.
- The legacy text format loads; the program exports XML. The generator writes the legacy text.
- Legacy dump types used: `v` source, `s` switch, `r` resistor, `w` wire, `g` ground, `207` labelled node,
  `213` VCCS, `38` slider.

Not tried: content security policy, the notices of bundled code and fonts, `hideSidebar` layout in a narrow frame.
