<!-- Raw report of a stateless goldfish subagent of 2026-11-29, unedited below this line, model output, not reviewed by a human. Findings and resolutions: docs/reviews/RV-021-p1-order-readiness-goldfish.md -->

# Independent PCBA manufacturing / supply-chain review: P1 order package `fab0`

Reviewer lens: manufacturability, assembly, supply chain. Read-only review of `/home/user/busy-light`. Package: `.../scratchpad/fab0/` (manifest git_describe `34acb4a`, board sha256 `786e726e...7231`).
Live pages read on 2026-11-29 (the review day): `https://jlcpcb.com/partdetail/C<n>` and `https://www.lcsc.com/product-detail/C<n>.html` for all 37 BOM numbers plus J1 (C7095263) and one candidate (C42417603); JLCPCB capability pages (`/capabilities/pcb-capabilities`, `/capabilities/pcb-assembly-capabilities`); manufacturer datasheets via the LCSC datasheet links; TI product page for TUSB321. All quotes below come from those pages or from the package files.
Stock figures: "JLCPCB" is the page field `overseasStockCount`, "LCSC" is `stockNumber`. Class: JLCPCB `componentLibraryType` (`base` = basic, `expand` = extended). The JLCPCB "preferred extended" flag is `$undefined` on every page, so a fee waiver for preferred parts cannot be read.

## 1. Findings

