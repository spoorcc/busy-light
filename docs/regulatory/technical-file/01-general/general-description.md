# General description

- **Status:** Draft (assistant, 2026-12-25). The owner has not reviewed it.
- **Baseline:** none. The board is not ordered and no release tag exists for it.

This document collects facts that other project documents already hold. It adds no specification.

| Subject | Fact | Source |
|---------|------|--------|
| Product | Lumnal, a status light for a desk. It shows the state of build jobs or of a person | `docs/requirements/`, `../../applicability.md` section 1 |
| User and place | Consumers or professionals, indoors in an office or a home. The owner has not confirmed this | `../../applicability.md` section 1 |
| Supply | USB-C, 5 V, from a source of the user. No mains voltage inside and no battery | SYS-020, `../../applicability.md` |
| Radio | Wi-Fi, by the module Espressif ESP32-C3-MINI-1-H4X | ADR-0003, `sourcing/avl/esp32-c3-mini-1.yaml` |
| Light | 36 RGB LEDs: 32 in the ring and 4 below the button | ADR-0027 |
| Board | Round, 58.5 mm, four copper layers, parts on one side | `hw/kicad/board/README.md` |
| Housing | Printed in PETG for the prototypes, 65.5 mm across. Not printed yet | ADR-0011, ADR-0027, ADR-0045 |
| Accessories | Screw ring, desk stand, monitor mount. Models only | MECH-017 to MECH-019, plan 37 |
| Input protection | Load switch TPS25200 with a current limit and an overvoltage clamp | ADR-0043 |
| Software | Zephyr firmware with a web interface on the device and an update over the network | ADR-0002, SYS-029 |
| Variants | One | `hw/kicad/board/` |
| Market | EU only for now. The first 10 units are prototypes for the owner | `../../applicability.md` section 1 |
| Support period | 5 years | `../../applicability.md` section 1 |

Pictures: board [top](../../../verification/reports/images/board-pcb-top3d.png) and
[bottom](../../../verification/reports/images/board-pcb-bottom3d.png). They are drawings from the board file, not photos.

## Open

- The name and the postal address of the manufacturer (`../../applicability.md`, question 6).

- The type and serial marking on the product, and photos of a built unit.

- The intended use, confirmed by the owner.
