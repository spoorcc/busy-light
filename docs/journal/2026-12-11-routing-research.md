# 2026-12-11 Research on routing quality (owner request: "look for research papers and studies")

Goal of the owner: a human-like, professional, production-worthy board. This note records what was found, how much of it was read, and
what it means for plan 22 step S5. It is a literature check, not a design decision.

## Sources (all 2026 arXiv preprints unless noted; none is peer reviewed as far as the pages show)
| Source | What it is | What was read |
|--------|-----------|---------------|
| [PCBWorld, arXiv 2607.05915](https://arxiv.org/html/2607.05915v1) (LG AI Research; KDD workshop, Aug 2026) | open-source KiCad-based routing benchmark; 679 real boards from PCBench; score = "Clean Pass" (all connections done and zero error-level DRC) | first half verbatim, rest a model summary |
| [CADET, arXiv 2611.16913](https://arxiv.org/html/2611.16913v1) (LG AI Research) | trains a routing policy on 100,000 synthetic boards; compares with Freerouting | about 36 % verbatim; appendices (incl. the human-layout comparison) not read |
| [PCBRouteAgent, arXiv 2611.08175](https://arxiv.org/html/2611.08175v2) (UT Dallas, TI, Iowa State) | an LLM (Claude Opus 5.5 / Haiku 5.5) plans topology, order and corridors; **KiCad's push-and-shove router** executes | read in full |
| [OmniRouting, arXiv 2608.04434](https://arxiv.org/html/2608.04434v1); [GenAI-in-PCB survey, arXiv 2606.17074](https://arxiv.org/html/2606.17074) | benchmark and survey | search snippets only |
| [GridLess](https://forum.kicad.info/t/gridless-a-gridless-topor-style-autorouter-for-kicad-10/72497) (KiCad forum) | gridless TopoR-style router; author's own 4-layer, 75-net test: 0 DRC errors, 28 vias against 30 by hand | forum post only, no review |
| [Altium routing rules](https://www.altium.com/documentation/altium-designer/pcb-routing-rule-width); patents [US8788999B1](https://patents.google.com/patent/US8788999) | industry practice: a width rule (preferred, minimum, maximum) and a separate neck-down *length* rule; a patent on routers that vary width with current | search snippets |

## What the studies show (numbers as the authors report them)
- Freerouting is the standard baseline. On real boards its clean-pass rate is 0.64 to 0.80 on medium boards and 0.30 on large ones
  (PCBRouteAgent, tables D3-A/B/C); PCBWorld reports 0.78 on its large split. CADET: 65.6 %.
- **PCBRouteAgent** (planner + KiCad push-and-shove executor) reaches 94.9 % (99 real boards), 100 % (10 medium) and 40 % (10 large) clean pass,
  against Freerouting's 75 %, 64 % and 30 % in the same paper. The authors state: more wire and vias than the baseline; a USB D+/D- pair is
  routed independently ("calls for electrical validation beyond connectivity"); the large-board result is the open problem; part of the D3-B result
  includes retries and an angle-repair pass, so it is not a first-attempt figure.
- CADET's evaluation covers two-layer boards with at most 100 pads; "boards with hundreds of pads or with more than two layers were not
  evaluated". Our board has four layers and more pads, so the published numbers do not transfer directly.
- **No study measures tidiness.** All score completeness and DRC-clean only. None checks width steps, corner angles or detours, which is what the
  project's gate (HW-019) adds. The 2026 survey is reported to note a gap in enforced design rules. For the owner's goal ("human-like") the literature gives
  no metric; the project's own gate is stricter than anything published that was found.
- Industry practice (Altium): a narrowed track is controlled by a width rule per net class plus a separate maximum-length rule for the narrow part. The current is
  left to the designer.

## What it means for S5
- The strongest published pattern is "plan the board like an engineer (topology, order, corridors), then route with a push-and-shove router", not "one run of a
  grid autorouter". This matches the owner's earlier idea (power first) and the project's `ROUTE_FIRST`, but replaces Freerouting's detailed routing with
  KiCad's push-and-shove router.
- Not verified: whether KiCad 10's push-and-shove router can be driven headless from the project's scripts (PCBRouteAgent and PCBWorld say they use KiCad's native
  operations; the access path was not read). This is the first thing to check before any plan.
- Not done: the CADET human-layout appendix, the OmniRouting and survey papers, GridLess's code, any IEEE or ACM paper (not searched beyond arXiv results).

## Feasibility of the push-and-shove router from our scripts (owner: "Yes", 2026-12-11)
- **Installed KiCad 10.0.8, SWIG `pcbnew` module:** no push-and-shove router. `dir(pcbnew)` has one match for ROUTER, PNS, SHOVE, WALKAROUND or AUTOROUT: `ROUTER_TRANSIENT`
  (a flag). The Python IPC client `kipy` is not installed; the IPC API talks to a running KiCad (not tested here whether it can start the router).
- **How the papers do it** (PCBWorld repository and its engine repository, read through the GitHub API on 2026-12-11): a **patched KiCad 9.0.8** is built from
  source with cmake and ninja (`build_rl_router.sh`; patched KiCad files plus C++ sources, pybind11 module `kicad_rl_router`, a server process on a unix
  socket). The engine repository is [LGAI-Research/PCBWorld-Engine](https://github.com/LGAI-Research/PCBWorld-Engine): GPL-3.0, 6 stars, last push 2026-11-11, "Derived from
  KiCad 9.0.8". PCBWorld itself is BSD-3-Clause; [PCBRouteAgent](https://github.com/chip-ai-agent/PCBRouteAgent) is BSD-3-Clause and runs on PCBWorld.
  The papers say the interface is headless; neither says that stock KiCad can do it.
- **Consequences if the project wanted this:** a new pinned tool built from source (hours of build, research-grade code, a GPL program used as a tool, not shipped with the
  product); the engine is KiCad 9 and our boards are KiCad 10 (board file version 20260206), so a conversion step and a check that nothing is lost would be needed (not tested);
  it needs an ADR and the owner's approval like the pinned Freerouting jar; the planner side in the papers calls a paid LLM API, but a deterministic planner could replace it.
- **Not done:** no build of the engine, no test of the KiCad 10 IPC API, no test of the engine on our board.
