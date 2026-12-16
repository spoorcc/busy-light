# SPDX-License-Identifier: Apache-2.0
"""Routing and placement quality rules RQ-01 to RQ-14 (plan 12, S3; RV-037, plan 27).

Numbers: `thresholds.py`. Rule text: `docs/standards/hw-quality-rules.md`.
A node is a point (rounded to 0.001 mm) where same-net, same-layer segment ends meet. A run is a
chain of segments joined at nodes that have exactly two segment ends and no pad or via.
"""

from __future__ import annotations

import heapq
import math
import re
from collections import defaultdict
from collections.abc import Callable

from hwq.findings import Finding
from hwq.pcb import Board, Pad, Segment
from hwq.policy import Policy
from hwq.thresholds import Thresholds

ROUND = 3
TWO_ENDS = 2
ANGLE_STEP_DEG = 45.0
WIDTH_EPS = 1e-6
ACUTE_TOL_DEG = 0.5

Key = tuple[str, str, float, float]
End = tuple[int, str]


def _pt(x: float, y: float) -> tuple[float, float]:
    return round(x, ROUND), round(y, ROUND)


class Nodes:
    """Segment ends grouped by node, with pad and via contact."""

    def __init__(self, board: Board, th: Thresholds) -> None:
        self.board = board
        self.th = th
        self.ends: dict[Key, list[End]] = defaultdict(list)
        for i, s in enumerate(board.segments):
            self.ends[(s.net, s.layer, *_pt(s.ax, s.ay))].append((i, "a"))
            self.ends[(s.net, s.layer, *_pt(s.bx, s.by))].append((i, "b"))
        self._pads = board.pads_by_net()
        self._vias: dict[str, list[tuple[float, float]]] = defaultdict(list)
        for v in board.vias:
            self._vias[v.net].append((v.x, v.y))

    def pad_at(self, net: str, layer: str, x: float, y: float) -> Pad | None:
        for p in self._pads.get(net, []):
            if layer in p.layers or "*.Cu" in p.layers:
                reach = max(max(p.w, p.h) / 2, self.th.node_tol_mm) + 0.01
                if math.hypot(p.x - x, p.y - y) <= reach:
                    return p
        return None

    def via_at(self, net: str, x: float, y: float) -> bool:
        return any(
            math.hypot(vx - x, vy - y) <= self.th.node_tol_mm for vx, vy in self._vias.get(net, [])
        )

    def touches(self, key: Key) -> bool:
        net, layer, x, y = key
        return self.pad_at(net, layer, x, y) is not None or self.via_at(net, x, y)

    def two_end_nodes(self) -> list[tuple[Key, Segment, Segment]]:
        out = []
        for key, ends in self.ends.items():
            if len(ends) == TWO_ENDS and ends[0][0] != ends[1][0]:
                out.append((key, self.board.segments[ends[0][0]], self.board.segments[ends[1][0]]))
        return out


def _where(key: Key) -> str:
    return f"{key[0]}@{key[2]:.3f},{key[3]:.3f}"


def _direction_away(seg: Segment, x: float, y: float) -> tuple[float, float]:
    """Vector from the node (x, y) along `seg` to its other end."""
    if _pt(seg.ax, seg.ay) == _pt(x, y):
        return seg.bx - seg.ax, seg.by - seg.ay
    return seg.ax - seg.bx, seg.ay - seg.by


def _interior_angle(u: tuple[float, float], v: tuple[float, float]) -> float:
    nu, nv = math.hypot(*u), math.hypot(*v)
    if nu == 0 or nv == 0:
        return 180.0
    c = max(-1.0, min(1.0, (u[0] * v[0] + u[1] * v[1]) / (nu * nv)))
    return math.degrees(math.acos(c))


