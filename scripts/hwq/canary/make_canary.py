# SPDX-License-Identifier: Apache-2.0
"""Canary boards for the strict DRC (plan 12 step S6, plan 22 S1b). Needs pcbnew (the KiCad image).

`build_floor_board(folder)` writes `canary.kicad_pcb` and a loose `canary.kicad_pro` into `folder`:
a 30 x 30 mm board with ONE deliberate violation per constraint of `rules/strict.kicad_dru`, each
far from the others. Under the loose project (every minimum 0, net class clearance 0) the board
shows none of them; the strict rule file must report each.
`FLOOR_CASES` maps the constraint to the DRC type that KiCad reports and to what the case draws.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# constraint of strict.kicad_dru -> (DRC type KiCad reports, what the case draws)
FLOOR_CASES: dict[str, tuple[str, str]] = {
    "clearance": ("clearance", "two tracks of different nets 0.05 mm apart"),
    "track_width": ("track_width", "a track 0.10 mm wide"),
    "via_diameter": ("via_diameter", "a via of 0.5 mm with a 0.2 mm drill"),
    "annular_width": ("annular_width", "a via of 0.6 mm with a 0.4 mm drill"),
    "hole_size": ("drill_out_of_range", "two vias with a 0.2 mm drill"),
    "hole_to_hole": ("hole_to_hole", "two holes 0.40 mm apart edge to edge"),
    "hole_clearance": ("hole_clearance", "a track 0.15 mm from an unplated hole"),
    "edge_clearance": ("copper_edge_clearance", "a track 0.05 mm from the board edge"),
    "silk_clearance": ("silk_overlap", "a silk line 0.20 mm from a pad edge"),
    "text_height": ("text_height", "a silk text 0.8 mm high"),
    "text_thickness": ("text_thickness", "a silk text with 0.10 mm strokes"),
}
LOOSE_MINIMA = (
    "min_clearance", "min_track_width", "min_via_diameter", "min_through_hole_diameter",
    "min_via_annular_width", "min_hole_clearance", "min_hole_to_hole", "min_copper_edge_clearance",
    "min_text_height", "min_text_thickness", "min_silk_clearance", "min_connection",
    "min_microvia_diameter", "min_microvia_drill", "min_resolved_spokes", "min_groove_width",
)  # fmt: skip


def loose_project(netclass_clearance: float = 0.0) -> dict[str, Any]:
    """A project whose minima are 0 (net class clearance as given): nothing is below its floors."""
    default_class = {
        "name": "Default", "clearance": netclass_clearance, "track_width": 0.2, "via_diameter": 0.6,
        "via_drill": 0.3, "diff_pair_gap": 0.25, "diff_pair_width": 0.2, "priority": 2147483647,
    }  # fmt: skip
    return {
        "board": {
            "design_settings": {"rules": dict.fromkeys(LOOSE_MINIMA, 0), "rule_severities": {}}
        },
        "net_settings": {"classes": [default_class], "meta": {"version": 5}},
        "meta": {"filename": "canary.kicad_pro", "version": 3},
    }


class _Board:
    """Thin helpers over a pcbnew BOARD; coordinates and sizes are millimetres."""

    def __init__(self) -> None:
        import pcbnew  # noqa: PLC0415  pcbnew only inside KiCad

        self.p = pcbnew
        self.board = pcbnew.BOARD()
        self.board.SetCopperLayerCount(2)
        self.nets = {}
        for name in ("A", "B"):
            self.nets[name] = pcbnew.NETINFO_ITEM(self.board, name)
            self.board.Add(self.nets[name])

    def pt(self, x: float, y: float) -> Any:
        return self.p.VECTOR2I(self.p.FromMM(x), self.p.FromMM(y))

    def track(
        self, a: tuple[float, float], b: tuple[float, float], w: float, net: str = "A"
    ) -> None:
        t = self.p.PCB_TRACK(self.board)
        t.SetStart(self.pt(*a))
        t.SetEnd(self.pt(*b))
        t.SetWidth(self.p.FromMM(w))
        t.SetLayer(self.p.F_Cu)
        t.SetNet(self.nets[net])
        self.board.Add(t)

    def via(self, at: tuple[float, float], dia: float, drill: float, net: str = "A") -> None:
        v = self.p.PCB_VIA(self.board)
        v.SetPosition(self.pt(*at))
        v.SetViaType(self.p.VIATYPE_THROUGH)
        v.SetLayerPair(self.p.F_Cu, self.p.B_Cu)
        v.SetWidth(self.p.FromMM(dia))
        v.SetDrill(self.p.FromMM(drill))
        v.SetNet(self.nets[net])
        self.board.Add(v)

    def line(self, a: tuple[float, float], b: tuple[float, float], layer: int, w: float) -> None:
        s = self.p.PCB_SHAPE(self.board)
        s.SetShape(self.p.SHAPE_T_SEGMENT)
        s.SetStart(self.pt(*a))
        s.SetEnd(self.pt(*b))
        s.SetLayer(layer)
        s.SetWidth(self.p.FromMM(w))
        self.board.Add(s)

    def text(self, txt: str, at: tuple[float, float], size: float, thickness: float) -> None:
        t = self.p.PCB_TEXT(self.board)
        t.SetText(txt)
        t.SetPosition(self.pt(*at))
        t.SetTextSize(self.p.VECTOR2I(self.p.FromMM(size), self.p.FromMM(size)))
        t.SetTextThickness(self.p.FromMM(thickness))
        t.SetLayer(self.p.F_SilkS)
        self.board.Add(t)

    def footprint(self, ref: str, at: tuple[float, float], hole_at: tuple[float, float]) -> None:
        """One SMD pad 1 x 1 mm (net A) at `at` and one 0.5 mm unplated hole. The load sentinel of
        drc_strict.py fires once per footprint, so a board needs one."""
        p = self.p
        fp = p.FOOTPRINT(self.board)
        fp.SetReference(ref)
        fp.SetPosition(self.pt(*at))
        pad = p.PAD(fp)
        pad.SetNumber("1")
        pad.SetShape(p.PAD_SHAPE_RECT)
        pad.SetAttribute(p.PAD_ATTRIB_SMD)
        pad.SetLayerSet(p.PAD.SMDMask())
        pad.SetSize(p.VECTOR2I(p.FromMM(1), p.FromMM(1)))
        pad.SetPosition(self.pt(*at))
        pad.SetNet(self.nets["A"])
        fp.Add(pad)
        hole = p.PAD(fp)
        hole.SetNumber("")
        hole.SetShape(p.PAD_SHAPE_CIRCLE)
        hole.SetAttribute(p.PAD_ATTRIB_NPTH)
        hole.SetSize(p.VECTOR2I(p.FromMM(0.5), p.FromMM(0.5)))
        hole.SetDrillSize(p.VECTOR2I(p.FromMM(0.5), p.FromMM(0.5)))
        hole.SetLayerSet(p.PAD.UnplatedHoleMask())
        hole.SetPosition(self.pt(*hole_at))
        fp.Add(hole)
        self.board.Add(fp)

    def save(self, folder: Path, project: dict[str, Any]) -> Path:
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / "canary.kicad_pcb"
        self.p.SaveBoard(str(path), self.board)
        (folder / "canary.kicad_pro").write_text(json.dumps(project, indent=2), encoding="utf-8")
        return path


def build_floor_board(folder: Path, netclass_clearance: float = 0.0, gap: float = 0.05) -> Path:
    """The board of plan 12 S6 (a); `gap` is the edge-to-edge distance of the clearance tracks."""
    b = _Board()
    edge = b.p.Edge_Cuts
    for a, c in (((0, 0), (30, 0)), ((30, 0), (30, 30)), ((30, 30), (0, 30)), ((0, 30), (0, 0))):
        b.line(a, c, edge, 0.1)
    b.footprint("CAN1", (20, 5), hole_at=(10, 14))
    b.track((5, 5), (10, 5), 0.2, "A")  # clearance: with the track below
    b.track((5, 5.2 + gap), (10, 5.2 + gap), 0.2, "B")
    b.track((5, 8), (10, 8), 0.10)  # track_width
    b.via((5, 11), 0.5, 0.2)  # via_diameter
    b.via((8, 11), 0.6, 0.4)  # annular_width
    b.via((11, 11), 0.7, 0.2)  # hole_size
    b.via((5, 17), 0.6, 0.3)  # hole_to_hole (same net, so no copper clearance)
    b.via((5.7, 17), 0.6, 0.3)
    b.track((10.5, 12), (10.5, 16), 0.2)  # hole_clearance to the unplated hole at (10, 14)
    b.track((15, 29.85), (25, 29.85), 0.2)  # edge_clearance: the edge is at y = 30
    # silk_clearance: KiCad checks silk against pads only (not silk against silk, not text). The
    # line is 0.20 mm from the pad edge (y = 5.5): the loose project reports no silk_overlap, the
    # strict floor of 0.15 mm does (a gap above the floor: probably the mask margin is counted).
    b.line((19, 5.75), (21, 5.75), b.p.F_SilkS, 0.1)
    b.text("ABC", (20, 10), 0.8, 0.15)  # text_height
    b.text("ABC", (20, 13), 1.0, 0.10)  # text_thickness
    return b.save(folder, loose_project(netclass_clearance))


def build_netclass_board(folder: Path) -> Path:
    """Plan 12 S6 (b): a case stricter than the net class. The net class allows 0.10 mm clearance
    and the two tracks are 0.12 mm apart, so the loose project passes; the strict floor (0.15 mm)
    must still report it."""
    return build_floor_board(folder, netclass_clearance=0.10, gap=0.12)
