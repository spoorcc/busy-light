# Live sourcing check of the stored P1 BOM, 2026-11-29

- **Date:** 2026-11-29. **Author:** assistant. **Status:** Draft result for the owner.
- **Asked by:** order readiness (plan 10), order step O2 of plan 08 section 6, HW-008. Owner answers of 2026-11-29 on four blocked lines (section 3).
- **Method:** `scripts/sourcing_check.py` (new, 29 tests) read the public part page of every LCSC number of the stored BOM on `lcsc.com` and `jlcpcb.com` (38 numbers, 76 pages, 2026-11-29 about 14:00 UTC) and compared MPN, life cycle, stock against the need of 2 assembled boards (plan 08: 5 bare boards, 2 assembled), class and price ladder. The pages were cached outside the repository. Re-run it on the order day with `--boards 2` and no cache.
- **Not claimed:** PCB price, assembly fee, the extended-part fee, shipping and tax were not read. The USD figures are the LCSC price ladder only. No stock number is a reservation: stock moves every day.

## 1. Result on the BOM as stored before this check
Of 37 assembled BOM lines, 33 passed and **4 blocked**:

| Refs | LCSC | Part | Live page | Need (2 boards) |
|---|---|---|---|---|
| D1 to D36 | C965555 | WS2812B-2020 | LCSC `productCycle` is `stop_product`, stock 0; JLCPCB: "no longer manufactured", not buyable | 72 |
| R21 | C23259 | 0603WAF8873T5E, 887 kohm | JLCPCB 0, LCSC 0 | 2 |
| SW1 | C2886898 | TL3342F160QG | JLCPCB 0, LCSC 0 | 2 |
| U5 | C19653 | TPS3808G01DBVR | JLCPCB 1, LCSC 0 | 2 |

All 37 MPNs matched the shop page title on both sites. The earlier records said C19653 had JLCPCB stock 4 (2026-11-24); it is 1 today.

## 2. Evidence for the replacements
| Line | Candidate | Live page (2026-11-29) | Compared with | Verdict |
|---|---|---|---|---|
| LED | WS2812B-2020-V6, Worldsemi, C52917434 | LCSC 597,535, JLCPCB 615,410, life cycle normal, extended, USD 0.0923 at 5+ | Datasheet (10 pages, sha256 `f40ae448...da49`, `hw/evidence/parts/ws2812b-2020-v6.yaml`): pin 1 DO, 2 GND, 3 DI, 4 VDD; pads 0.7 x 0.7 mm, 1.1 mm and 1.83 mm pitch. The stored footprint has pad 1 = DOUT, 2 = GND, 3 = DIN, 4 = +5V on the same pad pattern (read from the stored board with pcbnew) | Same pad pattern and pin functions: **no re-route**. Differences below. |
| R21 | AC0603FR-07887KL, Yageo, C228084 | LCSC 2,300, JLCPCB 2,407, normal, extended | Same value (887 kohm), size (0603), tolerance (1 %), power (100 mW) as the old part. The other 887 kohm 0603 parts seen (Vishay CRCW0603887KFKEAHP C5578714, Yageo RT0603DRE07887KL C863259) show stock 0 | Circuit unchanged. |
| SW1 | TS5215A 160gf, SHOU HAN, C412369 | LCSC 21,780, JLCPCB 25,569, normal, extended | Drawing (read as an image): pad drawing 4.8 / 7.4 mm by 2.8 / 4.6 mm, so pads of 1.3 x 0.9 mm at +-3.1 x +-1.85 mm lie inside the stored TL3342 pads (1.7 x 1.0 mm at +-3.15 x +-1.9 mm); terminal span 6.4 mm; 160 +-50 gf; travel 0.20 +-0.10 mm; pins 1-2 and 3-4 joined as the board expects (top row one net, bottom row GND) | Footprint-compatible by the drawing; the force and the travel are not compared with the TL3342 (its datasheet has no travel). SW1 is a placeholder until plan 09. |
| U5 | TPS3808G01QDBVRQ1 (Q1), C130062 | LCSC and JLCPCB 100, USD 3.30 | Q1 datasheet SBVS085J: reset delay at CT = 180 nF is 0.7 / 1.2 / 1.7 s, the commercial datasheet SBVS050N gives 0.62 / 1.03 / 1.44 s | **Not a drop-in.** The maximum is 18 % higher, which moves the 221.8 to 572.7 ms hold-off window of ADR-0025 above the 600 ms limit of HW-010 (about 676 ms, a first estimate). Not used. |