def rq01_width_continuity(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    del policy
    nodes = Nodes(board, th)
    out = []
    for key, s1, s2 in nodes.two_end_nodes():
        if abs(s1.width - s2.width) <= WIDTH_EPS or nodes.touches(key):
            continue
        narrow = s1 if s1.width < s2.width else s2
        far = (
            (narrow.bx, narrow.by)
            if _pt(narrow.ax, narrow.ay) == _pt(key[2], key[3])
            else (narrow.ax, narrow.ay)
        )
        is_neck = (
            narrow.length <= th.neck_max_mm
            and nodes.pad_at(key[0], key[1], far[0], far[1]) is not None
        )
        if not is_neck:
            out.append(
                Finding(
                    "RQ-01",
                    _where(key),
                    f"width changes from {s1.width:g} to {s2.width:g} mm inside a run",
                )
            )
    return out


def rq02_angles(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    del policy
    out = []
    for s in board.segments:
        if s.length == 0:
            continue
        off = abs(((s.angle + ANGLE_STEP_DEG / 2) % ANGLE_STEP_DEG) - ANGLE_STEP_DEG / 2)
        if off > th.angle_tol_deg and s.length > th.jog_max_mm:
            out.append(
                Finding(
                    "RQ-02",
                    f"{s.net}@{s.ax:.3f},{s.ay:.3f}",
                    f"segment of {s.length:.2f} mm is {off:.1f} degrees off the 45 degree grid",
                )
            )
    return out


def rq03_acute_corners(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    del policy
    out = []
    for key, s1, s2 in Nodes(board, th).two_end_nodes():
        angle = _interior_angle(
            _direction_away(s1, key[2], key[3]), _direction_away(s2, key[2], key[3])
        )
        if angle < th.acute_min_deg - ACUTE_TOL_DEG:
            out.append(Finding("RQ-03", _where(key), f"corner of {angle:.1f} degrees"))
    return out


def rq04_fragmentation(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    del policy
    nodes = Nodes(board, th)
    out = []
    for key, s1, s2 in nodes.two_end_nodes():
        if abs(s1.width - s2.width) > WIDTH_EPS or nodes.touches(key):
            continue
        angle = _interior_angle(
            _direction_away(s1, key[2], key[3]), _direction_away(s2, key[2], key[3])
        )
        if angle > th.collinear_min_deg:
            out.append(
                Finding(
                    "RQ-04", _where(key), f"two collinear segments of {s1.width:g} mm could be one"
                )
            )
    return out


def _routed_length(board: Board) -> dict[str, float]:
    total: dict[str, float] = defaultdict(float)
    for s in board.segments:
        total[s.net] += s.length
    return total


def rq05_detour(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    skip = set(policy.rails) | set(policy.ground_nets)
    lengths = _routed_length(board)
    out = []
    for net, pads in sorted(board.pads_by_net().items()):
        if len(pads) != TWO_ENDS or net in skip:
            continue
        dist = math.hypot(pads[0].x - pads[1].x, pads[0].y - pads[1].y)
        if dist > th.detour_min_dist_mm and lengths.get(net, 0.0) / dist > th.detour_ratio:
            out.append(
                Finding(
                    "RQ-05",
                    net,
                    f"routed {lengths[net]:.1f} mm for pads {dist:.1f} mm apart "
                    f"(ratio {lengths[net] / dist:.2f})",
                )
            )
    return out


def rq06_diff_pair(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    lengths = _routed_length(board)
    padded = set(board.pads_by_net())
    out = []
    for pair in policy.diff_pairs:
        where = pair.where
        for n in (*pair.p, *pair.n):
            if n not in padded:  # a renamed net would count as 0 mm (plan 22 S1 item 3)
                out.append(Finding("RQ-06", where, f"{n}: not on the board"))
        skew = abs(
            sum(lengths.get(n, 0.0) for n in pair.p) - sum(lengths.get(n, 0.0) for n in pair.n)
        )
        if skew > th.skew_max_mm:
            out.append(
                Finding("RQ-06", where, f"length skew {skew:.2f} mm, at most {th.skew_max_mm:g} mm")
            )
        vias = [sum(1 for v in board.vias if v.net in leg) for leg in (pair.p, pair.n)]
        if vias[0] != vias[1]:
            out.append(Finding("RQ-06", where, f"via count {vias[0]} against {vias[1]}"))
        layers = [{s.layer for s in board.segments if s.net in leg} for leg in (pair.p, pair.n)]
        if layers[0] != layers[1]:
            out.append(
                Finding("RQ-06", where, f"layers {sorted(layers[0])} against {sorted(layers[1])}")
            )
    return out


def rq07_protection_distance(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    by_ref = {f.ref: f for f in board.footprints}
    by_net = board.pads_by_net()
    out = []
    for ref in policy.protection_refs:
        fp = by_ref.get(ref)
        if fp is None:
            out.append(Finding("RQ-07", ref, "listed part is not on the board"))
            continue
        worst: float | None = None
        for p in fp.pads:
            if not p.net or p.net in policy.ground_nets:
                continue
            conn = [q for q in by_net.get(p.net, []) if q.ref in policy.connectors]
            if conn:
                d = min(math.hypot(p.x - q.x, p.y - q.y) for q in conn)
                worst = d if worst is None else max(worst, d)
        if worst is not None and worst > th.protection_max_mm:
            out.append(
                Finding(
                    "RQ-07",
                    ref,
                    f"{worst:.1f} mm from the connector pad, at most {th.protection_max_mm:g} mm",
                )
            )
    return out


def _narrow_chains(board: Board, th: Thresholds) -> list[list[int]]:
    """Connected segments of one net and layer that are narrower than the preferred width."""
    narrow = {
        i for i, s in enumerate(board.segments) if s.width < th.preferred_track_mm - WIDTH_EPS
    }
    nodes = Nodes(board, th)
    seen: set[int] = set()
    chains = []
    for start in sorted(narrow):
        if start in seen:
            continue
        seen.add(start)
        chain, todo = [], [start]
        while todo:
            i = todo.pop()
            chain.append(i)
            s = board.segments[i]
            for x, y in ((s.ax, s.ay), (s.bx, s.by)):
                for j, _ in nodes.ends[(s.net, s.layer, *_pt(x, y))]:
                    if j in narrow and j not in seen:
                        seen.add(j)
                        todo.append(j)
        chains.append(sorted(chain))
    return chains


def rq08_preferred_width(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    del policy
    nodes = Nodes(board, th)
    out = []
    for chain in _narrow_chains(board, th):
        segs = [board.segments[i] for i in chain]
        length = sum(s.length for s in segs)
        at_pad = any(
            nodes.pad_at(s.net, s.layer, x, y) is not None
            for s in segs
            for x, y in ((s.ax, s.ay), (s.bx, s.by))
        )
        if length > th.preferred_neck_max_mm or not at_pad:
            s = segs[0]
            out.append(
                Finding(
                    "RQ-08",
                    f"{s.net}@{s.ax:.3f},{s.ay:.3f}",
                    f"{length:.1f} mm narrower than {th.preferred_track_mm:g} mm, "
                    f"a neck is at most {th.preferred_neck_max_mm:g} mm at a pad",
                )
            )
    return out


def _distance_to_segment(x: float, y: float, s: Segment) -> float:
    dx, dy = s.bx - s.ax, s.by - s.ay
    k = ((x - s.ax) * dx + (y - s.ay) * dy) / (dx * dx + dy * dy or 1.0)
    k = max(0.0, min(1.0, k))
    return math.hypot(x - s.ax - k * dx, y - s.ay - k * dy)


def rq09_pair_coupling(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    step = 0.2
    out = []
    for pair in policy.diff_pairs:
        partner = [s for s in board.segments if s.net in pair.n]
        total = coupled = 0.0
        for s in (s for s in board.segments if s.net in pair.p):
            n = max(1, int(s.length / step))
            for i in range(n):
                k = (i + 0.5) / n
                x, y = s.ax + k * (s.bx - s.ax), s.ay + k * (s.by - s.ay)
                gap = min(
                    (
                        _distance_to_segment(x, y, q) - (s.width + q.width) / 2
                        for q in partner
                        if q.layer == s.layer
                    ),
                    default=math.inf,
                )
                total += s.length / n
                if gap <= th.pair_gap_max_mm + WIDTH_EPS:
                    coupled += s.length / n
        if total and coupled / total < th.pair_coupled_min:
            out.append(
                Finding(
                    "RQ-09",
                    pair.where,
                    f"{100 * coupled / total:.0f} % of the pair is coupled (gap at most "
                    f"{th.pair_gap_max_mm:g} mm), at least {100 * th.pair_coupled_min:g} %",
                )
            )
    return out


CAP_VALUE_RE = re.compile(r"^\s*(\d+(?:\.\d+)?)\s*([pnu])", re.IGNORECASE)
CAP_UNIT_NF = {"p": 0.001, "n": 1.0, "u": 1000.0}
IC_REF_RE = re.compile(r"^[UD]\d+$")
CAP_REF_RE = re.compile(r"^C\d+$")


def rq10_decoupling(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    """Each IC supply pin has a capacitor in reach, and the nearest one is a small one.

    A capacitor without a readable value (for example "DNP spare") does not count.
    """
    grounds = set(policy.ground_nets)
    sources = {(s.ref, s.pin) for s in policy.rail_sources}
    caps: list[tuple[float, Pad]] = []
    for f in board.footprints:
        m = CAP_VALUE_RE.match(f.value)
        if CAP_REF_RE.match(f.ref) and m and any(p.net in grounds for p in f.pads):
            nf = float(m.group(1)) * CAP_UNIT_NF[m.group(2).lower()]
            caps.extend((nf, p) for p in f.pads if p.net not in grounds)
    out = []
    for f in board.footprints:
        if not IC_REF_RE.match(f.ref):
            continue
        supplies: dict[str, list[Pad]] = defaultdict(list)
        for p in f.pads:
            if p.net in policy.rails and (f.ref, p.num) not in sources:
                supplies[p.net].append(p)
        for net, pins in sorted(supplies.items()):
            near = sorted(
                (min(math.hypot(c.x - p.x, c.y - p.y) for p in pins), nf, c.ref)
                for nf, c in caps
                if c.net == net
            )
            near = [n for n in near if n[0] <= th.decoupling_max_mm]
            if not near:
                why = f"no capacitor within {th.decoupling_max_mm:g} mm"
            elif near[0][1] > th.small_cap_max_nf and any(
                n[1] <= th.small_cap_max_nf for n in near
            ):
                small = next(n for n in near if n[1] <= th.small_cap_max_nf)
                bulk, nearest = near[0][2], near[0][0]
                why = f"{bulk} ({nearest:.2f} mm) is nearer than {small[2]} ({small[0]:.2f} mm)"
            else:
                continue
            out.append(Finding("RQ-10", f"{f.ref}/{net}", why))
    return out


def rq11_flow_through(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    """A protection array (four pads or more) has each line on two of its pads."""
    del th
    out = []
    for f in board.footprints:
        if f.ref not in policy.protection_refs or len(f.pads) < 4:  # noqa: PLR2004
            continue
        nets = [p.net for p in f.pads]
        for p in f.pads:
            if (
                p.net
                and p.net not in policy.ground_nets
                and not p.net.startswith("unconnected-")
                and nets.count(p.net) < TWO_ENDS
            ):
                out.append(
                    Finding("RQ-11", f"{f.ref}.{p.num}", f"{p.net} does not pass through the part")
                )
    return out


def rq12_acute_forks(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    del policy
    out = []
    for key, ends in sorted(Nodes(board, th).ends.items()):
        if len(ends) <= TWO_ENDS:
            continue
        away = [_direction_away(board.segments[i], key[2], key[3]) for i, _ in ends]
        worst = min(_interior_angle(u, v) for i, u in enumerate(away) for v in away[i + 1 :])
        if worst < th.acute_min_deg - ACUTE_TOL_DEG:
            out.append(Finding("RQ-12", _where(key), f"tracks meet at {worst:.0f} degrees"))
    return out


Point = tuple[str, float, float]


def _track_graph(board: Board, net: str) -> dict[Point, list[tuple[Point, float]]]:
    graph: dict[Point, list[tuple[Point, float]]] = defaultdict(list)
    for s in board.segments:
        if s.net == net:
            a, b = (s.layer, *_pt(s.ax, s.ay)), (s.layer, *_pt(s.bx, s.by))
            graph[a].append((b, s.length))
            graph[b].append((a, s.length))
    for v in board.vias:
        if v.net == net:
            here = [k for k in graph if (k[1], k[2]) == _pt(v.x, v.y)]
            for a in here:
                graph[a].extend((b, 0.0) for b in here if b != a)
    return graph


def rq13_pad_detour(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    """Two pads that a track joins without a third pad in between are joined without a detour."""
    nodes = Nodes(board, th)
    out = []
    for net, pads in sorted(board.pads_by_net().items()):
        if len(pads) <= TWO_ENDS or net in policy.ground_nets:
            continue  # two-pad nets are RQ-05
        graph = _track_graph(board, net)
        at = {k: nodes.pad_at(net, k[0], k[1], k[2]) for k in graph}
        found: dict[tuple[str, str], tuple[float, float]] = {}
        for start in pads:
            best = {k: 0.0 for k, p in at.items() if p == start}
            heap = [(0.0, k) for k in best]
            while heap:
                d, k = heapq.heappop(heap)
                pad = at[k]
                if d > best[k]:
                    continue
                if pad is not None and pad != start:
                    a, b = sorted((f"{start.ref}.{start.num}", f"{pad.ref}.{pad.num}"))
                    direct = math.hypot(start.x - pad.x, start.y - pad.y)
                    if (a, b) not in found or d < found[(a, b)][0]:
                        found[(a, b)] = (d, direct)
                    continue
                for nxt, length in graph[k]:
                    if d + length < best.get(nxt, math.inf):
                        best[nxt] = d + length
                        heapq.heappush(heap, (d + length, nxt))
        for (a, b), (routed, direct) in sorted(found.items()):
            if direct > th.pad_detour_min_mm and routed / direct > th.detour_ratio:
                out.append(
                    Finding(
                        "RQ-13",
                        f"{net}:{a}-{b}",
                        f"routed {routed:.1f} mm for pads {direct:.1f} mm apart",
                    )
                )
    return out


BOTTOM_OK_PREFIXES = ("TP", "FID", "H")


def rq14_bottom_smd(board: Board, policy: Policy, th: Thresholds) -> list[Finding]:
    del policy, th
    return [
        Finding("RQ-14", f.ref, "surface-mount footprint on the bottom side")
        for f in board.footprints
        if f.layer == "B.Cu"
        and not f.ref.startswith(BOTTOM_OK_PREFIXES)
        and any(not p.through for p in f.pads)
    ]


RULES: dict[str, Callable[[Board, Policy, Thresholds], list[Finding]]] = {
    "RQ-01": rq01_width_continuity,
    "RQ-02": rq02_angles,
    "RQ-03": rq03_acute_corners,
    "RQ-04": rq04_fragmentation,
    "RQ-05": rq05_detour,
    "RQ-06": rq06_diff_pair,
    "RQ-07": rq07_protection_distance,
    "RQ-08": rq08_preferred_width,
    "RQ-09": rq09_pair_coupling,
    "RQ-10": rq10_decoupling,
    "RQ-11": rq11_flow_through,
    "RQ-12": rq12_acute_forks,
    "RQ-13": rq13_pad_detour,
    "RQ-14": rq14_bottom_smd,
}
