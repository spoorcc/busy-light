# Second reading of the TPS3808E part evidence (U5 candidate)

- **Status:** Draft
- **Date:** 2026-12-07
- **Reader:** AI assistant (Claude Opus 5.5), second reader. The first reader was the extractor `claude-opus-5.5/extractor`. **This is not a human check**, and no claim status was changed (see "Why no claim is set to verified").
- **Related:** HW-021 (Approved), ADR-0025 (proposed amendment), `hw/evidence/parts/tps3808e.yaml`, `docs/verification/reports/u5-tps3808e-assessment.md`

## Source

| Item | Value |
|------|-------|
| Document | TI TPS3808E datasheet, SNVSCE0B, May 2023, revised January 2024 (Rev. B) |
| URL | https://www.ti.com/lit/ds/symlink/tps3808e.pdf, downloaded 2026-12-07 |
| SHA-256 | `0ccb3a039bc61a3037f941bab28b0247417c8e98277eb41791cf4299799fee66`: **equal** to the value in the evidence file |
| Pages | 28 (`pdfinfo`), equal to the evidence file |

## Method

Each cited page was extracted with `pdftotext -layout` and read. Each quote and number was compared with the claim, together with the table conditions and the row label. Figures (graphs) were not read.

## Result per claim

| Claim | Page | Result | Remark |
|-------|------|--------|--------|
| `vit_ref` | 3 | agrees | "TPS3808EG01 Adjustable 0.405V" |
| `open_drain` | 4 | agrees | The 10 kΩ to 1 MΩ pull-up range is in the RESET row ("must be used"). R6 = 100 kΩ is inside it. |
| `pins_1_6`, `pins_2_5`, `pins_3_4` | 4 | agrees | The DBV top view is RESET 1/6 VDD, GND 2/5 SENSE, MR 3/4 CT, the same as the TPS3808G01. |
| `abs_max_all_pins` | 5 | agrees | −0.3 to 6.5 V for VDD, CT, RESET, MR and SENSE |
| `rec_vdd` | 5 | agrees | 1.7 to 6 V |
| `vit_accuracy` | 6 | agrees | The datasheet labels the ±2 % row "Fixed threshold TPS3808EG01", although the EG01 is the adjustable version, and the ±1.5 % row has no label. The claim takes the wider ±2 %. That is the conservative reading. Only TI can say which row applies. |
| `vhys` | 6 | agrees | "Adjustable Vth" row: typ 1 %, max 2.5 % |
| `isense` | 6 | agrees | −25 to 25 nA at VSENSE = VIT, TPS3808EG01 |
| `ilkg` | 6 | agrees | 300 nA max at VDD = VRESET = 6 V. The claim gives only the RESET condition; VDD = 6 V belongs to it too. |
| `idd` | 6 | agrees | Two rows, at VDD = 3.3 V and at 6 V, both typ 0.6 µA and max 1.5 µA. The claim has no condition; the value is the same for both rows. |
| `td_ct_130p` | 7 | agrees | 0.75 / 1.25 / 1.75 ms. Table conditions: 1.7 V ≤ VDD ≤ 6 V, RESET pulled up by 100 kΩ, −40 to 125 °C. |
| `td_ct_150n` | 7 | agrees | 0.83 s typical only |
| `td_ct_vdd` | 7 | agrees | 180 / 300 / 420 ms. The pin table (page 4) says CT is connected to VDD through 40 kΩ to 200 kΩ, not shorted. The claim text "CT tied to VDD" should say this. It has no effect: the option is not used. |
| `ct_equation` | 12 | agrees | In the extracted text, Equation 1 has no parentheses. The figure gives Delay (s) = CT (nF)/175 + 0.5 × 10⁻³ s. That confirms the reading CT = (tD − 0.5 ms) × 175 in the claim. |

All 15 claims agree with the document. No claim is wrong.

## Points for the owner (no change made)

1. **No minimum or maximum delay at 68 nF.** The datasheet gives no min/max delay at 68 nF (C1). The ±40 % spread is taken from the 130 pF row (`sim/holdoff_cap.py`). That is an assumption, as the claim already says. The HW-021 hold-off window [200] to [600] ms depends on it; the bench measurement of TC-219 settles it.
2. **Absolute maximum is 0.5 V lower than the G01.** It is 6.5 V against 7 V, so the VDD_U1 clamp during a hot-plug decides the margin. See RV-027 finding C5 and `u5-tps3808e-assessment.md`.

## Why no claim is set to verified

`hw/evidence/README.md` contradicts itself:
- "The verified rule" (around line 174) lets an agent other than the extractor set `verified` if its name differs.
- Around line 251 it says "A human check is required for `verified`".

The second reader is the same model under another role name. That does not give the independence a second reading is meant to give. RV-027 finding B2 also questions AI-recorded approvals. The claims therefore stay `unverified`. If the owner reads the pages listed above, the claims can be set to `verified` with `method: human-read`.

## Checks run

- `scripts/check_part_evidence.py` (scratch venv with `pip install --group dev`, local datasheet store `../busy-light-datasheets`): **no finding for `tps3808e.yaml`**. The run exits 1 with 71 errors in 6 other files: `ilim-resistors`, `rlm12`, `sw-ksc221`, `sw-tl3342`, `tps3808g01`, `ws2812b-2020-v6`. Each of these errors is a datasheet file missing from the local store, or a page check that follows from the missing file. For `tps3808g01.yaml`, the store holds `tps3808.pdf` (Rev. N, 39 pages) with SHA-256 `74d889c0…`, not the recorded `tps3808-sbvs050n.pdf` with `b25476cf…`. It has the same revision but a different file. The store was not changed. The checker is not part of CI.
- Not run: the netlist and pin-table checks of the checker (`--netlist` not given).
