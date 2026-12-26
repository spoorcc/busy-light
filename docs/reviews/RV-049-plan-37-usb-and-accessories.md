# Review Record RV-049

- **Subject:** `docs/plans/37-usb-fit-and-accessories.md` revision 1 and ADR-0045, with the requirement drafts of 2026-12-25
- **Type:** Design
- **Date:** 2026-12-25  **Reviewer(s):** two stateless reviewer agents (function, loads and safety; geometry and printing); the owner on the look of the monitor mount  **Independent?** yes for the findings; no for the resolutions

## Findings: function, loads and safety
The reviewer calculated by hand and ran no model.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 0 | Owner | The monitor mount is angular and ugly | New shape and one style for all accessories (4.4, 4.7); after "more round shapes" a third one with a crescent and a domed pod | Owner to look |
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

## Findings: geometry and printing
The reviewer read revision 1 and did a search for the assembly path with a script. Verdict: **NO-GO** for revision 1.

| # | Severity | Finding | Resolution | Status |
|---|----------|---------|------------|--------|
| 15 | Blocker | The board cannot go in with solid lips at +30, -30 and 270 degrees | Spring hook at 270; path calculated with a board that is 0.2 mm larger | Changed |
| 16 | Blocker | Same as finding 1 | Solid stops; displacement in M3 | Changed |
| 17 | Blocker | The opening fails the tolerance rule of the project | 10.6 x 5.0 mm; it now passes the rule | Changed |
| 18 | Blocker | Dimensions of the accessories missing | Table in 4.8 | Changed |
| 19 | High | Stress of the hook across the layers (finding 4) | Finger along the wall | Changed |
| 20 | High | No slope and no way to open the hook | In 4.2 | Changed |
| 21 | High | Screws inside the box of MECH-003 | Holes at 0, 75 and 285 degrees with a marked position | Changed |
| 22 | High | The flat face was not centred, and its upper edge had no support | Face up to the joint of the lid | Changed |
| 23 | High | The nub can come out | 1.0 mm; the ridge goes away | Changed |
| 24 | Medium | Forces of the monitor lip; key against hooks; vertical play; pass limits | 4.7, 4.2, section 6 | Changed |

## Readiness
A stateless reviewer read revision 3. Verdict: **NO-GO**. The resolutions are in revision 4. Nobody has reviewed revision 4 or 5. Revision 5 adds the path of the cable and a stand that is 4 mm higher.

| # | Severity | Gap | Resolution | Status |
|---|----------|-----|------------|--------|
| G1 | Blocker | The slot of the release tab cuts a lug | New finger outside the lugs, radius 25.8 | Changed, in the model |
| G2 | Blocker | The tab is 10 mm long, not 17: strain 2.4 %; no printable position | Finger bends in the plane of the layers, 17 mm, 0.7 % | Changed, in the model |
| G3 | Blocker | The connector can move more than 0.5 mm across the plug | Tight key; 0.57 mm calculated; own limit of 0.7 mm in MECH-016 | Changed |
| G4 | Blocker | The stand tips for a push that is not square | Larger foot, solid print, limit for a square push; the rest is stated | Changed; residual risk for the owner |
| G5 | High | Direction and print limit of the spring hook | In 4.2; exception, the coupon decides | Changed |
| G6 | High | Nothing ends the turn | Solid stop 1 degree after the lock | Changed, in the model |
| G7 | High | Dimensions missing | Table completed; concept script stored with the plan | Changed |
| G8 | Medium | Height of the button | The arm was 0.3 mm below the desk in the model; now 1.6 above, button at 48 | Changed |
| G9 | Medium | Tests and files missing | M10, coupons, own constants, TC-383 | Changed |
| G10 | Low | Crush rib lower than the gap | 0.5 mm | Changed |
| own | High | At 8 mm the jaw and the socket overlapped; the check output was filtered and the plan said "no overlap" | Sleeve moved 6 mm back; checked at 8.4, 20.4 and 40.4 | Changed, in the model |