| Severity | Finding | Evidence (quoted) | Recommendation |
|---|---|---|---|
| Critical | The LED D1-D36 (C965555 WS2812B-2020) is discontinued and has no stock. 36 per board, 72 for the 2-board order. JLCPCB cannot assemble it. | LCSC page: `"productCycle":"stop_product"`, `stockNumber` 0. JLCPCB page: `"noBuyReason":"This product is no longer manufactured."`, `"isBuyComponent":"0"`, `"overseasStockCount":0`, schema.org `OutOfStock`. `src/sourcing.py` records no stock for this part ("LCSC lists 2.2x2 mm ... check the drawing"). | Do not upload. Re-source the LED through an ADR (36 parts, 5 V, chain, current basis). The only live 2020 candidates are not drop-in, see finding 3. |
| Critical | U5 (C19653 TPS3808G01DBVR) is the must-place hold-off supervisor and the live stock is 1 against 2 needed. | JLCPCB `"overseasStockCount":1`, `"canPresaleNumber":0`; LCSC `"stockNumber":0`. `sourcing.py` (2026-11-24): "LCSC stock 0, JLCPCB overseas stock 4 (thin ...)", plan 08 R9: "a missing U5 defeats the hold-off". | Buy the part from a distributor and supply it to JLCPCB (consigned), or hand-fit U5 before O7 first power. Record an owner waiver in `scripts/fab_owner_waivers.txt` (today: "No waiver is given"). Second sources in section 6. |
| High | Two more BOM lines have zero stock: R21 (C23259 0603 887k) and SW1 (C2886898 TL3342F160QG). `fab_check.txt` says PASS on `lcsc_numbers`, but the check reads numbers only, not stock or life cycle. | C23259: JLCPCB `overseasStockCount` 0, `OutOfStock`; LCSC `stockNumber` 0 (sourcing.py already noted "listing showed 0 stock"). C2886898: JLCPCB 0, `OutOfStock`; LCSC 0; the same-family variants on the page also show 0 (TL3342F260QG C2886894, TL3342AF160QG C4364807, TL3342F320QG C2886896). | Treat both as hand-fit or change the value (R21) / mark SW1 DNP (it is a plan 09 placeholder). Add a live stock and `productCycle` gate to `scripts/fab_check.py` so a PASS cannot hide this. |
| High | Reflow temperature: Economic PCBA uses a fixed 255 +/-5 C profile, above the WS2812B-2020 datasheet peak of 245 C (MSL 5a, 24 h floor life, bake 70-75 C 24 h). The ESP32-C3-MINI-1 and BZT52C5V1S are MSL 3. | JLCPCB assembly page, Economic column: "Reflow temperature 255+/-5 C (not adjustable)", Standard: "240+/-5 C". WS2812B-2020 datasheet section 3: "Peak Temperature (Tp) 245C", "Remarks: ... measured on the surface of the package body". | For the replacement LED read its Tp and floor life before choosing Economic. If Tp is below 255 C, ask JLCPCB (before payment) or use Standard PCBA (needs a panel of at least 70 x 70 mm, see finding 9). |
| High | CPL rotations are the raw KiCad angles. KiKit applied no JLCPCB corrections: for all 134 rows `CPL rotation - footprint angle` is 0 (mod 360). Community correction tables list non-zero offsets for several of the footprint families used. | Comparison of `jlcpcb_cpl.csv` with `panel.kicad_pcb`: every family gives `{0.0}` or `{0.0, 360.0}`. Community table `matthewlai/JLCKicadTools cpl_rotations_db.csv` (fetched today): `^SOT-23` -90, `^SOT-353` 180, `^SOT-363` 180, `^LED_WS2812B-2020_PLCC4_2.0x2.0mm` 90. | Owner step O4 is mandatory, not optional. Check every family in section 3 in the JLCPCB 3D preview before payment. These are community data, not JLCPCB data. |
| High | U9 ESP32-C3-MINI-1: the footprint origin (the CPL point) is 2.7 mm away from the body centre. JLCPCB places by its own library centre of the part. | Footprint `CUSTOM:ESP32-C3-MINI-1`: pad bbox centre (0, 0), F.Fab body x -6.6..6.6, y -11.0..5.6, "centre (0.0, -2.7)"; CPL row `U9,11.75,36.25,T,90.00`. Plan 08 section S: "pad area 2.7 mm off the body centre". | Verify the module offset and rotation in the preview (largest and most expensive part). If JLCPCB's centre is the body centre, apply the 2.7 mm offset in the CPL before upload. |
| High | No drop-in second source exists for the LED, the TL3342 switch, R21 887k, R26 910k, R_ILIM3 54.9k 0.1 % or the TUSB321 on the pages read. HW-008/design-hw.md section 5 require 2 sources or a RISK entry. | Section 6 table. WS2812E-2020 (C42417603, 15,297 in stock) datasheet pin table: "1 VDD, 2 DOUT, 3 GND, 4 DIN", "Topt -40~+65 C", page header "WS2812E-1313"; the B-2020 table is "1 DO, 2 GND, 3 DI, 4 VDD", so the pin order differs. | Open RISK entries; choose second sources before the next order; the LED needs a design change (netlist and routing), not a BOM swap. |
| Medium | Extended-part count is 25 of 37 BOM types, not "about 12" (plan 08 R6). C1591 (100n 0603, 36 pcs) is extended, but `sourcing.py` says "JLCPCB basic part". | JLCPCB `componentLibraryType`: `expand` for C1591 and 24 other numbers; 12 numbers are `base`. `sourcing.py`: `"100n": ... _LU + "0603 100 nF 50 V X7R 10%"` with `_LU` = "... JLCPCB basic part". | Update the evidence and the O6 price estimate. The fee per extended type is not on the pages read; USD 3 per type is the historic figure (not verified today), which would give about USD 75 for 25 types. |
| Medium | Mouse-bite tabs are 3.0 mm wide, below the published minimum. | `panel_tabs.json`: `"width": 3.0` (four tabs). JLCPCB page: "The minimum width of breakaway tab is 4mm. For breakaway with mouse-bites, the minimum width is 5mm." | Widen the tabs or accept a DFM query; run the JLCPCB DFM viewer (O3) before payment. |
| Medium | The Standard PCBA fallback (plan 08 R3) is not available with this panel. | JLCPCB page: Standard "Single PCB Size: 70x70mm - 460x500mm; PCB Panel Size: 70x70mm - 250x250mm". `panel_bbox.txt`: "58.50 x 72.46 mm". | State this in plan 08 R3: Standard needs a panel of at least 70 mm in both directions. |
| Medium | All 223 vias and the J1 plated holes have the minimum annular ring 0.15 mm. Vias 0.3/0.6; J1 pad 0.7 / drill 0.4. | `pcb_fabcheck.json`: `"min_annular_mm": 0.15`, `"vias_below_recommended_ring": 223`. JLCPCB multilayer 1 oz: "Recommended 0.20 mm or above; absolute minimum 0.15 mm"; hole tolerance "+0.13 / -0.08 mm", position "+/-0.075 mm". | Raise via pad to 0.7 mm if routing allows (ADR-0020 already notes the thin margin); otherwise accept and watch yield on the first lot. |
| Medium | Silkscreen is below JLCPCB minimums. 10 reference texts on F.SilkS are 0.8 mm high with 0.12 mm stroke, the bottom board ID `P1 0f999ea` is 0.8 mm high, and the 428 footprint outline lines on F.SilkS are 0.12 mm wide. | `panel.kicad_pcb` survey: `('property','F.SilkS',('0.8','0.8'),'0.12')` x10, `gr_text` `P1 0f999ea` size 0.8, `fp_line F.SilkS width 0.12` x428. JLCPCB: "Minimum text height 40 mil (1.0mm)", "Minimum Line Width >=0.15mm ... Characters width less than 0.15mm will be unidentifiable." | Raise the ID text to 1.0 mm / 0.15 mm stroke; accept or fix the rest after the DFM viewer. No function lost, traceability text may be unreadable. |
| Medium | HASL on the 0.4 mm pitch X2QFN-12 (U1, 0.2 mm wide pads) is a yield risk; the Economic option list also offers ENIG at 1.6 mm green. | JLCPCB Economic table row: "1.6 Green Lead-Free:HASL / ENIG 2-50". Plan 08 risk R2. | Order ENIG (O5 says HASL lead-free; change it). |
| Low | Panel marks differ from JLCPCB's recommendation: tooling holes 1.152 mm, fiducials 1 mm Cu at 2.5 mm from the rail edge. | `panel_p1.json`: `"size":"1.152mm"`, `"voffset":"2.5mm"`. JLCPCB: "use 5 mm tooling edges, 2 mm tooling holes, and 1 mm fiducials centered at 3.85 mm from the panel edges"; Economic: "Edge Rails: Not necessary; Fiducials: Not necessary". | Not blocking for Economic. Align if Standard is ever used. |
| Low | J1 (C7095263 USB4085-GF-A) is in stock at JLCPCB (2,107) and LCSC (334), and Economic supports through-hole. Hand-soldering (O8) is therefore a choice, not a necessity. | JLCPCB "overseasStockCount":2107, `Plugin`; LCSC `stockNumber` 334, "Through Hole". Assembly page: "Single sided placement (SMT/Thru-hole)". | Keep the owner decision (HW-008 amendment) or offer J1 as a THT line; the 2.4 mm edge overhang needs a JLCPCB DFM answer first. |
| Low | LCSC CPL `Layer` column holds `T`; JLCPCB's template shows `Top`. | `jlcpcb_cpl.csv` header `Designator,Mid X,Mid Y,Layer,Rotation`. | Check at upload; rename if the importer rejects it. |

