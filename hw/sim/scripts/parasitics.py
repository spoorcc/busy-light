#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Series R and L of the copper paths of the stored board (HW-003, HW-018). Estimate from closed formulas, not a field solver.

Read from the board file: tracks, vias, pads and the filled planes. A path is the lowest-inductance way over tracks and
vias between two pads; copper in planes and zones is not followed. L of a track is that of a microstrip (Hammerstad) over
the nearest plane: the adjacent one (0.21 mm) where it is filled, else the far one (1.29 mm). L of a via is
0.2 h (ln(4h/d) + 1) nH with h and d in mm (Johnson and Graham). Mutual inductance between conductors is not counted.

Usage: python3 -I parasitics.py      print the tables as Markdown
"""

from __future__ import annotations

import heapq
import math
import re
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
BOARD = ROOT / "hw/kicad/board/lumnal.kicad_pcb"

RHO = 1.72e-8  # ohm m
EPS_R = 4.4  # FR-4 prepreg, assumed
# Stack-up JLC04161H-7628 as in hw/kicad/gen/pcb_power_check.py (mm); the board file holds none.
COPPER_MM = {"F.Cu": 0.035, "In1.Cu": 0.0152, "In2.Cu": 0.0152, "B.Cu": 0.035}
DEPTH_MM = {"F.Cu": 0.0, "In1.Cu": 0.2358, "In2.Cu": 1.316, "B.Cu": 1.562}
H_NEAR_MM, H_FAR_MM = 0.2104, 1.29
ADJACENT = {"F.Cu": "In1.Cu", "B.Cu": "In2.Cu"}
PLATING_MM = 0.018  # via barrel, assumed
PLANES = {"GND": "In1.Cu", "+5V": "In2.Cu"}  # the plane a via of the net reaches
# IEC 61000-4-2 at 8 kV: 30 A first peak in 0.8 ns. Behind a series resistor the current is about 8 kV / (330 ohm + R).
ESD_PEAK_A, ESD_RISE_S, ESD_V, ESD_SOURCE_OHM = 30.0, 0.8e-9, 8000.0, 330.0
C0 = 299792458.0

_SEG = re.compile(
    r"\(segment\s*\(start ([-\d.]+) ([-\d.]+)\)\s*\(end ([-\d.]+) ([-\d.]+)\)\s*\(width ([\d.]+)\)\s*"
    r'\(layer "([^"]+)"\)\s*\(net "([^"]*)"\)'
)
_VIA = re.compile(
    r"\(via\s*\(at ([-\d.]+) ([-\d.]+)\)\s*\(size [\d.]+\)\s*\(drill ([\d.]+)\)\s*\(layers [^)]*\)"
    r'(?:\s*\([a-z_]+ (?:yes|no)\))*\s*\(net "([^"]*)"\)'
)


@dataclass(frozen=True)
class Pad:
    ref: str
    num: str
    net: str
    x: float
    y: float
    reach: float
    layers: tuple[str, ...]


@dataclass(frozen=True)
class Edge:
    to: tuple
    length: float
    r_mohm: float
    l_nh: float
    far: float = 0.0  # length (mm) without an adjacent plane
    via: bool = False


@dataclass(frozen=True)
class Path_:
    length: float
    r_mohm: float
    l_nh: float
    far: float
    vias: int
    nodes: tuple = ()


def microstrip_nh_per_mm(width: float, height: float, eps_r: float = EPS_R) -> float:
    u = width / height
    eps_eff = (eps_r + 1) / 2 + (eps_r - 1) / 2 / math.sqrt(1 + 12 / u)
    if u <= 1:
        z0 = 60 / math.sqrt(eps_eff) * math.log(8 / u + u / 4)
    else:
        z0 = 120 * math.pi / (math.sqrt(eps_eff) * (u + 1.393 + 0.667 * math.log(u + 1.444)))
    return z0 * math.sqrt(eps_eff) / C0 * 1e6  # H/m -> nH/mm


def via_nh(height: float, drill: float) -> float:
    return 0.2 * height * (math.log(4 * height / drill) + 1)


def inside(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    x, y, hit = point[0], point[1], False
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1], strict=True):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


class Board:
    def __init__(self, path: Path = BOARD) -> None:
        text = path.read_text(encoding="utf-8")
        self.segments = [
            (float(m[1]), float(m[2]), float(m[3]), float(m[4]), float(m[5]), m[6], m[7])
            for m in _SEG.finditer(text)
        ]
        self.vias = [(float(m[1]), float(m[2]), float(m[3]), m[4]) for m in _VIA.finditer(text)]
        self.pads = self._pads(text)
        self._graphs: dict[str, dict] = {}
        self.unfitted = set()
        for block in re.split(r"\n\t\(footprint\b", text)[1:]:
            if re.search(r'\(property "Value" "DNP', block):
                self.unfitted.add(re.search(r'\(property "Reference" "([^"]*)"', block)[1])
        self.planes: dict[str, list[list[tuple[float, float]]]] = {}
        for m in re.finditer(
            r'\(filled_polygon\s*\(layer "([^"]+)"\)(?:\s*\(island (?:yes|no)\))?\s*\(pts(.*?)\)\s*\)',
            text,
            re.DOTALL,
        ):
            pts = [(float(a), float(b)) for a, b in re.findall(r"\(xy ([-\d.]+) ([-\d.]+)\)", m[2])]
            self.planes.setdefault(m[1], []).append(pts)

    @staticmethod
    def _pads(text: str) -> list[Pad]:
        out = []
        for block in re.split(r"\n\t\(footprint\b", text)[1:]:
            at = re.search(r"\n\t\t\(at ([-\d.]+) ([-\d.]+)(?: ([-\d.]+))?\)", block)
            ref = re.search(r'\(property "Reference" "([^"]*)"', block)
            fx, fy, rot = float(at[1]), float(at[2]), math.radians(float(at[3] or 0))
            for pad in re.split(r"\n\t\t\(pad ", block)[1:]:
                head = re.match(r'"([^"]*)" (\w+)', pad)
                pos = re.search(r"\(at ([-\d.]+) ([-\d.]+)", pad)
                size = re.search(r"\(size ([\d.]+) ([\d.]+)\)", pad)
                net = re.search(r'\(net (?:\d+ )?"([^"]*)"\)', pad)
                px, py = float(pos[1]), float(pos[2])
                out.append(
                    Pad(
                        ref[1],
                        head[1],
                        net[1] if net else "",
                        fx + px * math.cos(rot) + py * math.sin(rot),
                        fy - px * math.sin(rot) + py * math.cos(rot),
                        max(float(size[1]), float(size[2])) / 2 + 0.05,
                        ("F.Cu", "B.Cu") if head[2] == "thru_hole" else ("F.Cu",),
                    )
                )
        return out

    def covered(self, layer: str, x: float, y: float) -> bool:
        return any(inside((x, y), poly) for poly in self.planes.get(ADJACENT[layer], []))

    def graph(self, net: str) -> dict[tuple, list[Edge]]:
        if net not in self._graphs:
            self._graphs[net] = self._graph(net)
        return self._graphs[net]

    def _graph(self, net: str) -> dict[tuple, list[Edge]]:
        adj: dict[tuple, list[Edge]] = {}

        def link(
            a: tuple,
            b: tuple,
            length: float,
            r: float,
            ind: float,
            far: float = 0.0,
            *,
            via: bool = False,
        ) -> None:
            adj.setdefault(a, []).append(Edge(b, length, r, ind, far, via))
            adj.setdefault(b, []).append(Edge(a, length, r, ind, far, via))

        ends: list[tuple[str, float, float]] = []
        for x0, y0, x1, y1, w, layer, n in self.segments:
            if n != net:
                continue
            length = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, math.ceil(length / 0.2))
            far = (
                sum(
                    not self.covered(
                        layer,
                        x0 + (x1 - x0) * (k + 0.5) / steps,
                        y0 + (y1 - y0) * (k + 0.5) / steps,
                    )
                    for k in range(steps)
                )
                * length
                / steps
            )
            ind = (length - far) * microstrip_nh_per_mm(w, H_NEAR_MM) + far * microstrip_nh_per_mm(
                w, H_FAR_MM
            )
            a, b = (layer, round(x0, 3), round(y0, 3)), (layer, round(x1, 3), round(y1, 3))
            link(a, b, length, RHO * length / (w * COPPER_MM[layer]) * 1e6, ind, far)
            ends += [a, b]
        ends = sorted(set(ends))
        for x, y, drill, n in self.vias:
            if n != net:
                continue
            here = [e for e in ends if math.hypot(e[1] - x, e[2] - y) <= drill / 2 + 0.15]
            layers = sorted(
                {e[0] for e in here} | ({PLANES[net]} if net in PLANES else set()),
                key=DEPTH_MM.__getitem__,
            )
            for layer in layers:
                node = ("via", layer, round(x, 3), round(y, 3))
                adj.setdefault(node, [])
                for e in here:
                    if e[0] == layer:
                        link(node, e, 0.0, 0.0, 0.0)
            area = math.pi * ((drill / 2 + PLATING_MM) ** 2 - (drill / 2) ** 2)
            for a, b in zip(layers, layers[1:], strict=False):
                h = DEPTH_MM[b] - DEPTH_MM[a]
                link(
                    ("via", a, round(x, 3), round(y, 3)),
                    ("via", b, round(x, 3), round(y, 3)),
                    0.0,
                    RHO * h / area * 1e6,
                    via_nh(h, drill),
                    via=True,
                )
        for pad in self.pads:
            if pad.net != net:
                continue
            node = ("pad", pad.ref, pad.num)
            adj.setdefault(node, [])
            for e in ends:
                if e[0] in pad.layers and math.hypot(e[1] - pad.x, e[2] - pad.y) <= pad.reach:
                    link(node, e, 0.0, 0.0, 0.0)
        return adj

    def path(self, net: str, sources: list[tuple], goal) -> Path_ | None:
        """Lowest-inductance path from any source node to the first node for which goal(node) is true."""
        adj = self.graph(net)
        queue = [(0.0, i, s, Path_(0, 0, 0, 0, 0, (s,))) for i, s in enumerate(sources) if s in adj]
        heapq.heapify(queue)
        seen, count = set(), len(queue)
        while queue:
            _, _, node, sofar = heapq.heappop(queue)
            if node in seen:
                continue
            seen.add(node)
            if goal(node):
                return sofar
            for e in adj[node]:
                if e.to not in seen:
                    count += 1
                    nxt = Path_(
                        sofar.length + e.length,
                        sofar.r_mohm + e.r_mohm,
                        sofar.l_nh + e.l_nh,
                        sofar.far + e.far,
                        sofar.vias + e.via,
                        (*sofar.nodes, e.to),
                    )
                    heapq.heappush(queue, (nxt.l_nh + 1e-6 * nxt.length, count, e.to, nxt))
        return None

    def pad_nodes(self, ref: str, net: str) -> list[tuple]:
        return [("pad", p.ref, p.num) for p in self.pads if p.ref == ref and p.net == net]

    def between(self, net: str, a: str, b: str) -> Path_ | None:
        targets = set(self.pad_nodes(b, net))
        return self.path(net, self.pad_nodes(a, net), lambda n: n in targets)

    def to_ground_plane(self, ref: str) -> Path_ | None:
        """From a GND pad of a part to the In1 plane (stub track and one via)."""
        return self.path(
            "GND", self.pad_nodes(ref, "GND"), lambda n: n[0] == "via" and n[1] == PLANES["GND"]
        )


# name, net, from, to
PATHS = (
    ("USB D+ J1 to array", "/USB_DP", "J1", "U16"),
    ("USB D+ array to module", "/USB_DP", "U16", "U9"),
    ("USB D- J1 to array", "/USB_DN", "J1", "U16"),
    ("USB D- array to module", "/USB_DN", "U16", "U9"),
    ("CC1 array to series resistor", "/CC1", "U16", "R24"),
    ("CC1 series resistor to controller", "/CC1_IC", "R24", "U1"),
    ("VBUS J1 to TVS1", "VBUS", "J1", "TVS1"),
    ("VBUS J1 to link R22", "VBUS", "J1", "R22"),
    ("VBUS_IC link to switch", "VBUS_IC", "R22", "U7"),
    ("VBUS_IC link to C2", "VBUS_IC", "R22", "C2"),
    ("Button contact to array TVS2", "/BUTTON", "R12", "TVS2"),
)
# protection part, its net, the two ends of the line it protects, series resistance ahead of it (ohm)
SHUNTS = (
    ("U16", "/USB_DP", "J1", "U9", 0.0),
    ("U16", "/USB_DN", "J1", "U9", 0.0),
    ("U16", "/CC1", "J1", "R24", 0.0),
    ("U16", "/CC2", "J1", "R25", 0.0),
    ("TVS1", "VBUS", "J1", "R22", 0.0),
    ("TVS2", "/BUTTON", "R12", "U9", 1000.0),
)
# part, supply net: the loop to its nearest capacitor on that net
SUPPLIES = (
    ("U9", "+3V3"),
    ("U8", "+3V3"),
    ("U8", "+5V"),
    ("U7", "VBUS_IC"),
    ("U7", "+5V"),
    ("U11", "+5V"),
    ("U1", "VDD_U1"),
    ("U5", "VDD_U1"),
)


def shunt(board: Board, part: str, net: str, a: str, b: str) -> tuple[float, float] | None:
    """(stub nH, ground nH) of a protection part: from its pad to the line a-b, and from its GND pad to the plane."""
    line = board.between(net, a, b)
    ground = board.to_ground_plane(part)
    if line is None or ground is None:
        return None
    on_line = set(line.nodes)
    stub = board.path(net, board.pad_nodes(part, net), lambda n: n in on_line)
    return (stub.l_nh, ground.l_nh) if stub else None


def esd_volts(l_nh: float, series_ohm: float) -> float:
    """L di/dt of the first ESD peak across l_nh."""
    amps = min(ESD_PEAK_A, ESD_V / (ESD_SOURCE_OHM + series_ohm))
    return l_nh * 1e-9 * amps / ESD_RISE_S


def decoupling(board: Board, part: str, net: str) -> tuple[str, float, float, bool] | None:
    """(capacitor, supply side nH, both ground connections nH, through the plane) of the loop to a capacitor on the net.

    A track between the pads is used where one exists. Else both pads go down a via into the +5V plane, the capacitor
    nearest in a straight line is taken, and the plane itself counts as zero."""
    caps = {p.ref for p in board.pads if p.ref[0] == "C" and p.net == net} - board.unfitted
    track = board.path(net, board.pad_nodes(part, net), lambda n: n[0] == "pad" and n[1] in caps)
    plane = False
    if track is not None:
        cap, supply = track.nodes[-1][1], track.l_nh
    else:
        layer = PLANES.get(net)
        down = board.path(
            net, board.pad_nodes(part, net), lambda n: n[0] == "via" and n[1] == layer
        )
        if down is None:
            return None
        here = next(p for p in board.pads if p.ref == part and p.net == net)
        near = sorted(
            (math.hypot(p.x - here.x, p.y - here.y), p.ref)
            for p in board.pads
            if p.ref in caps and p.net == net
        )
        for _, cap in near:
            up = board.path(
                net, board.pad_nodes(cap, net), lambda n: n[0] == "via" and n[1] == layer
            )
            if up is not None:
                break
        else:
            return None
        supply, plane = down.l_nh + up.l_nh, True
    own, other = board.to_ground_plane(part), board.to_ground_plane(cap)
    if own is None or other is None:
        return None
    return cap, supply, own.l_nh + other.l_nh, plane


def net_name(board: Board, name: str) -> str:
    """The net as the board spells it (with or without the leading slash)."""
    nets = {p.net for p in board.pads}
    return next(n for n in (name, name.lstrip("/"), "/" + name.lstrip("/")) if n in nets)


def main() -> int:
    board = Board()
    print("| Path | Length mm | Without adjacent plane mm | Vias | R mohm | L nH |")
    print("|---|---|---|---|---|---|")
    for name, net, a, b in PATHS:
        p = board.between(net_name(board, net), a, b)
        print(
            f"| {name} | "
            + (
                f"{p.length:.1f} | {p.far:.1f} | {p.vias} | {p.r_mohm:.0f} | {p.l_nh:.1f} |"
                if p
                else "no track path | | | | |"
            )
        )
    print(
        "\n| Protection part (line) | Stub to the line nH | Ground via path nH | Shunt nH | L di/dt at 8 kV, V |"
    )
    print("|---|---|---|---|---|")
    for part, net, a, b, series in SHUNTS:
        s = shunt(board, part, net_name(board, net), a, b)
        if s:
            total = s[0] + s[1]
            print(
                f"| {part} ({net.lstrip('/')}) | {s[0]:.2f} | {s[1]:.2f} | {total:.2f} | {esd_volts(total, series):.0f} |"
            )
        else:
            print(f"| {part} ({net.lstrip('/')}) | no track path | | | |")

    print(
        "\n| Supply pin | Capacitor | Joined by | Supply side nH | Ground connections nH | Loop nH |"
    )
    print("|---|---|---|---|---|---|")
    for part, net in SUPPLIES:
        d = decoupling(board, part, net_name(board, net))
        row = (
            f"{d[0]} | {'+5V plane' if d[3] else 'track'} | {d[1]:.1f} | {d[2]:.1f} | {d[1] + d[2]:.1f} |"
            if d
            else "not found | | | | |"
        )
        print(f"| {part} {net} | {row}")
    leds = {r: decoupling(board, r, "+5V") for r in (f"D{i}" for i in range(1, 37))}
    loops = sorted((d[1] + d[2], r) for r, d in leds.items() if d)
    planes = sum(d[3] for d in leds.values() if d)
    print(
        f"\nLED supply loops: {len(loops)} of 36 found ({planes} through the +5V plane). Lowest {loops[0][0]:.1f} nH ({loops[0][1]}), "
        f"median {loops[len(loops) // 2][0]:.1f} nH, highest {loops[-1][0]:.1f} nH ({loops[-1][1]})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
