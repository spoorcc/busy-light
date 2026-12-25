<div align="center">

<img src="docs/site/_art/logo.svg" alt="Lumnal logo: a dark disc with a ring of four colour arcs and four yellow LEDs" width="96">

# Lumnal

**A Wi-Fi status ring for desks, doors and build rooms.**
A ring of RGB LEDs that shows your Jenkins build status or any other level, with no app and no cloud account.

[![CI](https://github.com/spoorcc/busy-light/actions/workflows/ci.yml/badge.svg)](https://github.com/spoorcc/busy-light/actions/workflows/ci.yml)
![Status: design phase](https://img.shields.io/badge/status-design%20phase-orange)
![Zephyr 4.5.0](https://img.shields.io/badge/Zephyr-4.5.0-7e57c2?logo=zephyrproject&logoColor=white)
![ESP32-C3](https://img.shields.io/badge/MCU-ESP32--C3-e7352c?logo=espressif&logoColor=white)
![KiCad 10](https://img.shields.io/badge/KiCad-10-314cb0?logo=kicad&logoColor=white)
![FreeCAD 1.1](https://img.shields.io/badge/FreeCAD-1.1-ae1c28?logo=freecad&logoColor=white)
![Market: EU](https://img.shields.io/badge/market-EU%20(not%20certified)-003399)
[![Code: Apache-2.0](https://img.shields.io/badge/code-Apache--2.0-blue)](LICENSES/Apache-2.0.txt)
[![Docs, hardware, mechanics: CC BY-NC-SA 4.0](https://img.shields.io/badge/docs%20%C2%B7%20hardware%20%C2%B7%20mechanics-CC%20BY--NC--SA%204.0-lightgrey)](LICENSES/CC-BY-NC-SA-4.0.txt)
[![Issues and reviews welcome](https://img.shields.io/badge/issues%20%26%20reviews-welcome-brightgreen)](CONTRIBUTING.md)

[Documentation](docs/README.md) ·
[Explanations](docs/site/index.md) ·
[Project status](docs/site/reference/project-status.md) ·
[Build and check](docs/contributing/develop-and-check.md) ·
[Requirements](docs/requirements/needs.md) ·
[Architecture decisions](docs/decisions/) ·
[Roadmap](#roadmap) ·
[Contributing](CONTRIBUTING.md) ·
[Security](SECURITY.md)

</div>

> **Status: design phase.** There is no released firmware, no manufactured hardware and no order package
> that may be ordered. Nothing here is certified, and no conformity with any regulation is claimed.
> The stored board is checked by script but is not an order candidate. Read the
> [project status](docs/site/reference/project-status.md) for what is decided, what exists and what was not run.

## What is it?

Lumnal (lumen + signal, formerly busy-light) is a small round device with a ring of individually controllable RGB LEDs. It joins your Wi-Fi,
listens to your build server or fetches its status over REST, and turns that into a colour or a level you can see
from across the room.

The first use case is a **Jenkins build light**: green, red, unstable, running, aborted. The second is a
**level gauge**: the ring fills like a dial from 0 to 100 percent for queue length, test pass rate, or any number
a REST endpoint can give.

## Use cases

**First release use cases:** a busy light and a Jenkins build or agent indicator. In both, Lumnal communicates information with light:
a status shown by colour and animation, or a level shown like a gauge.

**Future directions (not requirements, not built):** follow other sources such as Teams, Slack or Zoom presence or CI job
status; let a local user accept or report something with the button so that the local status and colour change; report a
local status to other systems; signal an incident or an intervention where a local user must report one.

Lumnal is an indicator. It is not a safety-rated alarm and the project makes no safety-function claim.

## Why another status light?

Most status lights need a vendor app, a cloud account or a USB cable to a PC. lumnal is designed around a
different set of goals.

| Goal | What it means |
|------|---------------|
| **Works on a shared, untrusted network** | Per-unit access point password, encrypted provisioning, authenticated and signed updates. |
| **No app, no cloud** | Set-up and configuration through a web page served by the device itself. |
| **Small enough to put anywhere** | About 65.5 mm across in the current housing model (MECH-001 allows at most 66 mm), powered over USB-C. |
| **Cheap to build** | Target assembled board cost of EUR 10 to 20 with a prototype shop. |
| **Source-available and reproducible** | Software, hardware and mechanics are all in this repository, with generated files and checks that anyone can rerun. Code is Apache-2.0. Documentation, hardware and mechanics are free to copy and build for non-commercial use. |
| **Built like a product** | Requirements, decisions, risks and tests are traced from the first line, with EU market access (CE) in mind from day one. |

## Planned features

A ring of RGB LEDs with status colours, animations and a gauge mode. It takes Jenkins build events or polls the REST
API, and it is set up through its own Wi-Fi access point and web page, with no app. Updates are signed, and power comes
from USB-C with a hardware current limit. The full list, and the diagram of the parts, are in the
[project status](docs/site/reference/project-status.md).

## Pictures

![Proposed software blocks: Jenkins and a phone browser talk to the device; inside the device source adapters, mapping, display engine, network manager, web server and settings store](docs/diagrams/generated/plantuml/arch-system-blocks.svg)

*Proposed software blocks (draft architecture).*

### The board

The stored prototype board: round 58.5 mm, 36 LEDs, 4 copper layers, every part on the top side.

| Top (3D render) | Bottom (3D render) |
|---|---|
| <img src="docs/verification/reports/images/board-pcb-top3d.png" alt="Round green 58.5 mm board seen from the top: 32 LEDs in two arcs, a gap at the USB-C receptacle, the ESP32-C3 module at the left edge and the centre switch with four LEDs around it" width="420"> | <img src="docs/verification/reports/images/board-pcb-bottom3d.png" alt="Bottom of the board: fourteen round test points with labels, three fiducials and the identification text" width="420"> |

### Routing

The board is routed by script, not by an autorouter. The copper layers show the result: the ground plane on In1, the +5 V plane on In2, and the signal tracks on the outer layers.

| Copper layers | Order panel (3D render) |
|---|---|
| <a href="docs/verification/reports/images/board-pcb-layers.png"><img src="docs/verification/reports/images/board-pcb-layers.png" alt="Four copper layers in a grid: F.Cu with the LED pads, In1.Cu as a ground plane, In2.Cu as a +5 V plane, B.Cu with tracks and test points" width="420"></a> | <img src="docs/verification/reports/images/board-panel-top3d.png" alt="The board in a panel of 58.5 by 72.5 mm with rails, tooling holes, fiducials and four mouse-bite tabs" width="420"> |

How the copper is drawn, the layout rules that are checked and the gates are in the [routing strategy](docs/contributing/routing-strategy.md). The schematic crops are in the [board notes](hw/kicad/board/README.md).

### Renders

| Housing model, exploded | Stored board in the housing model, exploded |
|---|---|
| <img src="docs/verification/reports/images/housing-model-exploded.png" alt="Exploded view of the generated housing model: centre disc, lid, stop ring, base cup and accessory ring" width="420"> | <img src="docs/verification/reports/images/housing-board-exploded.png" alt="Exploded view of the stored board in the housing: centre disc, lid, stop ring, round board with the LED ring, base cup and accessory ring" width="420"> |

| Back of the base | Accessory ring |
|---|---|
| <img src="docs/verification/reports/images/housing-model-back.png" alt="Back of the base with the annular bayonet groove: three entry sectors, lock lips and stops, and the open centre for the label" width="420"> | The accessories mount on the back: see [how to mount Lumnal](docs/site/how-to/mount-lumnal.md). The picture with the board still shows the USB window of before plan 37. The renders are not fit tests. See the [housing](docs/site/explanation/housing.md) page. |

## Roadmap

| Phase | Goal | State |
|-------|------|-------|
| **0. Foundation** | Process, requirements, decisions, risks, regulatory outline, CI | in progress |
| **1. Spikes** | Prove the risky parts on a dev kit: Wi-Fi access point, web page, LED drive, power budget, secure boot | planned |
| **2. Prototype** | Ten internal prototypes: schematic, board, housing, first firmware | started; the board is not an order candidate |
| **3. Verify** | Test cases against approved requirements, pre-compliance tests | planned |
| **4. Release candidate** | Signed firmware, documentation, technical file | planned |

Dates are deliberately not given. Phases start when the previous one has evidence. The phase details are in the
[project status](docs/site/reference/project-status.md).


## How the project works

lumnal is run like a small regulated company, because the goal is a product that could be sold.

- **Specification before implementation.** No firmware, board or housing change without an approved requirement it traces to.
- **Decisions are recorded.** Costly choices get an architecture decision record with real alternatives, weighted criteria and a critical review.
- **Evidence over claims.** A result is only reported with its test or analysis. What was not run is stated.
- **Everything is code.** Diagrams, hardware (KiCad files generated from scripts) and mechanics (FreeCAD from scripts) are text sources with checks in CI.
- **Documentation is part of the product.** User documentation follows a controlled-language standard (ASD-STE100 principles).
- **EU market access from the start.** Cyber Resilience Act, Radio Equipment Directive, RoHS and friends are tracked in [`docs/regulatory/`](docs/regulatory/README.md). The project states which evidence exists and never states that the product "is compliant".

The full process is in [`docs/process/README.md`](docs/process/README.md).

## Repository layout

| Path | Contents |
|------|----------|
| [`sw/`](sw/) | Zephyr application, west manifest, tests |
| [`hw/`](hw/) | KiCad project, simulation, fabrication outputs, datasheets |
| [`mech/`](mech/) | FreeCAD models, exports, drawings, analysis |
| [`docs/`](docs/README.md) | Process, requirements, architecture, decisions, risk, verification, regulatory, user docs, standards |
| [`scripts/`](scripts/) | Traceability, documentation and CI check scripts |

## Getting started

Build the firmware (needs the Zephyr SDK and `west`):

```sh
west init -l sw
west update
west build -b <board> sw/app
```

The repository checks, the hardware and mechanical checks and the order package are described in
[build and check](docs/contributing/develop-and-check.md).


## Contributing

Ideas, reviews and critical questions are welcome. Pull requests with code or documents are not accepted until the contributor terms have had a legal check. Please read [`CONTRIBUTING.md`](CONTRIBUTING.md) first.
A good first contribution is to challenge a draft requirement or a proposed decision in
[`docs/decisions/`](docs/decisions/): write down the alternative you would pick and why.

## Security

lumnal is designed for shared networks. To report a vulnerability, follow [`SECURITY.md`](SECURITY.md).
The planned vulnerability handling and key management are drafts under
[`docs/regulatory/technical-file/05-cybersecurity/`](docs/regulatory/technical-file/05-cybersecurity).

## License

| Part | Licence |
|------|---------|
| Code (firmware, scripts, generators, CI, assistant instructions in `.claude/`) | [Apache-2.0](LICENSES/Apache-2.0.txt) |
| Documentation, hardware, mechanics, images | [CC BY-NC-SA 4.0](LICENSES/CC-BY-NC-SA-4.0.txt) |
| Commercial use of the hardware, mechanics or documentation | Separate licence from the owner |

You may copy, study and build from the hardware and mechanical files for non-commercial purposes. Using a unit that you
bought is not restricted. The non-commercial parts are **source-available, not open source hardware**.
Details and the path-by-path map are in [`LICENSE.md`](LICENSE.md) and [`REUSE.toml`](REUSE.toml);
the decision is [ADR-0015](docs/decisions/ADR-0015-licensing-corrections.md). Third-party parts such as Zephyr keep their own licences.
This is not legal advice.
