# SPDX-License-Identifier: Apache-2.0
"""Schematic reader and net model for `.kicad_sch` files (plan 12, S1).

Pin position: the library pin (px, py) has y up; `mirror x` negates py, `mirror y` negates px; the
result is rotated by the symbol rotation (counter-clockwise, degrees) and placed at
(X + rx, Y - ry). The net model reproduces the KiCad netlist of the stored schematic (78 of 78
node sets); `scripts/tests/test_hwq_sch.py` keeps that comparison.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from hwq.sexpr import (
    UnsupportedConstructError,
    as_float,
    as_str,
    child,
    children,
    has_flag,
    head,
    parse,
)

# File versions with a test fixture. A newer or older version is refused until one is added.
TESTED_VERSIONS = (20231120,)
# Top-level elements the net model reads or may ignore. `sheet`, `bus`, `bus_entry`,
# `hierarchical_label`, `netclass_flag` and `directive_label` can join nets and are refused.
MODELLED_TOP = frozenset({
    "version", "generator", "generator_version", "uuid", "paper", "title_block", "lib_symbols",
    "symbol", "wire", "label", "global_label", "text", "rectangle", "junction", "no_connect",
    "sheet_instances", "symbol_instances", "embedded_fonts", "polyline", "text_box", "circle",
    "arc", "image", "bezier",
})  # fmt: skip
ORTHOGONAL = 180.0
ON_WIRE_TOL = 0.011
KEY_SCALE = 100.0
DEFAULT_FONT = 1.27
XY_LEN = 3


class UnsupportedVersionError(ValueError):
    """The file was written by a KiCad version older than the loader supports."""


@dataclass(frozen=True)
class Box:
    x0: float
    y0: float
    x1: float
    y1: float

    def contains(self, x: float, y: float, shrink: float = 0.0) -> bool:
        return self.x0 + shrink < x < self.x1 - shrink and self.y0 + shrink < y < self.y1 - shrink

    def overlaps(self, other: Box, shrink: float = 0.0) -> bool:
        return (
            self.x0 + shrink < other.x1 - shrink
            and other.x0 + shrink < self.x1 - shrink
            and self.y0 + shrink < other.y1 - shrink
            and other.y0 + shrink < self.y1 - shrink
        )


@dataclass(frozen=True)
class Pin:
    num: str
    name: str
    etype: str
    x: float
    y: float


@dataclass(frozen=True)
class Field:
    name: str
    value: str
    x: float
    y: float
    size: float
    hidden: bool
    justify: str
    angle: float


@dataclass(frozen=True)
class Symbol:
    ref: str
    lib_id: str
    value: str
    fields: dict[str, Field]
    x: float
    y: float
    rot: float
    mirror: str | None
    unit: int
    dnp: bool
    pins: list[Pin]
    body: Box | None
    is_power: bool
    is_flag: bool
    in_bom: bool = True  # False for `(in_bom no)` (SQ-19, plan 22 S1)


@dataclass(frozen=True)
class Wire:
    ax: float
    ay: float
    bx: float
    by: float


@dataclass(frozen=True)
class Label:
    text: str
    x: float
    y: float
    size: float
    kind: str
    rot: float


@dataclass(frozen=True)
class Note:
    text: str
    x: float
    y: float
    size: float
    rot: float


@dataclass(frozen=True)
class Schematic:
    path: Path
    version: int
    symbols: list[Symbol]
    wires: list[Wire]
    labels: list[Label]
    notes: list[Note]
    frames: list[Box]
    junctions: list[tuple[float, float]]


@dataclass
class _LibPin:
    unit: int
    style: int
    etype: str
    x: float
    y: float
    num: str
    name: str


@dataclass
class _LibSymbol:
    is_power: bool
    pins: list[_LibPin] = field(default_factory=list)
    boxes: dict[int, list[tuple[float, float, float, float]]] = field(default_factory=dict)


def _xy(node: list[Any] | None, default: tuple[float, float] = (0.0, 0.0)) -> tuple[float, float]:
    if node is None or len(node) < XY_LEN:
        return default
    return as_float(node[1]), as_float(node[2])


def _graphic_points(g: list[Any]) -> list[tuple[float, float]]:
    kind = head(g)
    pts: list[tuple[float, float]] = []
    if kind == "rectangle":
        pts = [_xy(child(g, "start")), _xy(child(g, "end"))]
    elif kind == "polyline":
        pts_node = child(g, "pts")
        pts = [_xy(p) for p in children(pts_node, "xy")] if pts_node else []
    elif kind == "circle":
        cx, cy = _xy(child(g, "center"))
        radius_node = child(g, "radius")
        r = as_float(radius_node[1]) if radius_node else 0.0
        pts = [(cx - r, cy - r), (cx + r, cy + r)]
    elif kind == "arc":
        pts = [_xy(child(g, k)) for k in ("start", "mid", "end")]
    return pts


def _read_lib(lib_symbols: list[Any] | None) -> dict[str, _LibSymbol]:
    libs: dict[str, _LibSymbol] = {}
    if lib_symbols is None:
        return libs
    for s in children(lib_symbols, "symbol"):
        lib = _LibSymbol(is_power=child(s, "power") is not None)
        for sub in children(s, "symbol"):
            parts = as_str(sub[1]).rsplit("_", 2)
            unit, style = int(parts[1]), int(parts[2])
            for p in children(sub, "pin"):
                at = child(p, "at")
                num_node, name_node = child(p, "number"), child(p, "name")
                lib.pins.append(
                    _LibPin(
                        unit=unit,
                        style=style,
                        etype=as_str(p[1]),
                        x=_xy(at)[0],
                        y=_xy(at)[1],
                        num=as_str(num_node[1]) if num_node else "",
                        name=as_str(name_node[1]) if name_node else "",
                    )
                )
            for g in sub[1:]:
                if isinstance(g, list):
                    pts = _graphic_points(g)
                    if pts:
                        xs, ys = [q[0] for q in pts], [q[1] for q in pts]
                        lib.boxes.setdefault(unit, []).append((min(xs), min(ys), max(xs), max(ys)))
        libs[as_str(s[1])] = lib
    return libs


def _transform(px: float, py: float, rot: float, mirror: str | None) -> tuple[float, float]:
    """Library-local point (y up) to a (dx, dy) sheet offset (y down), before adding the origin."""
    if mirror == "x":
        py = -py
    elif mirror == "y":
        px = -px
    th = math.radians(rot)
    rx = px * math.cos(th) - py * math.sin(th)
    ry = px * math.sin(th) + py * math.cos(th)
    return rx, -ry


def _angle(at: list[Any] | None) -> float:
    return as_float(at[3]) if at and len(at) > XY_LEN else 0.0


def _font_size(effects: list[Any] | None) -> float:
    if effects is None:
        return DEFAULT_FONT
    font = child(effects, "font")
    size = child(font, "size") if font else None
    return as_float(size[1]) if size and len(size) > 1 else DEFAULT_FONT


def _justify(effects: list[Any] | None) -> str:
    jn = child(effects, "justify") if effects else None
    if jn is None:
        return ""
    return " ".join(str(a) for a in jn[1:])


def _read_fields(sym: list[Any]) -> dict[str, Field]:
    fields: dict[str, Field] = {}
    for pr in children(sym, "property"):
        eff = child(pr, "effects")
        x, y = _xy(child(pr, "at"))
        at_node = child(pr, "at")
        name = as_str(pr[1])
        fields[name] = Field(
            name=name,
            value=as_str(pr[2]) if len(pr) > 2 else "",  # noqa: PLR2004
            x=x,
            y=y,
            size=_font_size(eff),
            hidden=bool((eff and has_flag(eff, "hide")) or has_flag(pr, "hide")),
            justify=_justify(eff),
            angle=_angle(at_node),
        )
    return fields


def _build_symbol(s: list[Any], libs: dict[str, _LibSymbol]) -> Symbol:
    lib_node = child(s, "lib_id")
    lib_id = as_str(lib_node[1]) if lib_node else ""
    lib = libs.get(lib_id, _LibSymbol(is_power=False))
    at = child(s, "at")
    x, y = _xy(at)
    rot = as_float(at[3]) if at and len(at) > XY_LEN else 0.0
    mirror_node = child(s, "mirror")
    mirror = as_str(mirror_node[1]) if mirror_node and len(mirror_node) > 1 else None
    if mirror is not None and (rot % ORTHOGONAL) != 0:
        # The order of mirror and rotation is not checked against KiCad (no stored sheet has a
        # mirrored symbol). For 0 and 180 degrees the order does not matter; for 90 and 270 it does.
        raise UnsupportedConstructError(
            f"symbol at ({x}, {y}) is mirrored and rotated {rot:g} degrees; the pin transform "
            "for that case is not validated against KiCad; refused (plan 12, S6)"
        )
    unit_node = child(s, "unit")
    unit = int(as_str(unit_node[1])) if unit_node else 1
    dnp_node = child(s, "dnp")
    bom_node = child(s, "in_bom")
    fields = _read_fields(s)
    pins: list[Pin] = []
    for p in lib.pins:
        if p.unit not in (0, unit) or p.style not in (0, 1):
            continue
        dx, dy = _transform(p.x, p.y, rot, mirror)
        pins.append(
            Pin(num=p.num, name=p.name, etype=p.etype, x=round(x + dx, 3), y=round(y + dy, 3))
        )
    body: Box | None = None
    raw = [b for u in (0, unit) for b in lib.boxes.get(u, [])]
    if raw:
        corners = [
            (x + dx, y + dy)
            for bx, by in (
                (min(b[0] for b in raw), min(b[1] for b in raw)),
                (max(b[2] for b in raw), min(b[1] for b in raw)),
                (min(b[0] for b in raw), max(b[3] for b in raw)),
                (max(b[2] for b in raw), max(b[3] for b in raw)),
            )
            for dx, dy in [_transform(bx, by, rot, mirror)]
        ]
        body = Box(
            min(c[0] for c in corners),
            min(c[1] for c in corners),
            max(c[0] for c in corners),
            max(c[1] for c in corners),
        )
    ref = fields["Reference"].value if "Reference" in fields else ""
    value = fields["Value"].value if "Value" in fields else ""
    return Symbol(
        ref=ref,
        lib_id=lib_id,
        value=value,
        fields=fields,
        x=x,
        y=y,
        rot=rot,
        mirror=mirror,
        unit=unit,
        dnp=bool(dnp_node and len(dnp_node) > 1 and dnp_node[1] == "yes"),
        pins=pins,
        body=body,
        is_power=lib.is_power,
        is_flag=lib_id.endswith("PWR_FLAG"),
        in_bom=not (bom_node is not None and len(bom_node) > 1 and as_str(bom_node[1]) == "no"),
    )


def load(path: Path) -> Schematic:
    """Read a schematic. Raises `UnsupportedVersionError` or `UnsupportedConstructError`."""
    root = parse(Path(path).read_text(encoding="utf-8"))
    ver_node = child(root, "version")
    version = int(as_str(ver_node[1])) if ver_node else 0
    if version not in TESTED_VERSIONS:
        raise UnsupportedVersionError(
            f"schematic version {version} is not one of the tested versions {TESTED_VERSIONS}"
        )
    for node in root[1:]:
        kind = head(node)
        if kind is not None and kind not in MODELLED_TOP:
            raise UnsupportedConstructError(
                f"schematic element {kind!r} is not read by the net model; refused (no guess)"
            )
    libs = _read_lib(child(root, "lib_symbols"))
    symbols = [_build_symbol(s, libs) for s in children(root, "symbol")]
    wires = []
    for w in children(root, "wire"):
        pts = child(w, "pts")
        xy = children(pts, "xy") if pts else []
        if len(xy) == 2:  # noqa: PLR2004
            (ax, ay), (bx, by) = _xy(xy[0]), _xy(xy[1])
            wires.append(Wire(ax, ay, bx, by))
    labels = []
    for kind in ("label", "global_label", "hierarchical_label"):
        for lab in children(root, kind):
            x, y = _xy(child(lab, "at"))
            labels.append(
                Label(
                    as_str(lab[1]),
                    x,
                    y,
                    _font_size(child(lab, "effects")),
                    kind,
                    _angle(child(lab, "at")),
                )
            )
    notes = []
    for t in children(root, "text"):
        x, y = _xy(child(t, "at"))
        notes.append(
            Note(as_str(t[1]), x, y, _font_size(child(t, "effects")), _angle(child(t, "at")))
        )
    frames = []
    for r in children(root, "rectangle"):
        (x0, y0), (x1, y1) = _xy(child(r, "start")), _xy(child(r, "end"))
        frames.append(Box(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)))
    junctions = [_xy(child(j, "at")) for j in children(root, "junction")]
    return Schematic(
        path=Path(path),
        version=version,
        symbols=symbols,
        wires=wires,
        labels=labels,
        notes=notes,
        frames=frames,
        junctions=junctions,
    )


@dataclass(frozen=True)
class Member:
    ref: str
    pin: str
    etype: str
    symbol: Symbol


class _UnionFind:
    def __init__(self) -> None:
        self.parent: dict[Any, Any] = {}

    def find(self, a: Any) -> Any:
        self.parent.setdefault(a, a)
        root = a
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[a] != root:
            self.parent[a], a = root, self.parent[a]
        return root

    def union(self, a: Any, b: Any) -> None:
        self.parent[self.find(a)] = self.find(b)


def _key(x: float, y: float) -> tuple[int, int]:
    return round(x * KEY_SCALE), round(y * KEY_SCALE)


def on_segment(px: float, py: float, w: Wire, tol: float = ON_WIRE_TOL) -> bool:
    """True when the point lies on the segment (ends included) within `tol` mm."""
    dx, dy = w.bx - w.ax, w.by - w.ay
    length2 = dx * dx + dy * dy
    if length2 == 0:
        return math.hypot(px - w.ax, py - w.ay) <= tol
    t = ((px - w.ax) * dx + (py - w.ay) * dy) / length2
    if t < 0 or t > 1:
        return False
    return math.hypot(px - (w.ax + t * dx), py - (w.ay + t * dy)) <= tol


def _join_wires(sch: Schematic, uf: _UnionFind) -> None:
    """Union wire ends with each other and with each pin, label and junction on a wire."""
    points: set[tuple[int, int]] = set()
    for s in sch.symbols:
        for p in s.pins:
            points.add(_key(p.x, p.y))
    for lab in sch.labels:
        points.add(_key(lab.x, lab.y))
    for jx, jy in sch.junctions:
        points.add(_key(jx, jy))
    for i, w in enumerate(sch.wires):
        uf.union(("w", i), ("p", _key(w.ax, w.ay)))
        uf.union(("w", i), ("p", _key(w.bx, w.by)))
        points.add(_key(w.ax, w.ay))
        points.add(_key(w.bx, w.by))
    for kx, ky in points:
        px, py = kx / KEY_SCALE, ky / KEY_SCALE
        for i, w in enumerate(sch.wires):
            if on_segment(px, py, w):
                uf.union(("w", i), ("p", (kx, ky)))


def _join_names(sch: Schematic, uf: _UnionFind) -> None:
    """Union all labels of one text and all power symbols of one value (a PWR_FLAG has no name)."""
    names: dict[str, list[tuple[int, int]]] = {}
    for lab in sch.labels:
        names.setdefault(lab.text, []).append(_key(lab.x, lab.y))
    for s in sch.symbols:
        if s.is_power and not s.is_flag:
            for p in s.pins:
                names.setdefault(s.value, []).append(_key(p.x, p.y))
    for pts in names.values():
        for other in pts[1:]:
            uf.union(("p", pts[0]), ("p", other))


class Nets:
    """Nets of one sheet. Power symbols and flags give names; they are not members."""

    def __init__(self, sch: Schematic) -> None:
        uf = _UnionFind()
        _join_wires(sch, uf)
        _join_names(sch, uf)
        self._uf = uf
        self._ids: dict[Any, int] = {}
        self._members: dict[int, list[Member]] = {}
        self._names: dict[int, str] = {}
        for s in sch.symbols:
            if s.is_power:
                continue
            for p in s.pins:
                nid = self._id(_key(p.x, p.y))
                self._members.setdefault(nid, []).append(Member(s.ref, p.num, p.etype, s))
        for s in sch.symbols:  # power symbol names win over labels
            if s.is_power and not s.is_flag:
                for p in s.pins:
                    self._names.setdefault(self._id(_key(p.x, p.y)), s.value)
        for lab in sch.labels:
            self._names.setdefault(self._id(_key(lab.x, lab.y)), lab.text)
        self._pin_net = {(m.ref, m.pin): nid for nid, ms in self._members.items() for m in ms}

    def _id(self, key: tuple[int, int]) -> int:
        root = self._uf.find(("p", key))
        return self._ids.setdefault(root, len(self._ids))

    def nets(self) -> list[int]:
        return sorted(self._members)

    def members(self, net: int) -> list[Member]:
        return self._members.get(net, [])

    def name_of(self, net: int) -> str | None:
        return self._names.get(net)

    def net_of(self, ref: str, pin: str) -> int | None:
        return self._pin_net.get((ref, pin))

    def net_at(self, x: float, y: float) -> int | None:
        """Net id at a sheet point (pin end, label or wire point), or None if nothing connects."""
        root = self._uf.find(("p", _key(x, y)))
        return self._ids.get(root)

    def node_sets(self) -> list[frozenset[tuple[str, str]]]:
        return [frozenset((m.ref, m.pin) for m in ms) for ms in self._members.values()]
