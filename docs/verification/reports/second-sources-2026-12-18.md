# Alternates and second sources for the board BOM, 2026-12-18

- **Date:** 2026-12-18. **Author:** assistant. **Status:** Draft result for the owner. No part, record, requirement or ADR is changed by this report.
- **Asked by:** owner request of 2026-12-18 ("make the sourcing folder more extensive and search for more alternatives and second sources"). Continues `second-sources-2026-12-16.md`. HW-008; `docs/standards/design-hw.md` section 5; plan 26 (approved Draft 5, S0a not yet started).
- **Where this lives, and why not `sourcing/`:** plan 26 places this kind of material in `sourcing/` (snapshots, shop records, part records). That folder is S1 and S2 work and starts only after the owner's S0b approval (plan 26, section 5). This report stays in `docs/verification/reports/` with the other sourcing evidence until then, and moves to `sourcing/snapshots/` at S1.
- **Method:** web search only (standard mode), one query per BOM line that had no stocked second source on 2026-12-16 or that was at zero stock. Search results were read as leads. Only public part numbers were sent. No datasheet of any candidate was read in full, no shop was logged into, and no stock or price of a candidate was checked live at a shop unless the text says so.
- **Not claimed:** equivalence, pinout, footprint, electrical fit, stock, price, lifecycle of any candidate. Every candidate below is a **lead**, not an alternate. No alternate is approved. The owner decides every change (plan 26, section 1).

## 0. Reading the leads
- Several result pages are aggregator or catalogue pages that state "pin-compatible" or "equivalent" without a manufacturer source. They are marked **agg** below and are not evidence.
- Two results gave conflicting facts. Each conflict is noted in the row.
- Four BOM facts were corrected by this search (section 6). Two of them change what an alternate would have to match.

## 1. Classes (same meaning as 2026-12-16)
- **A:** same MPN at a second distributor (already in the 2026-12-16 report; no new search).
- **B:** a candidate alternate is found; datasheet check and owner approval are needed.
- **C:** no candidate with a credible source found yet.

## 2. Lines at zero stock or with a blocking supply problem

### U5 TPS3808G01DBVR (C19653), class A at Mouser, JLCPCB stock 0
Mouser stock is 16,162 in the 2026-12-12 check and 11,426 in the 2026-12-16 check. The two Mouser figures are from different days and are both kept.

