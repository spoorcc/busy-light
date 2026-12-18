# Datasheet check for the second-source leads (U7, U8)

Source: TI datasheets downloaded 2026-12-18 to the session scratch folder (not stored in the repo).
Nexperia datasheets for U2 and U11 could not be read (HTTP 403 on the Nexperia asset host and on third-party copies).

## U7 TPS2553DBVR to TPS25221DBVR (TI, SLVSDT3D, Dec 2019)
- Pin order matches the SOT-23-6 part: 1 IN, 2 GND, 3 EN, 4 FAULT, 5 ILIM, 6 OUT.
- Enable active high in both. Latch-off is not in TPS25221; TPS2553DBVR (the BOM part, not the -1) is auto-retry, so the fault behaviour matches.
- Current limit is not the same at the same resistor. TPS25221 IOS nominal = 55960 V / RILIM^1.004 mA (datasheet eq. 1); TPS2553 table gives 520 mA typical at 49.9 kOhm and 1295 mA at 20 kOhm.
  At 49.9 kOhm: TPS25221 about 1.1 A nominal against TPS2553 520 mA. The ILIM resistor must be recalculated; the analysis of HW-020 and ADR-0016 must be redone before any swap.
- Rough values from the TPS25221 formula: 27.4 kOhm about 2.0 A, 32.4 kOhm about 1.7 A, 47.0 kOhm about 1.17 A, 56.2 kOhm about 0.98 A.
- Recommended RILIM range 20 to 210 kOhm (TPS2553: 15 to 232 kOhm).

## U8 TLV75733PDBVR to TLV75733PDYDR (TI, TLV757P datasheet)
- DYD (SOT-23-5, 2.9 x 1.6 mm) pin order matches DBV: 1 IN, 2 GND, 3 EN, 4 NC, 5 OUT.
- DYD has a thermal pad connected to GND. The DBV footprint has none. A footprint change is needed (pad and layout), not only a package swap.
- Dropout for the DYD package: 300 to 450 mV typical/maximum at 3.3 V output, 1 A (datasheet table, DYD rows).
- Output discharge and the "P" suffix are not checked in this pass.

## Not done
- U2 74LVC1G04GW and U11 74LVC1G125GW / 74AHC1G125GW (Nexperia): datasheet not readable. Needed: pin order, Schmitt input or not, input levels, OE polarity, revision date. Owner to download the PDFs into hw/datasheets/ or give another route.
- No change to sourcing/avl records, the schematic or requirements. Lifecycle sources not updated.
- Not committed.

## Evidence files (hw/evidence/parts/)
- New `tps25221.yaml` (candidate, `selection: candidate`, `used_in: []`): 14 claims and 5 pins from the TI datasheet SLVSDT3D, sha256 b66c85ce... The PDF is in `/home/ben/Programming/busy-light-datasheets/tps25221.pdf`.
- `tlv75733p.yaml`: added the pin table (1 IN, 2 GND, 3 EN, 4 NC, 5 OUT), valid for DBV and DYD. Dropout rows were not added: the column meaning is still unresolved (as recorded in the file).
- All claims are `unverified`. Extracted by the AI agent; no claim is `verified`. A human or a different agent must read the page again.
- `.venv/bin/python -I scripts/check_part_evidence.py`: neither file reports an error. The folder still has 71 errors in older files (ilim-resistors, rlm12, sw-ksc221, sw-tl3342, tps3808g01, ws2812b-2020-v6); not changed here.
- `scripts/test_check_part_evidence.py`: 57 passed.
- Not done: Nexperia 74LVC1G04 / 74LVC1G125 / 74AHC1G125 evidence. No PDF (HTTP 403). Not created as `source-missing` files.
- Not committed.