LED differences the firmware and the evidence must carry (V6 datasheet): VDD maximum rating 3.3 to 5.3 V (the +5V net has no clamp, review RV-021); 12 mA per channel (36 mA white, 1.3 A for 36 LEDs); VIH 0.55 x VDD (the 5 V buffer U11 drives it); data timing T0H 220 to 380 ns, T0L and T1H and T1L at least 580 ns, cycle at least 1.25 us, reset over 280 us. The 0.4 us / 0.8 us timing of the 5050 WS2812B (T0H 0.4 us, T1L 0.45 us) is **outside** the V6 limits, so the LED driver (RMT) must use a timing inside both windows. No LED driver code exists yet.

## 3. Owner answers of 2026-11-29 and what changed
The owner answered four questions in the working session (recorded by the assistant): **LED: use the V6 part; R21: use AC0603FR-07887KL; SW1: use TS5215A; U5: re-check the stock on the order day** (the commercial part stays in the BOM; the order stays blocked until the stock is 2 or more, or the owner decides to hand-fit).

Changed (test first, red run then green):
- `hw/kicad/spike-gate/src/sourcing.py`: three entries with their evidence; `tests/test_sourcing.py` class `OrderBlockerReplacementsTest` (6 tests; 5 failed before the change).
- The stored schematic was regenerated with `layout_full.py` (`P1_PROFILE=r58`); the diff to the stored file is **78 property lines only** (36 LEDs x 2, R21 3, SW1 3). `src/pcb_sourcing.py` copied the 78 fields to the footprints of the stored board: the board file differs in those 78 lines only (no copper, no placement change).
- `hw/evidence/parts/ws2812b-2020-v6.yaml` (new, claims unverified; the datasheet PDF is outside the repository as for every part); `ws2812b.yaml` (the 5050 file of unknown origin) no longer lists the 36 references and is marked `placeholder`.
- The order package of the changed board builds with all gates passed (`scripts/fab_p1.sh`, strict ERC 0 findings, strict DRC only the known 4 + 1 findings of DEV-004, fab check PASS, 134 assembled references equal in BOM and CPL).

## 4. Result after the change (same tool, same pages)
**1 blocking line: U5** (JLCPCB stock 1, need 2; the owner's order-day check). 0 warning lines. 12 basic and **26 extended** part types (plan 08 R6 assumed about 12): JLCPCB charges a fee per extended type; the amount was not read, so the EUR 100 limit of the order (O6) is **not checked**. Parts about USD 30.56 for 2 boards at the LCSC ladder.

Lowest stock after U5 (JLCPCB / LCSC): R26 440 / 400, R_ILIM3 759 / 450, TMUX1101 1,547 / 1,382, BZT52C5V1S 1,710 / 1,700, SN74AHCT1G125 1,750 / 1,510, TUSB321RWBR 2,056 / 2,056 (listed not recommended for new designs by one earlier record), USB4085-GF-A 2,107 / 334. All are well above 10 times the need, but R26, R_ILIM3 and the J1 connector (LCSC) have no live second source in this check.

## 5. Open for the order day
1. Run `python3 scripts/sourcing_check.py --bom <bom_full.csv> --boards 2` again; any blocking line stops the order.
2. U5: stock 2 or more, or a waiver line in `scripts/fab_owner_waivers.txt` (owner only) with hand-fit before first power (procedure `docs/verification/p1-bring-up-procedure.md`).
3. Read the extended-part fee and the total price on the JLCPCB order page (O6).
4. Second sources for R26, R_ILIM3, J1: not searched here.
