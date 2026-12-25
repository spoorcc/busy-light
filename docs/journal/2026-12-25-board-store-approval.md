# 2026-12-25 Owner approval of the store of the new board

Recorded by the assistant from the working session. Evidence of the decisions, not of any result.

The owner saw four pictures of the board (top, bottom, copper layers, input schematic) and the result of the review RV-047. The assistant asked
four numbered questions. The owner answered: "Ja op alles" (Yes to everything).

| No | Decision | Question | Treated as decided |
|---|---|---|---|
| 1 | <a id="D103"></a>D103 | Store this board as the new board of the project? | Yes (plan 34 step 10; hand-flow run a7) |
| 2 | <a id="D104"></a>D104 | Approve the new versions of five controlled files: `lumnal.json`, `thresholds.py`, `strict.kicad_dru`, `pcb_power_check.py`, `pcb_layout_check.py`? | Yes. The hashes are in `scripts/hwq/approved-hashes.json` (HW-019) |
| 3 | <a id="D105"></a>D105 | Close deviation DEV-011? The new circuit does not need it | Closed |
| 4 | <a id="D106"></a>D106 | May HW-008 say that JLCPCB may fit the USB connector? | Approved |

Hashes of D104 (SHA-256). The question named the files; the assistant computed the hashes, and the files did not change after the question.

| File | SHA-256 |
|---|---|
| `scripts/hwq/policy/lumnal.json` | `37ddf519b6d9e79576784cbcae1070f1a087c60d5454042eadc3c5645a3e1a88` |
| `scripts/hwq/thresholds.py` | `a993b4e23085796fb1b4426e74def617cd3f244f295477a96766062c69f36777` |
| `scripts/hwq/rules/strict.kicad_dru` | `52b498a05eda09d9b6ff1211cbbc9513829eac24faf83c0ccf8566185539cde6` |
| `hw/kicad/gen/pcb_power_check.py` | `5d2dbdcd4de807324562ffbde7cac36a526079041636bca4f296c40898f61b42` |
| `hw/kicad/gen/pcb_layout_check.py` | `8c01630f60c5d526d01d2fd8d05f9db1d47a51c2263571829167656e5a34e2e7` |

**Not covered:** an order of the board, a release tag, the choice of the surface finish and the stackup, and the approval of the draft bring-up procedure.
The store is not an approval of the board as a design.