BOM against CPL (checked by me, not copied from `fab_check.txt`): 134 BOM designators (all unique) equal the 134 CPL rows, no symmetric difference. DNP C4, C32, test points TP1-TP7, fiducials and J1 are absent from both. All CPL rows are layer `T`. Gerber origin and CPL origin agree: panel Edge.Cuts gerber range x -0.000001..58.499996, y 0..72.461539 mm (panel bottom-left is 0,0). Bottom paste: 486 bytes (flash-free per `fab_check`).

## 2. Footprint against package (verified against datasheets)

| Part | Footprint | Result |
|---|---|---|
| WS2812B-2020 (D1-D36) | `LED_WS2812B-2020_PLCC4_2.0x2.0mm` | Pads match the datasheet "PCB Solder Pad" drawing: 0.7 x 0.7 pads, 0.40 mm gap, 1.13 mm inner gap, i.e. centres +/-0.915 / +/-0.55 mm. F.Fab body 2.2 x 2.0 mm equals the datasheet 2.20 x 2.00 (the footprint name says 2.0 x 2.0, the drawing is right). Nets: pad 1 DOUT, 2 GND, 3 DIN, 4 +5V equal datasheet pins 1 DO, 2 GND, 3 DI, 4 VDD. The footprint frame is the datasheet top view rotated 180 degrees (datasheet pin 1 at bottom right, footprint pad 1 at top left), which is why the rotation offset matters. No package mismatch. |
| TUSB321RWBR (U1) | `CUSTOM:X2QFN-12_RWB` | Matches TI RWB0012A land pattern: side pads 0.7 x 0.2 at +/-0.65 mm, pitch 0.4; top and bottom pads 0.2 x 0.5 at +/-0.75 mm, pitch 0.4 (TI: "4X (0.7)", "8X (0.5)", "12X (0.2)", "(1.3)", "(1.5)"). Pin 1 at left, upper of the pair, numbering counter-clockwise. At the Economic minimum pin spacing (0.4 mm). |
| USBLC6-2P6 (U6) | `SOT-666` | Correct package family. The pad set (0.5 x 0.375 at 0.5375 mm pitch, centre pads 0.65 x 0.3, inner gap 1.2 mm) is not ST's drawing (Figure 20: three 0.30 mm pads at 0.50 pitch, 0.99 long, 0.62 gap, rows along Y). Lead tip to pad overlap is plausible; owner to check the paste and joint in the preview. Pin map: pins 1/6 D-, 3/4 D+, 2 GND, 5 VBUS equal the datasheet pinout. Pin 1 in the footprint is the top-left pad, ST marks pin 1 with a dot at lower left of a rotated view: a 90 degree convention gap. |
| SN74LVC1G04/G08, SN74AHCT1G125, TMUX1101 (DCK SC-70-5), SN74LVC1G11 (DCK SC-70-6) | `Texas_R-PDSO-G5_DCK-5`, `SOT-353_SC-70-5`, `SOT-363_SC-70-6` | Pad numbering counter-clockwise from top-left (pins 1-3 left, 4-5 / 4-6 right). TMUX1101 pin table "D 1, S 2, GND 3, SEL 4, VDD 5" equals the netlist (U14: pad 1 D, 3 GND, 4 SEL, 5 VDD). The two SC-70-5 footprints used (Texas and SOT-353) have different pad sizes but the same pin-1 corner. |
| TPS3808, TPS2553 (SOT-23-6), TLV757 (SOT-23-5) | `SOT-23-6`, `SOT-23-5` | Standard 0.95 mm pitch, pin 1 top-left. |
| ESP32-C3-MINI-1-N4 (U9) | `CUSTOM:ESP32-C3-MINI-1` | 61 pads (pad 1 at (-5.9, -4.0), 0.8 x 0.4). Body 13.2 x 16.6 mm equals the JLCPCB spec "SMD,16.6x13.2mm". Origin off the body centre (finding above). MSL 3. |
| GCT USB4085 (J1, hand-soldered) | `USB_C_Receptacle_GCT_USB4085_edge` | Matches the GCT "Recommended PCB Layout": 16 x Ø0.65 pad / Ø0.40 hole (project pad 0.7), pitch 0.85, rows 1.35 apart, span 5.95, shell slots 0.9 x 2.4 / 0.6 x 2.1 and 0.9 x 1.7 / 0.6 x 1.4, 3.38 from the signal row to the rear slots, overall 8.65 (project: 0.98 to 4.36 = 3.38; x -1.35 to 7.3 = 8.65). The part is "Dip Type, PCB Top Mount"; the edge position is a placement choice. Tail 0.22 mm wide in a 0.4 mm hole: note the finished-hole tolerance +0.13 / -0.08 mm. |
| TL3342 (SW1) | `SW_SPST_TL3342` | Four pads 1.7 x 1.0 at +/-3.15, +/-1.9; two pairs share a number, so a 180 degree error is electrically harmless; a 90 degree error is not. Part has zero stock anyway. |

