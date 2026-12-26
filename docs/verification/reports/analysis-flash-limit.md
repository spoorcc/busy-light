# Analysis: flash limit of the light effects (SYS-057, plan 30 Q-D)

- **Status:** Desk analysis by the assistant, 2026-12-24. The owner accepted P1 to P6 of section 4 (owner, Ben Spoor, 2026-12-24, chat answer "Yes go"; recorded by the assistant, `docs/journal/2026-12-24-flash-limit-and-settings-approval.md`). Section 6 was added after that.
- **Kind of evidence:** two texts read, arithmetic and a model on the PC (`scripts/analysis_flash_limit.py`). **Nothing was measured.** No medical expert took part.
- **Limit of the claim:** this analysis does not show that the product is safe for photosensitive people. It is not legal advice.

## 1. Sources

| Source | Read | Use |
|--------|------|-----|
| ITU-R BT.1702-3 (11/2023), Annex 1, guidelines 1 and 2 (`www.itu.int`, file SHA-256 `9d1167de…37bf2`) | Yes, 2026-12-24 | Definition of a flash, limits, red rule |
| WCAG 2.2 (W3C Recommendation 12 December 2024), criterion 2.3.1, its definitions, and the "Understanding" page | Yes, 2026-12-24 | The same limits for screens, the area in steradian |
| ISO 9241-391 | No. Only the red definition that WCAG 2.2 quotes | Red rule |
| Harding and others, Epilepsia 2005 (expert consensus) | No. Only a search summary of the abstract: 20 cd/m2, 3 Hz or more, 0.006 sr | Cross-check |
| Standards for lamps and indicators (IEC TR 63158, EN 62471) | No | Open |

BT.1702-3 is for television and WCAG is for web content. **No text was found that sets a flash limit for a status light.** The analysis uses both as the best available reference.

## 2. Findings

| # | Severity | Finding |
|---|----------|---------|
| 1 | Settled | **Three flashes are six changes.** BT.1702-3 says "more than three flashes (i.e. six changes in luminance as described above) within any one-second period". WCAG 2.2 says "A flash consists of two opposing transitions". The paired reading (value 6) is correct. The literal reading (3) has no source |
| 2 | **High (safety)** | **The step of 10 % of full scale does not protect with this product.** The 10 % is 20 cd/m2 on a screen of 200 cd/m2. The ring is much brighter than a screen (section 3). On the ring, 20 cd/m2 is about 0.1 % to 2.5 % of full scale. In the model, a white of `#333333` that blinks 10 times in one second gives **no** counted change |
| 3 | **High (safety)** | The red step of 5 % of full scale has the same fault. BT.1702-3 says that a change to or from a saturated red is harmful "irrespective of luminance". A grid of 1728 colours has 631 dim red pairs that the present rule misses |
| 4 | Medium | The validator accepts a blink period of 334 ms. BT.1702-3 gives 334 ms for 60 Hz and **360 ms for 50 Hz**. The tick of 20 ms is 50 Hz. The 2005 consensus names 3 Hz or more as a hazard, and 360 ms is below 3 Hz |
| 5 | Medium | The area rule (0.006 sr) gives no exemption. The lit band reaches this area at about 0.4 m to 0.6 m, which is a normal desk distance. The light on a wall near the device is not in this figure |
| 6 | Medium | **Long flashing stays a risk.** BT.1702-3 says that more than five seconds of flashing "might constitute a risk even when it complies with the guidelines". The preset `failure` blinks at 1 Hz without an end |
| 7 | Low | Patterns (guideline 2) need more than five pairs of stripes. One gradient has at most 4 colours, so one effect cannot make them |
| 8 | Medium | The current limiter works after the stage. It scales all LEDs by one factor, so one factor does not change a ratio. A factor that changes from frame to frame can add changes. The reference frame (SW-011) keeps the factor steady for blink, pulse and rotate |

## 3. Luminance estimate

The ring has a radius of 26 mm (board file). The width of the lit band is an assumption, because the diffuser is not built. 1.6 cd is the working value for the brightness of the ring. 21.8 cd is the datasheet value of the WS2812C-2020 at 5 mA for 32 white LEDs (0.68 cd each), without the limiter and without loss in the diffuser.

