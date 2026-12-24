# 35 -- Light on a weak USB source (design doc)

- **Status:** Draft. It waits until the owner has measured loose LEDs (owner, 2026-12-24, `docs/journal/2026-12-24-board-plan-approval.md`). No code changes before approval.
- **Date:** 2026-12-24  **Owner:** Ben Spoor
- **Area:** sw
- **Requirements addressed:** SW-011 (amendment), SYS-061, SYS-020
- **EGM review record:** none yet

## 1. Problem definition
On a USB source that gives the default current, the budget for the LEDs is 46.4 mA. The table reserves 43.2 mA of it for the 36 LED chips themselves (1.2 mA each, not measured). So **3.2 mA** stays for light. SW-011 scales all channels by one factor and rounds down. One step of one channel costs 56 uA, so there are 56 steps for the full ring of 32 LEDs. A colour of two or three channels then becomes zero everywhere.

These indications are dark today: flow fault, stale source, and the states `unknown`, `unstable` and `aborted`. A user cannot see the difference between a fault and a device that is off. The test `test_indications_on_the_default_source` records this.

## 2. Constraints and assumptions
- The estimate of the sent frame must stay inside the budget. This does not change.
- **Assumption:** 1.2 mA for a dark LED. The measurement of TC-219 can change the budget. If the true value is 0.6 mA, 24.8 mA stays for light and most of the problem goes away. The datasheet gives at most 1 uA for an LED without data and gives no value for an LED that shows a frame (`power-budget-no-gate.md`, D1).
- **A person can measure this now,** without the board: a few loose LEDs of the same type (WS2812B-2020-V6), a 5 V supply, a current meter and a dark frame. This result can make section 4 unnecessary.
- **Assumption:** a value of 3 to 13 out of 255 is visible indoors. Not tested on hardware.

## 3. Alternatives considered
| Option | For | Against |
|--------|-----|---------|
| **A. The limiter uses fewer LEDs** when the full number loses a colour (recommended) | Works for all flows and indications; one place in the code; a strong source sees no change | Changes the rule "all channels by the same factor" of SW-011 |
| B. Only the fixed indications use fewer LEDs | No change of SW-011 | `unknown`, `unstable` and `aborted` come from flows and stay dark. Also changes the look on a strong source |
| C. One-channel colours on a weak source (red, green, blue) | Simple | Three colours for more than five meanings |
| D. Do nothing until the measurement | No work | No light for a fault until then, and perhaps after |

Calculated values for each lit LED with the present limiter (3.2 mA):

| LEDs in use | Red 255,0,0 | Orange 255,96,0 | White 255,255,255 |
|-------------|-------------|-----------------|-------------------|
| 32 (today) | 0 | 0, 0, 0 | 0, 0, 0 |
| 16 | 2 | 1, 0, 0 | 0, 0, 0 |
| 8 | 6 | 4, 1, 0 | 1, 1, 1 |
| 4 | 13 | 9, 3, 0 | 3, 3, 3 |

## 4. Technical plan (option A)
1. The limiter first tries all LEDs. If the brightest LED keeps each of its important colour channels, the result is the same as today. An important channel has at least 1/8 of the largest channel of that LED.
2. If not, it keeps each second LED, then each fourth, then each eighth, and tries again. The LEDs that it keeps have fixed positions, equally spaced on the ring.
3. If no step keeps the colour, it sends the frame of the last step.
4. If a reference frame is set, the reference frame selects the number of LEDs. So a pulse does not change the number of LEDs while it runs.
5. Each result is still scaled and estimated as today. The proof of the budget does not change.

**Flash safety.** The flash stage runs before the limiter. A change between two steps could itself be a change of light. So the number of LEDs can become larger only when it was possible for 1 s without a break. It becomes smaller immediately.

## 5. Detailed implementation plan
- `sw/app/src/led_out.c`: a function that selects the step, and a mask before `largest_fit_scale`. `struct led_out_ctx` gets the step and the time of the last change. `led_out` has no clock today, so `led_out_poll` and `led_out_submit` get `now_ms`.
- The exact signatures, the behaviour of `dark` results (criterion 6) and the hysteresis are not final. They follow after approval, with a goldfish review.

**Amendment of SW-011 to approve:** "If the scaled frame loses a colour channel of its brightest LED that has at least [1/8] of the largest channel of that LED, the firmware shall switch off LEDs at fixed, equally spaced positions (each second, then three of four, then seven of eight) and scale again. The estimate of the sent frame shall not exceed the budget."

## 6. Test and verification plan
- Unit: each indication and each preset state on 46.4 mA has light and the correct channels; the budget property of criterion 2 with all steps; no change on the two higher budgets; hysteresis; idempotence (criterion 3).
- Simulation: `test_indications_on_the_default_source` changes to "not dark", with pictures.
- Bench: a person names the states at 2 m on a default source.

## 7. Risks and open questions
- An animation that moves over 4 LEDs looks coarse.
- Four orange LEDs and four yellow LEDs look almost the same at these levels. The label or the page then gives the detail.
- **Question for the owner:** approve option A and the amendment of SW-011, or first measure loose LEDs?

## 8. Rollout / rollback and traceability
Changes SW-011 and the flow engine design. Rollback: the step is always "all LEDs".