No part has a real package that differs from its footprint. No Critical footprint finding.

## 3. CPL rotation: footprint families that need an owner check in the JLCPCB preview

KiKit applied no rotation correction (CPL angle equals the KiCad footprint angle for every row). "Community offset" is from `cpl_rotations_db.csv` (not JLCPCB's data); "none" means the community table has no entry, which does not mean no offset is needed.

| Footprint family | Refs (LCSC) | Community offset | Check in preview? |
|---|---|---|---|
| LED_WS2812B-2020_PLCC4 | D1-D36 (C965555) | +90 | Yes, all 36 (pad grid is not 90-degree symmetric; wrong rotation shows as misaligned pads). Part is discontinued; check again for the replacement. |
| SOT-23-6 | U5, U7 (C19653, C55266) | -90 | Yes |
| SOT-23-5 | U8 (C485517) | -90 | Yes |
| SOT-353_SC-70-5 | U11 (C350557), U14, U15 (C2673506) | +180 | Yes |
| Texas_R-PDSO-G5_DCK-5 (SC-70-5) | U2 (C8207), U10 (C7832) | none, same pin-1 corner as SOT-353 | Yes, likely +180 like the SOT-353 family |
| SOT-363_SC-70-6 | U3, U4 (C529281) | +180 | Yes |
| SOT-666 | U6 (C15999) | none | Yes (pin 1 convention gap of 90 degrees, see section 2) |
| CUSTOM X2QFN-12_RWB | U1 (C139392) | none | Yes (pin 1 and 0.4 mm pitch) |
| CUSTOM ESP32-C3-MINI-1 | U9 (C2838502) | none (`^ESP32-W` 270 only) | Yes, position and rotation (origin 2.7 mm off body centre) |
| D_SOD-323 | DZ1, DZ14, DZ15 (C545356, zener, polarised); TVS1-TVS4 (C19224, C51450, bidirectional) | none | DZ1, DZ14, DZ15: yes (cathode side). TVS: polarity irrelevant. |
| SW_SPST_TL3342 | SW1 (C2886898) | none | Low value (out of stock) |
| R/C 0402, 0603, 0805, 1206 | non-polar | none | No |

## 4. Feature sizes against JLCPCB capabilities (4 layers, 1 oz, from `/capabilities/pcb-capabilities`, read today)

| Item | Design | JLCPCB | Result |
|---|---|---|---|
| Track / space | 0.15 / 0.15 (`pcb_fabcheck`: min 0.15) | multilayer 0.09 / 0.09 | pass, 67 % margin |
| Via | 0.3 drill / 0.6 pad, 223 vias | min 0.15 / 0.25; pad at least hole + 0.1 | pass |
| Annular ring | 0.15 (all vias, J1) | recommended 0.20, absolute minimum 0.15 | at the absolute minimum (Medium) |
| Via hole to hole, pad hole to hole | `pcb_fabcheck`: 0 pairs below 0.2 / 0.45 | 0.2 / 0.45 | pass |
| SMD pad to pad | 0 violations at 0.15 | 0.15 | pass |
| Solder-mask bridge | smallest copper gap 0.20 (X2QFN, SOT-666); mask opening 1:1 (`pad_to_mask_clearance 0`) | 0.10 (green) | pass; 0.4 mm-pitch X2QFN is the tightest |
| Non-plated holes | 0.5 mm mouse bites (19), 1.152 tooling (4) | minimum 0.50 | pass (at the limit) |
| Plated slots | J1 0.6 x 2.1 and 0.6 x 1.4 | multilayer 0.35 wide, length at least 2 x width | pass |
| Silkscreen | 0.8 mm text (11), 0.12 mm lines (428) | height 1.0, line 0.15 | below (Medium) |
| Board / panel size | round 58.5 mm; panel 58.50 x 72.46 | Economic panel 10x10 to 250x250; 4 layers 1.6 mm green HASL/ENIG, qty 2-50 | pass (Standard would fail: 70 x 70 minimum) |
| Min IC pin pitch | 0.4 (U1) | Economic 0.4 | pass (at the limit) |
| Mouse-bite tabs | 3.0 mm wide, 0.5 mm drills, 0.8 mm spacing | tab at least 4 (mouse-bite 5) mm; drill 0.5-0.8 | tab width below (Medium) |

## 5. Per-LCSC number

Source: live page read, 2026-11-29. "match" is yes when the BOM MPN (`bom_full.csv`) equals the model on both the JLCPCB and the LCSC page, ignoring case. No MPN mismatch was found.

| LCSC | BOM MPN | MPN on live page (JLCPCB / LCSC) | class | stock seen (JLCPCB overseas / LCSC) | qty per board | match |
|---|---|---|---|---|---|---|
| C1525 | CL05B104KO5NNNC | CL05B104KO5NNNC | basic | 27,444,429 / 1,962,100 | 4 | yes |
| C1591 | CL10B104KB8NNNC | CL10B104KB8NNNC | extended | 4,770,047 / 2,284,100 | 36 | yes |
| C7832 | SN74LVC1G08DCKR | SN74LVC1G08DCKR | extended | 190,221 / 190,220 | 1 | yes |
| C8207 | SN74LVC1G04DCKR | SN74LVC1G04DCKR | extended | 3,146 / 2,290 | 1 | yes |
| C11702 | 0402WGF1001TCE | 0402WGF1001TCE | basic | 24,892,632 / 11,628,300 | 3 | yes |
| C14442 | CL05B102KB5NNNC | CL05B102KB5NNNC | extended | 1,223,984 / 1,100,200 | 1 | yes |
| C15850 | CL21A106KAYNNNE | CL21A106KAYNNNE | basic | 9,176,701 / 1,443,680 | 1 | yes |
| C15999 | USBLC6-2P6 | USBLC6-2P6 | extended | 56,069 / 54,570 | 1 | yes |
| C19224 | PESD5V0S1BA,115 | PESD5V0S1BA,115 | extended | 105,891 / 101,835 | 3 | yes |
| C19653 | TPS3808G01DBVR | TPS3808G01DBVR | extended | 1 / 0 | 1 | yes |
| C19666 | CL10A475KO8NNNC | CL10A475KO8NNNC | basic | 2,990,105 / 327,400 | 1 | yes |
| C19702 | CL10A106KP8NNNC | CL10A106KP8NNNC | basic | 12,443,533 / 2,742,540 | 1 | yes |
| C23259 | 0603WAF8873T5E | 0603WAF8873T5E | extended | 0 / 0 | 1 | yes |
| C23630 | CL10A225KO8NNNC | CL10A225KO8NNNC | basic | 3,038,559 / 795,350 | 1 | yes |
| C25076 | 0402WGF1000TCE | 0402WGF1000TCE | basic | 8,918,635 / 4,008,600 | 2 | yes |
| C25104 | 0402WGF3300TCE | 0402WGF3300TCE | basic | 1,919,410 / 916,900 | 1 | yes |
| C25117 | 0402WGF4700TCE | 0402WGF4700TCE | basic | 2,050,667 / 597,500 | 1 | yes |
| C25741 | 0402WGF1003TCE | 0402WGF1003TCE | basic | 10,715,682 / 2,747,600 | 10 | yes |
| C25744 | 0402WGF1002TCE | 0402WGF1002TCE | basic | 30,616,946 / 7,770,800 | 7 | yes |
| C51450 | PESD3V3L1BA,115 | PESD3V3L1BA,115 | extended | 32,029 / 32,020 | 1 | yes |
| C52923 | CL05A105KA5NQNC | CL05A105KA5NQNC | basic | 10,756,220 / 1,831,600 | 1 | yes |
| C55266 | TPS2553DBVR | TPS2553DBVR | extended | 38,922 / 38,444 | 1 | yes |
| C139392 | TUSB321RWBR | TUSB321RWBR | extended | 2,056 / 2,056 | 1 | yes |
| C316225 | RLM12FTCMR005 | RLM12FTCMR005 | extended | 125,112 / 125,100 | 1 | yes |
| C326725 | RT0603BRD0747KL | RT0603BRD0747KL | extended | 84,528 / 65,020 | 1 | yes |
| C350557 | SN74AHCT1G125DCKR | SN74AHCT1G125DCKR | extended | 1,750 / 1,510 | 1 | yes |
| C409936 | ERJ2RKF9103X | ERJ2RKF9103X | extended | 440 / 400 | 1 | yes |
| C485517 | TLV75733PDBVR | TLV75733PDBVR | extended | 35,659 / 34,215 | 1 | yes |
| C529281 | SN74LVC1G11DCKR | SN74LVC1G11DCKR | extended | 9,533 / 9,530 | 2 | yes |
| C545356 | BZT52C5V1S | BZT52C5V1S | extended | 1,710 / 1,700 | 3 | yes |
| C705784 | RT0603BRD0756K2L | RT0603BRD0756K2L | extended | 3,507 / 3,500 | 1 | yes |
| C855900 | AT0603BRD0754K9L | AT0603BRD0754K9L | extended | 759 / 450 | 1 | yes |
| C965555 | WS2812B-2020 | WS2812B-2020 | extended | 0 / 0 | 36 | yes |
| C2673506 | TMUX1101DCKR | TMUX1101DCKR | extended | 1,547 / 1,382 | 2 | yes |
| C2838502 | ESP32-C3-MINI-1-N4 | ESP32-C3-MINI-1-N4 | extended | 22,042 / 2,348 | 1 | yes |
| C2886898 | TL3342F160QG | TL3342F160QG | extended | 0 / 0 | 1 | yes |
| C3847777 | GRM3195C1H683JA05D | GRM3195C1H683JA05D | extended | 2,228 / 2,225 | 1 | yes |
| C7095263 (J1, not on the JLCPCB BOM: hand-soldered, O8) | USB4085-GF-A | USB4085-GF-A / USB4085-GF-A | extended | 2,107 / 334 | 1 | yes |

Class totals: 12 basic, 25 extended (BOM types). Stock below 5,000 on at least one site: C8207, C19653, C23259, C139392, C350557, C409936, C545356, C705784, C855900, C965555, C2673506, C2838502 (LCSC 2,348), C2886898, C3847777.
Change against the dates written in `sourcing.py`: C19653 JLCPCB 4 (2026-11-24) to 1; C409936 540 to 440; C855900 768 to 759; C705784 5,618 to 3,507; C3847777 2,338 to 2,228.

## 6. Second sources (parts with stock below 1,000, discontinued, or sole-sourced)

Only numbers and stock seen on the live pages are listed. "Not verified" means pin, footprint and electrical compatibility were not checked against datasheets.

| BOM part (LCSC, stock) | Candidates seen live | Assessment |
|---|---|---|
| WS2812B-2020 (C965555, 0, stop_product) | WS2812E-2020 C42417603 (JLCPCB 15,297 / LCSC 15,295, extended, SMD-4P 2.2x2 mm, 3.7-5.3 V, max +65 C); WS2812C-2020 "JLCPCB Assembly" C9900324506 (0 stock) | Not drop-in. E-2020 datasheet pin table is VDD/DOUT/GND/DIN (B-2020: DO/GND/DI/VDD), its page header reads "WS2812E-1313". The pad drawing matches the B-2020 pads, but the nets would need a swap (netlist, routing) and a 65 C limit fits the product only if the thermal analysis allows it. Needs an ADR and a new board revision. |
| TPS3808G01DBVR U5 (C19653, 1) | TPS3808G01QDBVRQ1 C130062 (LCSC 100; `sourcing.py`: "pin-compatible, datasheet not read"); TPS3808EG01DBVR C33144197 (JLCPCB 901); HT3808G01RTZ (HTCSEMI, LCSC 1,430, SOT-23-6) | Not verified. Distributor purchase of the exact part plus consigned supply is the safest route. |
| 0603WAF8873T5E R21 (C23259, 0) | No 887 k 0603 part on the page; neighbours C23248 (8.87 k), C23183 (487 k), C23245 (787 k) are other values | No second source found. Owner or engineer must search for 887 k 1 % 0603 or change the value. |
| TL3342F160QG SW1 (C2886898, 0) | Same-family variants C2886894, C4364807, C2886896 all 0; different switches C52178136 (Zhongdi, 2,969), C47195684 (SAMZO, 3,960) | No same-footprint source in stock. SW1 is a placeholder (plan 09), so mark DNP and hand-fit. |
| ERJ2RKF9103X R26 (C409936, 440) | ERJ2RKF9102X C413106 (8,912) is 91 k, not 910 k; C278603 (9101X, 910 ohm) 0 | No 910 k 0402 alternative found. Search other makers. |
| AT0603BRD0754K9L R_ILIM3 (C855900, 759 / 450) | AT0603DRD0754K9L C856345, AT0603BRE0754K9L C6126591: 0 stock | No same-value 0.1 % part in stock. `fab_check` pins the value 54.9 k 0.1 %, so find a 0.1 % thin-film 54.9 k before the next order. |
| TUSB321RWBR U1 (C139392, 2,056) | TUSB320IRWBR C80170 (613), TUSB322IRWBR C2674422 (1,665) | TI page: status ACTIVE (not NRND). LCSC `productCycle` is `normal` (the `sourcing.py` note "LCSC notes not recommended for new designs" was not found). TUSB320/322 are different devices, not second sources. Sole source: RISK entry. |
| TMUX1101DCKR U14, U15 (C2673506, 1,547) | TPTMUX1101DCKR C46472255 (TECH PUBLIC, 2,543) | Not verified. |
| SN74AHCT1G125DCKR U11 (C350557, 1,750) | none in stock on the page (SN74AHCT1G126 is a different function) | Sole source. |
| GRM3195C1H683JA05D C1 (C3847777, 2,228), BZT52C5V1S DZ1/14/15 (C545356, 1,710), RT0603BRD0756K2L R_ILIM2 (C705784, 3,507), SN74LVC1G04DCKR U2 (C8207, 3,146) | not looked up | Quantities are small (2 to 6 per 2-board order); stock covers the order, but there is no recorded second source. |

## 7. Not run, limits of this review

- I did not open the JLCPCB order page, BOM tool, DFM viewer or 3D preview (account steps). Stock is read from public part pages, not from the order flow; JLCPCB's order-time attrition and minimum-buy rules (`preMinPurchaseNum`, `lossNumber`) were not applied.
- Rotation offsets come from a community table; JLCPCB's real per-part orientation is only visible in their preview.
- The ESP32-C3-MINI-1 peak reflow temperature was not found in the saved datasheet copy (only "MSL 3").
- Pad-to-silk clearance and silk over pads were not measured from the Gerbers.
- The extended-part fee amount and any preferred-extended waiver could not be read from the pages.
- One housekeeping note: during this review a fetch (`lcsc_C51450.html`) was written to the repo root by mistake; I moved it to the scratchpad and `git status` was clean right afterwards. I modified no repository file. At the end of the review `git status` lists `pyproject.toml` (modified) and the untracked `scripts/sourcing_check.py` and `scripts/tests/test_sourcing_check.py`; I did not create or change these (another session or the coordinator did).

VERDICT: NO-GO for uploading this package to JLCPCB (steps that need the owner's account excepted). Reasons: C965555 (36 LEDs per board) is `stop_product` with 0 stock on both sites, so the board cannot be assembled as designed; U5 (C19653) has 1 unit in stock against 2 needed and is a must-place safety gate part; R21 (C23259) and SW1 (C2886898) have 0 stock. Before any upload: re-source the LED by ADR (the live 2020 alternative is not pin-compatible), settle U5, R21 and SW1 (consign, hand-fit, DNP or re-value), add a live stock check to `fab_check`, widen the tabs or accept a DFM query, and make the O4 rotation preview (section 3) and the U9 offset check mandatory.