| Band width | Ring at 1.6 cd | Ring at 21.8 cd | 20 cd/m2 is |
|------------|----------------|-----------------|-------------|
| 6 mm | 1632 cd/m2 | 22 241 cd/m2 | 1.23 % or 0.09 % |
| 8 mm | 1224 cd/m2 | 16 681 cd/m2 | 1.63 % or 0.12 % |
| 12 mm | 816 cd/m2 | 11 120 cd/m2 | 2.45 % or 0.18 % |

Model of the detector, most changes in one second (the limit is 6):

| Sequence | Rule now (10 %) | Proposed ratio rule |
|----------|-----------------|---------------------|
| White on and off, period 360 ms or 334 ms | 6 | 6 |
| White on and off, period 300 ms | 7 | 7 |
| `#333333` on and off, period 100 ms | **0** | 20 |
| `#333333` and `#202020`, period 100 ms | **0** | 20 |
| `#ffffff` and `#f8f8f8`, period 100 ms | 0 | 0 |

## 4. Proposal

| # | Proposal | Reason | Alternative |
|---|----------|--------|-------------|
| P1 | The limit is **6 changes** in one second | Finding 1 | 3 changes: stops a blink of 2 Hz, no source |
| P2 | A change counts when the brighter state is at least **9/8** of the darker state and the step is at least **0.1 %** of full scale | 9/8 is the Michelson contrast of 1/17 of BT.1702-3. It needs no measured luminance, and the brightness setting does not change it | Keep a percentage and lower it to 1 %: simple, but it still misses changes at full power, and it depends on the final LEDs |
| P3 | The red signal uses the same rule | Finding 3. In the grid no pair is missed | Keep 5 %: misses dim red |
| P4 | The shortest blink and pulse period is **360 ms** (now 334 ms) | Finding 4 | Keep 334 ms: the exact limit for 60 Hz |
| P5 | No area exemption, and the check of each LED stays | Finding 5 | Exempt single LEDs: permits fast rotation, but not near the eye |
| P6 | Long flashing: a warning in the manual, no second limit in version 1 | Finding 6. A limit on duration would also stop the 1 Hz failure signal, and the text gives no safe number | Stop each blink after 5 s |

**Cost of P2:** the stage uses 16-bit linear values, so the table needs 512 bytes of flash in place of 256. More flows are held, for example a fast rotation of a gradient with colours of different brightness.

P1 to P4 change the numbers of SYS-057, annex sections 8 and 10 and the detailed design section 8. P2 replaces "[10] percentage points" and "[5] percentage points" in SYS-057.

## 5. Open after this analysis

- Measure the luminance of the ring through the diffuser at the DEFAULT and HIGH budgets, and confirm the floor of P2.
- Read ISO 9241-391 and the lamp standards, or ask a test laboratory which text applies to a status light.
- Test the light after the limiter: run the counter on the output of `led_out` (finding 8).
- Give the owner the residual risk of RISK-062 for assessment.

## 6. Check of the built stage (2026-12-24, step 3)

Tests: the suite `flow_safety` on `native_sim`. Its counter works in floating point and shares no code with the stage. In addition, a program on the PC gave 240 000 random sequences of 12 s to the real `flow_safety.c` and counted the changes of each of the 80 signals (19.2 million traces). It is not kept in the repository; the suite has a smaller form of it (40 sequences of 8 s).

| Step that the counter needs | Most changes in one second |
|-----------------------------|----------------------------|
| Exactly the step of the stage | 8, in 187 traces: rounding at the edge decides what is a step |
| 1.1 to 100 times the floor, ratio 1.126 to 1.3 (5 pairs) | **7** |

**Seven is three flashes and a half.** The light moves in two steps, and a counter that needs a larger step dates the change later. A fourth flash (8 changes) did not occur outside the rounding edge. The limit of BT.1702-3 is six changes, so a strict reading of that text is not met for such sequences. Row D31 of the detailed design gives the reason and the alternative.
Three pairs of colours are on the edge of "saturated red" within the rounding of the table: red 8 with green or blue 2, 18 with 5, and 223 with 119.