| Candidate | Source | Finding | Status |
|---|---|---|---|
| TPS3808G01QDBVRQ1 (TI, automotive grade) | [Octopart listing](https://octopart.com/tps3808g01qdbvrq1-texas+instruments-8604879) | Same family, SOT-23-6, programmable delay. The listing gives threshold 0.405 V and VDD 1.7 to 6.5 V. | B: a grade change, not a second source. Needs the TI datasheet and the owner's view on grade. |
| TPS3808G01DBVTG4 | [agg](https://parter.ai/alternatives/texas-instruments/tps3808g01dbvtg4) | Same SOT-23-6 and 0.405 V threshold, claimed AEC-Q100. Input range 1.8 to 6.5 V (narrower). | B: same MPN with a suffix; check the TI page. |
| TPS3808EG01DBVR | [agg](https://parter.ai/alternatives/texas-instruments/tps3808g01dbvevm) | Claimed pin-to-pin upgrade, 600 nA quiescent current. **Not found on a TI page.** | C until a TI page is read. |
| NCP303LSN33T1G (onsemi), MAX16054 (ADI) | [agg](https://www.ic-components.com/products/opt002.jsp) | Named as not guaranteed pin-compatible. NCP303 is a fixed 3.3 V part. | Not a drop-in. Any use needs a new threshold design. |

**Note:** the "G01" in the MPN is the threshold and reset option. A candidate must have the same option, or the design changes. This is not a sourcing swap.

### U7 TPS2553DBVR (C55266), class C at Mouser: 0 in stock, 33,247 on order
| Candidate | Source | Finding | Status |
|---|---|---|---|
| TPS2553DBVR-1 (TI) | [TI page](https://www.ti.com/product/TPS2553-1) | Mouser had 240 in stock on 2026-12-12. TI's note says it has latch-off behaviour that differs. | B: a variant, not the same behaviour. Needs the fault-latch analysis. |
| **TPS25221DBVR (TI)** | [TI page](https://www.ti.com/product/TPS25221), [datasheet](https://www.ti.com/lit/gpn/TPS25221) | TI states pin-to-pin with TPS2553. SOT-23-6. Current limit 275 mA to 2.7 A (typical), set by a resistor of 20 k to 210 k. 2.5 to 5.5 V. On-resistance 70 mΩ typical, 80 mΩ maximum (distributor data). Short-circuit response 1.5 µs. | **B, the most credible lead.** The current-limit formula and the R_ILIM value change, so the ILIM analysis (HW-020, ADR-0016) must be redone before any swap. Stock not checked. |
| MIC2009YM6-TR (Microchip, SOT-23-6) | [agg](https://www.utmel.com/components/tps2553dbvr-power-distribution-switch-layout-pinout-and-datasheet?id=1680) | Named only as similar. Current rating not in the result. | C until a datasheet is read. |

### U8 TLV75733PDBVR (C485517), class C at Mouser: 0 in stock
| Candidate | Source | Finding | Status |
|---|---|---|---|
| **TLV75733PDYDR (TI), same device, DYD package** | [LCSC listing](https://www.lcsc.com/product-detail/Linear-Voltage-Regulators-LDO_Texas-Instruments-TLV75733PDBVR_C485517.html), [TI table](https://www.ti.com/lit/gpn/TLV757P) | Same 3.3 V device in SOT-23-5 (DYD, 2.9 x 1.6 mm), against DBV. | **B, the most credible lead.** A different package, so a footprint change. Check the pinout in the current TI datasheet. |
| CJ6109B33M (JSCJ), BL8073GCB5TR33 (BL), MD7218E33QC3 (Mingda), XC6220B331MR-G (Torex, SOT-25) | [LCSC alternatives](https://www.lcsc.com/product-detail/Linear-Voltage-Regulators-LDO_Texas-Instruments-TLV75733PDBVR_C485517.html) | Listed as "similar", not as equivalents. | C until datasheets are read: pinout, enable polarity, output discharge (the "P" suffix in the TI part gives active discharge), dropout (1 A, 475 mV maximum per TI data). |

### U11 SN74AHCT1G125DCKR (C350557), class C at Mouser: 0 stock, 34,205 due 2027-03-04
| Candidate | Source | Finding | Status |
|---|---|---|---|
| **74LVC1G125GW (Nexperia), SOT353-1** | [Nexperia page](https://www.nexperia.com/products/analog-logic-ics/logic/buffers-inverters-transceivers/buffers/serie/74lvc1g125) | Single buffer, 3-state, VCC 1.65 to 5.5 V, output ±32 mA. Input levels are not the AHCT TTL levels. | B. Same logic function, different package code (SOT353-1 against SC-70-5 DCK) and input levels. Check the input levels the circuit needs and the pinout. |
| 74AHC1G125GW (Nexperia), SOT353-1 | [Nexperia page](https://www.nexperia.com/products/analog-logic-ics/logic/buffers-inverters-transceivers/buffers/74AHC1G125GW.html) | VCC 2.0 to 5.5 V, CMOS levels, ±8 mA. | B, with the same caveats as above. The 2.0 V minimum excludes a 1.65 V design. |
| SN74AHC1G125DCKR (TI), same DCK package | [LCSC listing](https://www.lcsc.com/product-detail/Buffer-Driver-Transceiver_Texas-Instruments-SN74AHC1G125DCKR_C151890.html) | Same package; CMOS input levels. Same manufacturer, so not a second source. | B for function only; a different logic family. |
| 74LVC1G125GW-Q100 (Nexperia, AEC-Q100) | [Nexperia page](https://www.nexperia.com/products/automotive-qualified-products-aec-q100-q101/automotive-logic/buffers-drivers-transceivers/series/74LVC1G125-Q100.html) | Automotive grade of the 74LVC1G125. | B: grade change; needs the owner's view. |
| 74V1T125CTR | [FindIC](https://www.findic.us/compare/74v1t125ctr-vs-sn74ahct1g125dckr-rZz7oREpy.html) | Named as an alternative. Package and pinout not confirmed. | C until a datasheet is read. |

### U2 SN74LVC1G04DCKR (C8207), class C at Mouser: 0 stock, 518,055 on order
| Candidate | Source | Finding | Status |
|---|---|---|---|
| **74LVC1G04GW (Nexperia), SOT353-1** | [Nexperia page](https://www.nexperia.com/products/analog-logic-ics/logic/buffers-inverters-transceivers/inverters/74LVC1G04GW.html), [Mouser](https://www.mouser.co.uk/ProductDetail/Nexperia/74LVC1G04GW125?qs=me8TqzrmIYXDN0WZ7xTSuQ%3D%3D) | Single inverter, VCC 1.65 to 5.5 V, output ±32 mA, CMOS and LVTTL levels. | **B.** The distributor pages disagree: LCSC and JLCPCB say Schmitt-trigger input; the TI part is not described that way. Check the datasheet. Pin order against the DCK package must be checked. |
| 74LVC1G04GW-Q100 (Nexperia) | [Nexperia page](https://www.nexperia.com/products/automotive-qualified-products-aec-q100-q101/automotive-logic/buffers-drivers-transceivers/74LVC1G04GW-Q100.html) | Automotive grade. | B: grade change. |
| SN74LVC1G04DCKT (TI) | [DigiKey note](https://www.digikey.ca/en/products/detail/texas-instruments/SN74LVC1G04DCK3/10820469) | Same device, reel variant. | Not a second source. |
| TI E4 and G4 suffix variants | from 2026-12-16 report | In stock at Mouser; equivalence not checked. | B: a suffix check against the TI datasheet. |

### U9 ESP32-C3-MINI-1-N4X (C50390200), owner decision D85
No other-vendor pin-compatible module was found. The search results mention:
- Espressif same-family variants: one source says the MINI-1U and the other part numbers of the family share the pinout; another names the MINI-1-H4 as a close same-series candidate that needs validation. **Not verified against the Espressif datasheet.** The 1U variant has an external antenna connector and a different RF layout.
- ESP32-C6-MINI-1: a different chip with Wi-Fi 6, Thread and Zigbee. Pin-compatible in claims, but different firmware. Not a drop-in for this firmware.
- BGM220PC22HNA2 (Silicon Labs): BLE only, not pin-compatible.

**Result:** the module is **single-vendor** (Espressif). Treat as a recorded risk (RISK-061 candidate in plan 26), not a second source. The N4X stock at JLCPCB and LCSC was 0 on 2026-12-16 (2026-12-16 report) and on 2026-12-18.

**Update 2026-12-18:** the owner chose the ESP32-C3-MINI-1-H4X (LCSC C41349510, owner decision D102) in place of the N4X. It is the same module family and is recommended in datasheet v2.3; the stock on 2026-12-18 was 4,271 at JLCPCB and 3,217 at LCSC. Its radio certificates are not shown for the variant (`docs/journal/2026-12-18-u9-h4x.md`).

### WS2812B-2020 (D1 and the other LEDs), class C at Mouser: no second source
| Candidate | Source | Finding | Status |
|---|---|---|---|
| XINGLIGHT XL-2020RGBC-WS2812B | from 2026-12-12 report | Suggested on DigiKey; stock, pinout, supply and protocol **not verified**. | C until a datasheet is read. |
| Inolux IN-PI22TAT5R5G5B | [agg](https://www.flux.ai/lcsc/ws2812b-2020~kra3/files/ws2812b-2020-application-and-usage-guide~8u) | Integrated-IC RGB, 2.4 x 2.7 x 1.1 mm. Larger than the WS2812B-2020. Flux page says not machine-validated. | C: size and pinout differ. |
| OPSCO SK6812MINI-E | same source | Named; datasheet not read. | C. |

**Note:** the package size of the WS2812B-2020 differs between sources: the 2026-12-16 report says 2.0 x 2.0 mm and the Worldsemi copy on the search page says 2.2 x 2 mm. Read the Worldsemi datasheet revision in use (the copies found are V1.3 and V1.5).

## 3. Lines at zero stock at Mouser that are not a supply block
| Refs | BOM MPN | Candidate | Source | Finding | Status |
|---|---|---|---|---|---|
| C8 and the other 100 nF 0603 X7R, 50 V | CL10B104KB8NNNC (Samsung) | Murata GRM188R71H104KA93 (one listing says KA01D; check the suffix) | [LCSC note](https://www.lcsc.com/product-detail/Multilayer-Ceramic-Capacitors-MLCC-SMD-SMT_SAMSUNG_CL10B104KB8NNNC_100nF-104-10-50V_C1591.html) | Cited as the functional match. The 2026-12-16 report says restricted availability at Mouser. | B: check the suffix and stock. |
| | | TDK C1608X7R1H104K (also K080AA, T for the reel) | [Conevo](https://www.conevoelec.com/productdetail/samsung-electro-mechanics-cl10b104kb8nnnc-29589631) | Named as drop-in (distributor claim). | B: check the TDK datasheet. |
| | | Yageo CC0603KRX7R9BB104 | same | Common reference. One listing shows CC0603KKX7R9BB104, probably a typo. | B: check the suffix. |
| C6 and the other 10 µF 0603 X5R, 10 V | CL10A106KP8NNNC (Samsung) | **Yageo CC0603KRX5R6BB106** | [DigiKey parametric](https://www.digikey.com/en/products/detail/yageo/CC0603KRX5R6BB106/5195684) | 10 µF, ±10 %, 10 V, X5R, 0603. Stock conflicts: one listing 0, another 256,000. | B: the best-supported lead. **C6 is DC-bias analysed; a change needs the bias analysis again.** |
| | | Murata GRM188R61A106KE69D (Octopart); the Rutronik listing gives GRM188R61E106KA73D | [Octopart](https://octopart.com/part/samsung-electro-mechanics/CL10A106KP8NNNC) | The Murata numbers disagree between sources. | B: check the suffix. |
| | | TDK C1608X5R1A106K080DC | DigiKey parametric | Listed at about 1,968 in stock on one listing. | B: check the datasheet and stock. |
| C3 | CL21A106KAYNNNE | Murata GRM21BR61E106KA73L (7.5 M at Mouser, 2026-12-16) | 2026-12-16 report | Already in the 2026-12-16 report. | B: **DC-bias analysed (HW-014, HW-015); the analysis must be redone.** |
| TVS2 | PESD3V3L1BA,115 (Nexperia) | R+O H4V5HD3B, Goodwork, Fuxinsemi FESD3B3D3, AnBon ESD3Z3.3C, HXY | [LCSC "similar" list](https://www.lcsc.com/product-detail/ESD-and-Surge-Protection-TVS-ESD_Nexperia-PESD3V3L1BA-115_C51450.html) | Category matches in SOD-323, not verified. Reference: clamp 26 V at 18 A (8/20 µs), 3.3 V working voltage. | C until datasheets are read and clamp and capacitance are compared with the reference. |
| TVS1 | PESD5V0S1BA,115 | Nexperia PESD5V0S1BA-QX (same maker, Q variant) | 2026-12-16 report | Already listed. | B. |
| DZ1 | BZT52C5V1S | Taiwan Semiconductor BZT52C5V1S RRG | 2026-12-16 report | Already listed. | B. |

## 4. Resistors and the shunt

| Refs | BOM MPN | Candidate | Source | Finding | Status |
|---|---|---|---|---|---|
| R_ILIM1 (16.2 kΩ, 0.1 %, 0603) | RT0603BRD0716K2L (Yageo) | **Panasonic ERA3AEB1622V** (16.2 kΩ, ±0.1 %, 100 mW, 0603, thin film) | [LCSC listing](https://www.lcsc.com/product-detail/New-Arrivals_PANASONIC-ERA3AEB1622V_C491116.html) | Listed with the Yageo part as "similar". Out of stock on the snapshot. | B. |
| | | Vishay TNPW060316K2BETA, Vishay MCT06030D1622BP100, FOJAN FRH0603B1622TS | same listing | Named as alternatives. Some were zero in stock on the snapshot. | B: check stock and datasheets. |
| | | TE Connectivity RP73D1J16K2BTDG | [Octopart](https://octopart.com/part/yageo-group/RT0603BRC0716K2L) | Named as alternate of the **BRC** variant; TCR 15 ppm/°C. | B: TCR differs by code. |
| | | Yageo RP series (anti-sulfur) | [Yageo datasheet](https://yageogroup.com/content/datasheet/asset/file/PYU-RP_51_ROHS_L) | Thin film 0603, ±0.1 %. Value 16.2 kΩ not confirmed. | C: check the value. |
| | | *TCR conflict:* the RT0603BRD0716K2L is 25 ppm/°C per JLCPCB; the BRC code is 15 ppm/°C per Octopart. | | | Owner to check. |
| R21 (887 kΩ, 1 %, 0603) | AC0603FR-07887KL (Yageo) | RC0603FR-07887KL (Yageo, thick film) | [Octopart](https://octopart.com/part/yageo-group/RE0603FRE07887KL), [distributor](https://www.digipart.com/part/RC0603FR-07887KL) | Same value and size. Widely stocked on the listings. TCR conflict: AC is 100 ppm/°C on JLCPCB; the AA automotive variant is 150 ppm/°C. | B: check TCR against the AC datasheet. |
| R26 (910 kΩ, 1 %, 0402) | ERJ2RKF9103X (Panasonic) | AC0402FR-7W910KL (Yageo) | [LCSC listing](https://www.lcsc.com/product-detail/Chip-Resistor-Surface-Mount_PANASONIC-ERJ2RKF9103X_C409936.html) | Listed as "similar", 0402, 1 %, 100 ppm/°C. The LCSC page gives 100 mW for the Panasonic part; a 0402 is normally 63 mW. The power figure conflicts. | B: check the power rating on both datasheets. |
| | | KAMAYA RMC1/16SK9103FTH, UNI-ROYAL HP02WAF9103TCE, KOA RK73H1ETTP9103F | same listing | Named as "similar". | C until datasheets are read. |
| R22 (5 mΩ current sense, 1206, **Kelvin**) | RLM12FTCMR005 (TA-I) | Milliohm HoLR1206-1W-5mR-1%-75ppm; TT LRMAM1206-R005FT5 (50 ppm/°C) | [LCSC](https://www.lcsc.com/product-detail/C601096.html), [XoneLec](https://www.xonelec.com/mpn/ttelectronics/lrmam1206r005ft5) | 5 mΩ, 1 %, 1 W, 1206. **Neither is confirmed as a four-terminal (Kelvin) part.** Viking 4T covers 10 mΩ and up only. | **C for the Kelvin function.** The design needs four terminals; no alternate found. Owner decision: keep the shunt as a Kelvin part (and find one) or change the design. |
| | | Prosemi LMS12CF1P0R005 (C5121708) | 2026-12-12 evidence note | Named in the BOM evidence; not checked in this search. | C: check. |

## 5. Switch (SW1, the centre button)
| Candidate | Source | Finding | Status |
|---|---|---|---|
| B3U-1000P (Omron, maker shown as Aratas) | [LCSC](https://www.lcsc.com/product-detail/Tactile-Switches_Omron-Electronics-B3U-1000P_C231329.html) | Class A at Mouser (14,819). **3 x 2.5 mm, 1.2 mm high, 1.53 N.** | Current part. |
| GT-TC032A-H015-L1 (G-Switch) | [LCSC "similar"](https://www.lcsc.com/product-detail/Tactile-Switches_Omron-Electronics-B3U-1000P_C231329.html) | 3.1 x 2.5 mm SMD. | B: footprint and force check. |
| HX TS253015A2P (160 gf), SAMZO B4A151110, Zhongdi TS-064S-015180-D4-P and TS-064S-017180-D4-P | same | 3 x 2.5 mm class; forces differ slightly. | B: check the datasheets and the centre-button geometry (ADR-0026). |
| B3S-1000P (Omron), B3FS-1012P (Omron), 6 x 6 mm clones | [LCSC](https://www.lcsc.com/product-detail/Tactile-Switches_Omron-Electronics-B3S-1000P_C180420.html) | 6 mm class, not a drop-in for the 3 x 2.5 mm footprint. | Not an alternate unless the board changes. |

**Note:** a switch change changes the coupon gate of plan 09 and ADR-0026. Any alternate needs the mechanical analysis, not only a sourcing check.

## 6. Corrections found in this search
1. **TPS2553:** the search results say the family is a 75 mA to 1.7 A adjustable limit with up to 1.5 A continuous. The design's use must be checked against the TI datasheet before any alternate is judged.
2. **B3U-1000P:** the switch is 3 x 2.5 mm, not 6 mm. Any note that describes it as 6 mm is wrong.
3. **WS2812B-2020:** package size differs across sources (2.0 x 2.0 against 2.2 x 2 mm). Check the datasheet revision in use.
4. **PESD3V3L1BA:** the Nexperia datasheet reference in the search gives 101 pF typical capacitance (one source). Check against the datasheet before any alternate is compared.

## 7. Counts
- BOM lines looked at in this pass: about 20 (U2, U5, U7, U8, U9, U11, WS2812B, C3, C6, C8, TVS1, TVS2, DZ1, R_ILIM1, R21, R22, R26, SW1).
- Candidates with a manufacturer source found: TPS25221 (TI), TLV75733PDYDR (TI), Nexperia 74LVC1G125GW, 74AHC1G125GW, 74LVC1G04GW, the Yageo CC0603KRX7R9BB104 and CC0603KRX5R6BB106, the Panasonic ERA3AEB1622V, and the TI TPS3808 family members.
- Lines still with no credible second source: U9 (single vendor), WS2812B-2020, TVS2, R22 (Kelvin), and the lines whose candidates are "similar" only.

## 8. Not run, not verified
- No datasheet of any candidate was read in full. No pinout, footprint, electrical or thermal check.
- No live stock or price check of any candidate at a shop, except where the source text quotes a snapshot (dates given).
- No DC-bias, ILIM, coupon, or radio analysis was redone. Candidates that touch an analysed value (C3, C6, R_ILIM1, U7, SW1) are listed as **analysis needed**.
- Mouser searches for these candidates were not run in this pass (the 2026-12-16 Mouser access was refused).

## 9. For the owner
1. **U7:** approve a datasheet check of the TPS25221 against the current ILIM analysis? It is the only credible drop-in for TPS2553.
2. **U8:** approve a datasheet check of TLV75733PDYDR, which needs a footprint change.
3. **U11 and U2:** approve datasheet checks of the Nexperia single-gate parts (pin order and input levels).
4. **U5:** the TPS3808 family alternates are grade or suffix changes, not second sources. Decide between a waiver, a Mouser buy, or a changed design.
5. **R22 (Kelvin):** no Kelvin alternate found. Decide whether the shunt stays a Kelvin part.
6. **SW1:** a 3 x 2.5 mm alternate needs the mechanical and coupon work before it counts.
7. **U9:** accept the module as single-vendor and record it as a risk (plan 26, DEV-013 and RISK-061), or choose another architecture.

## Requirements
- [HW-008](../../site/reference/requirements/hardware.md#hw-008-shop-manufacturability) Shop manufacturability
- [SYS-022](../../site/reference/requirements/system.md#sys-022-orderable-from-a-prototype-shop) Orderable from a prototype shop
