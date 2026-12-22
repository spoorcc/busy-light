# Vishay WSK0612 datasheet (predecessor of WSKW0612), read 2026-12-22

- **Source:** LCSC copy linked from the LCSC product page C5128247 (WSK06125L000FEA, stock 0, discontinued at LCSC). 5 pages. The datasheet itself is marked "End of Life February-2021 - Alternative Device: WSKW0612". sha256 in `SHA256SUMS`.
- **Why saved:** the R22 Kelvin lead. The successor WSKW0612 (5L000, 1 % 1 W, listed by DigiKey) has no LCSC C-number found on 2026-12-22. Its own datasheet is on vishay.com, which the proxy refuses (not fetched).
- **Terminals:** 4-terminal design, Kelvin connections (I1, I2 current; E1, E2 voltage sense).
- **Rating and range (page 1):** 0612 body, P70C 1.0 W, tolerance 1.0 %, 0.50 mOhm to 5.0 mOhm; 5 mOhm listed as available.
- **TCR (page 2):** 0 to -150 ppm/C for 3, 4 and 5 mOhm (this is the WSK0612 figure; the WSKW0612 figure is not read here).
- **Outline:** L 0.060 in (1.50 mm), W 0.120 in (3.05 mm), H 0.015 in (0.38 mm).
- **Solder pad (page 3):** a 0.040 in (1.01 mm), b 0.135 in (3.43 mm), c 0.030 in (0.76 mm), d 0.015 in (0.38 mm), l 0.030 in (0.76 mm). The text does not label each dimension on a sketch; read as in the datasheet table.
- **Not in this file:** the WSKW0612 datasheet (Vishay, 2024 revision), its LCSC number, its stock and its JLCPCB class.

## Current WSKW0612 datasheet (added 2026-12-22, after www.vishay.com was allowed)

- **File:** `Vishay_WSKW0612_rev2024-04-04_doc30332.pdf`, Vishay document 30332, revision 04-Apr-2024, 5 pages. Source: https://www.vishay.com/docs/30332/wskw0612.pdf (linked from the Vishay product page 30332). sha256 in `SHA256SUMS`.
- **Ratings (page 1):** 0612 body, P70 C 1.0 W, tolerance 1.0 % and 5.0 %, range 0.5 mOhm to 5 mOhm ("other values may be available, contact factory"). AEC-Q200 rev D.
- **Ordering example:** WSKW06121L000FEA; the code table lists 5L000 = 0.005 Ohm.
- **TCR (page 2):** component TCR (terminal included, -55 to 150 C) +-150 ppm/C for 1 and 2 mOhm, +-75 ppm/C for 3 to 5 mOhm; element TCR under 20 ppm/C.
- **Terminals:** 4-terminal Kelvin: E1 and E2 voltage sense, I1 and I2 current.
- **Outline:** L 1.50 mm, W 3.05 mm, H 0.457 mm (0.018 in). Solder pad: a 1.01 mm, b 3.43 mm, c 0.762 mm, d 0.381 mm, l 0.76 mm (labels as in the datasheet table; the drawing's pad orientation was not mapped to the board land).
- **Superseded copy, not saved:** a 2016 revision (doc 48122, rev 29-Jun-16) lists 1 mOhm, 2 mOhm and 3 mOhm only. It is older than the 2024 revision and does not contradict it.
- **Not found:** an LCSC C-number for WSKW06125L000FEA (the 5 mOhm part). A DigiKey listing for it appears in a search result only; not fetched.
