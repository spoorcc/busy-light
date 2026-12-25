# Review Record RV-049

- **Subject:** `docs/plans/37-usb-fit-and-accessories.md` revision 1 and ADR-0045, with the requirement drafts of 2026-12-25
- **Type:** Design
- **Date:** 2026-12-25  **Reviewer(s):** two stateless reviewer agents (function, loads and safety; geometry and printing); the owner on the look of the monitor mount  **Independent?** yes for the findings; no for the resolutions

## Findings: function, loads and safety
The reviewer calculated by hand and ran no model.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 0 | Owner | The monitor mount is angular and ugly | New shape and one style for all accessories (4.4, 4.7) | Owner to look |
| 1 | Critical | A push of 20 N on the plug bends the spring hook, and the connector moves behind the flat face | Two solid stops take the push; the hooks only hold down (4.2) | Changed |
| 2 | High | Too much play of the board for the small opening | Crush ribs, 0.7 mm lead, stacks in M3 | Changed; the stacks are not calculated yet |
| 3 | High | It was not shown that the board goes in | Calculated with the new shape: a path without overlap from 30 degrees to 0 | Changed |
| 4 | High | The spring hook was above the assumed strength | Finger along the wall: 0.6 % and 9 MPa | Changed |
| 5 | High | The stand slides before it tips | Non-slip ring as a part; MECH-017 includes sliding | Changed |
| 6 | High | A cable tips the stand | Cable slot 9 mm above the desk; a pull of 3 N in MECH-017 | Changed |
| 7 | High | The position and the mass of the light on the stand were missing | In 4.6 | Changed |
| 8 | High | The value of MECH-008 had no margin and the wrong load | Two loads, wider lugs | Changed |
| 9 | High | Higher force on the screen than stated; play of the teeth | Forces corrected, teeth of 1 mm, soft pads, minimum frame of 5 mm | Changed |
| 10 | Medium | The plug body still had a limit | Stated: 16 x 9 mm; flat face centred on the connector | Changed |
| 11 | Medium | "Antenna box" had two meanings | MECH-019: 15 mm from the antenna area, head included | Changed |
| 12 | Medium | No load case for the tab and the joints | M4, M5; stop of the turning plate | Changed |
| 13 | Medium | Wrong lock position; tape | Arrow on the head; tape removed | Changed |
| 14 | Medium | Tests missing | M9, M3 and a hard push in 4.8 | Changed |

