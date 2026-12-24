# Material risk assessment for restricted substances

- **Status:** Draft. Not reviewed. **No declaration has been collected, and no material has been tested.**
- **Date:** 2026-12-24   **Written by:** the assistant   **Owner / approver:** Ben Spoor
- **Legal basis:** RoHS 2011/65/EU Art. 4, 7 and Annex II, III (read); REACH Art. 33 and Annex XVII (not read) *(verify)*; PPWR (EU) 2025/40 Art. 5 (read).
- **Method:** the principle of EN IEC 63000:2018: judge each material, then collect evidence that fits the risk. The text was not read. `substances-and-waste.md` holds the limits, the dates of the exemptions and the duties for waste.

## 1. How the risk is judged

Two questions give the class:

1. **Can the material contain a restricted substance?** This follows from the type of material.
2. **How good is the source of the evidence?** A maker with a public declaration per part number is better than a print shop.

| Class | Meaning | Evidence that is needed |
|-------|---------|-------------------------|
| Low | Unlikely, and a known maker | Declaration of the maker for the part number |
| Medium | Possible, or an exemption is usual | Declaration that **names each exemption**, and its end date |
| High | Usual in this material, or a weak source, or a person can put it in the mouth | Declaration **and** a test report of the material |

The class is a judgement of the assistant. It is not a finding about a part.

## 2. Material groups

Each part record in `sourcing/avl/` belongs to one group. The page generator checks this.

| ID | Group | What can be in it | Exemption that is usual | Class | Records or items | Evidence today |
|----|-------|-------------------|-------------------------|-------|------------------|----------------|
| P-01 | Radio module | Many materials in one part: chip, shield, solder, small parts | 7(a), 7(c)-I | Medium | `esp32-c3-mini-1` | none |
| P-02 | Integrated circuits | Lead in the chip attach; flame retardant in the package | 7(a) for power parts | Low | `74ahct1g125`, `74lvc1g04`, `tlv75733pdbv`, `tps2553`, `tps3808g01`, `tusb321` | none |
| P-03 | LEDs | Lead in glass or solder; cadmium only in quantum dots, not expected | none expected | Medium | `ws2812b` | none |
| P-04 | Chip resistors | **Lead in the glass of the film** | 7(c)-I, until 30 Jun 2027 | Medium | `100--r-0402-1005metric`, `100k--r-0402-1005metric`, `10k--r-0402-1005metric`, `16-2k-0-1`, `180k--r-0402-1005metric`, `1k--r-0402-1005metric`, `330--r-0402-1005metric`, `470--r-0402-1005metric`, `5m-1-1w`, `887k`, `910k-1--r-0402-1005metric` | none |
| P-05 | Ceramic capacitors | Lead in the dielectric is not expected below 125 V AC or 250 V DC | none expected | Low | `100n--c-0402-1005metric`, `100n`, `10u-10v-x5r`, `10u-25v-x5r`, `1n--c-0402-1005metric`, `1u--c-0402-1005metric`, `2-2u-16v-x5r`, `4-7u-16v-x5r`, `68n-c0g-5-50v` | none |
| P-06 | Diodes and surge protection | **Solder with much lead** at the chip | 7(a), until 30 Jun 2027 | Medium | `bzt52c5v1s`, `esd-diode`, `tpd4e05u06dqar`, `tvs` | none |
| P-07 | USB-C receptacle | Lead in brass contacts and steel shell; phthalates in plastic. **A child can put it in the mouth** | 6(c), 6(a): not permitted for this case | High | `usb-c-receptacle` | none |
| P-08 | Button switch | Lead in the contact alloy; not accessible | 6(c), until 30 Jun 2027 | Medium | `b3u-1000p` | none |
| P-09 | Bare board | Brominated flame retardant, which is mostly not restricted; finish; ink | none expected | Medium | Laminate, copper, lead-free finish, solder mask, ink | none |
| P-10 | Solder and flux | Lead, if a line is shared with leaded work | none | Medium | Paste of the assembler; wire for J1 by hand | none |
| P-11 | Housing, lid, button disc | Pigments with lead or cadmium; recycled plastic with old flame retardant. **Touched, and can be in the mouth** | none | High | Material not chosen (issue #42) | none |
| P-12 | Label, adhesive, ink | Phthalates in soft plastic or ink | none | High | Not designed (issue #62) | none |
| P-13 | Feet, if used | Phthalates and oils in rubber or soft plastic. **A small part** | none | High | Not designed | none |
| P-14 | Packaging | Sum of lead, cadmium, mercury and hexavalent chromium at most 100 mg/kg; recycled paper can hold ink residue | none | Medium | Not designed (issue #60) | none |

## 3. What this shows

1. **Most of the attention belongs to few materials.** P-07, P-11, P-12 and P-13 are what a person touches. They are also the parts that are not yet chosen.
2. **P-04, P-06 and P-08 depend on exemptions that end on 30 June 2027.** A sale after that date needs other parts, or an exemption that is renewed.
3. **P-07 comes first.** The exemption for lead in brass and steel does not cover a part that a child can put in the mouth. Ask the maker for a lead-free version, or for the low release rate.
4. **Printing in own work moves the risk to the user of the printer.** A maker of filament rarely gives a declaration. Prefer a material with a certificate for the finished housing.

## 4. Order of work

1. Choose the housing material with its declaration as a condition (issue #42).
2. Ask for P-07, then for P-04, P-06 and P-08: "Which exemption, and which end date?"
3. Take the public declarations of P-01, P-02, P-03 and P-05.
4. Make the declaration a condition of the order at the board assembler: P-09, P-10.
5. Test P-11, P-12 and P-13 from the first series, by a laboratory.
6. Store each document with its date. Repeat each [24] months and at each change of a part (HW-030).

All steps are part of issue #59.
