# SPDX-License-Identifier: Apache-2.0
"""Routing quality rules RQ-01 to RQ-07 (plan 12, S3).

Numbers: `thresholds.py`. Rule text: `docs/standards/hw-quality-rules.md`.
A node is a point (rounded to 0.001 mm) where same-net, same-layer segment ends meet. A run is a
chain of segments joined at nodes that have exactly two segment ends and no pad or via.
"""

from __future__ import annotations

import math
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


RULES: dict[str, Callable[[Board, Policy, Thresholds], list[Finding]]] = {
    "RQ-01": rq01_width_continuity,
    "RQ-02": rq02_angles,
    "RQ-03": rq03_acute_corners,
    "RQ-04": rq04_fragmentation,
    "RQ-05": rq05_detour,
    "RQ-06": rq06_diff_pair,
    "RQ-07": rq07_protection_distance,
}
