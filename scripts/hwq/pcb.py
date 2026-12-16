# SPDX-License-Identifier: Apache-2.0
"""Board reader for `.kicad_pcb` files (plan 12, S1): tracks, vias, footprints and pads as text.

Pad centre: footprint (x, y) plus (px cos t + py sin t, -px sin t + py cos t), t the footprint
rotation. The stored board has
no track end that misses a pad, a via or another track under this transform
(`tests/test_hwq_pcb.py`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from hwq.sexpr import UnsupportedConstructError, as_float, as_str, child, children, head, parse

# File versions with a test fixture. A newer or older version is refused until one is added.
TESTED_VERSIONS = (20260206,)
NET_FULL_LEN = 3


class UnsupportedVersionError(ValueError):
    """The file was written by a KiCad version older than the loader supports."""


def norm(net: str) -> str:
    """Net name without the leading `/` that KiCad adds for the root sheet."""
    return net[1:] if net.startswith("/") else net


@dataclass(frozen=True)
class Segment:
    net: str
    layer: str
    width: float
    ax: float
    ay: float
    bx: float
    by: float

    @property
    def length(self) -> float:
        return math.hypot(self.bx - self.ax, self.by - self.ay)

    @property
    def angle(self) -> float:
        """Direction in degrees, in [0, 180)."""
        return math.degrees(math.atan2(self.by - self.ay, self.bx - self.ax)) % 180.0


@dataclass(frozen=True)
class Via:
    net: str
    x: float
    y: float
    size: float
    drill: float


@dataclass(frozen=True)
class Pad:
    ref: str
    num: str
    net: str
    x: float
    y: float
    w: float
    h: float
    layers: tuple[str, ...]
    through: bool


@dataclass(frozen=True)
class Footprint:
    ref: str
    lib: str
    x: float
    y: float
    rot: float
    layer: str
    pads: list[Pad]
    value: str = ""


@dataclass(frozen=True)
class SilkText:
    """A free text on a silkscreen layer: board `gr_text`/`gr_text_box` or a footprint user text."""

    text: str
    layer: str
    x: float
    y: float
    owner_ref: str | None  # reference of the footprint that holds a user text; None for board texts


@dataclass(frozen=True)
class Board:
    path: Path
    version: int
    copper_layers: list[str]
    segments: list[Segment]
    vias: list[Via]
    footprints: list[Footprint]
    silk_texts: tuple[SilkText, ...] = ()

    def pads_by_net(self) -> dict[str, list[Pad]]:
        out: dict[str, list[Pad]] = {}
        for f in self.footprints:
            for p in f.pads:
                if p.net:
                    out.setdefault(p.net, []).append(p)
        return out


def _xy(node: list[Any] | None) -> tuple[float, float]:
    if node is None or len(node) < NET_FULL_LEN:
        return 0.0, 0.0
    return as_float(node[1]), as_float(node[2])


def _net_name(node: list[Any] | None, table: dict[str, str]) -> str:
    """KiCad 10 writes `(net "name")`; older files write `(net 12)` or `(net 12 "name")`."""
    if node is None or len(node) < 2:  # noqa: PLR2004
        return ""
    if len(node) >= NET_FULL_LEN:
        return norm(as_str(node[2]))
    raw = as_str(node[1])
    return norm(table.get(raw, raw))


def _reference(fp: list[Any]) -> str:
    for pr in children(fp, "property"):
        if as_str(pr[1]) == "Reference":
            return as_str(pr[2])
    for t in children(fp, "fp_text"):
        if len(t) > NET_FULL_LEN - 1 and as_str(t[1]) == "reference":
            return as_str(t[2])
    return ""


def _property(fp: list[Any], name: str) -> str:
    for pr in children(fp, "property"):
        if as_str(pr[1]) == name:
            return as_str(pr[2])
    return ""


def _expand_layers(layers: tuple[str, ...], copper: list[str]) -> tuple[str, ...]:
    """Replace the wildcards `*.Cu` (all copper layers) and `F&B.Cu` (outer layers)."""
    out: list[str] = []
    for lay in layers:
        if lay == "*.Cu":
            out.extend(copper)
        elif lay == "F&B.Cu":
            out.extend(c for c in ("F.Cu", "B.Cu") if c in copper)
        else:
            out.append(lay)
    return tuple(dict.fromkeys(out))


def _read_footprint(fp: list[Any], table: dict[str, str], copper: list[str]) -> Footprint:
    x, y = _xy(child(fp, "at"))
    at = child(fp, "at")
    rot = as_float(at[3]) if at and len(at) > NET_FULL_LEN else 0.0
    layer_node = child(fp, "layer")
    ref = _reference(fp)
    th = math.radians(rot)
    pads = []
    for p in children(fp, "pad"):
        px, py = _xy(child(p, "at"))
        size = child(p, "size")
        layers_node = child(p, "layers")
        layers = (
            _expand_layers(tuple(as_str(v) for v in layers_node[1:]), copper) if layers_node else ()
        )
        pads.append(
            Pad(
                ref=ref,
                num=as_str(p[1]),
                net=_net_name(child(p, "net"), table),
                x=x + px * math.cos(th) + py * math.sin(th),
                y=y - px * math.sin(th) + py * math.cos(th),
                w=as_float(size[1]) if size else 0.0,
                h=as_float(size[2]) if size and len(size) > 2 else 0.0,  # noqa: PLR2004
                layers=layers,
                through=as_str(p[2]) in ("thru_hole", "np_thru_hole"),
            )
        )
    return Footprint(
        ref=ref,
        lib=as_str(fp[1]) if len(fp) > 1 and not isinstance(fp[1], list) else "",
        x=x,
        y=y,
        rot=rot,
        layer=as_str(layer_node[1]) if layer_node else "F.Cu",
        pads=pads,
        value=_property(fp, "Value"),
    )


SILK_LAYERS = ("F.SilkS", "B.SilkS")


def _text_layer(node: list[Any]) -> str:
    lay = child(node, "layer")
    return as_str(lay[1]) if lay and len(lay) > 1 else ""


def _silk_texts(root: list[Any]) -> list[SilkText]:
    """Board texts and footprint user texts on the silkscreen layers (not the reference fields)."""
    out = []
    for kind in ("gr_text", "gr_text_box"):
        for n in children(root, kind):
            if _text_layer(n) in SILK_LAYERS:
                x, y = _xy(child(n, "at") or child(n, "start"))
                out.append(SilkText(as_str(n[1]), _text_layer(n), x, y, None))
    for fp in children(root, "footprint"):
        ref = _reference(fp)
        fx, fy = _xy(child(fp, "at"))
        for n in [*children(fp, "fp_text"), *children(fp, "fp_text_box")]:
            if head(n) == "fp_text" and (len(n) < 3 or as_str(n[1]) != "user"):  # noqa: PLR2004
                continue
            text = as_str(n[2]) if head(n) == "fp_text" else as_str(n[1])
            if _text_layer(n) in SILK_LAYERS:
                x, y = _xy(child(n, "at") or child(n, "start"))
                out.append(SilkText(text, _text_layer(n), fx + x, fy + y, ref))
    return out


def load(path: Path) -> Board:
    """Read a board file. Raises `UnsupportedVersionError` or `UnsupportedConstructError`."""
    root = parse(Path(path).read_text(encoding="utf-8"))
    ver = child(root, "version")
    version = int(as_str(ver[1])) if ver else 0
    if version not in TESTED_VERSIONS:
        raise UnsupportedVersionError(
            f"board version {version} is not one of the tested versions {TESTED_VERSIONS}"
        )
    if children(root, "arc"):
        raise UnsupportedConstructError(
            "the board has arc tracks; the track model reads straight segments only; refused"
        )
    table = {as_str(n[1]): as_str(n[2]) for n in children(root, "net") if len(n) >= NET_FULL_LEN}
    layers_node = child(root, "layers")
    copper = []
    if layers_node:
        for lay in layers_node[1:]:
            if isinstance(lay, list) and len(lay) > 1 and as_str(lay[1]).endswith(".Cu"):
                copper.append(as_str(lay[1]))
    segments = []
    for s in children(root, "segment"):
        (ax, ay), (bx, by) = _xy(child(s, "start")), _xy(child(s, "end"))
        wnode, lnode = child(s, "width"), child(s, "layer")
        segments.append(
            Segment(
                net=_net_name(child(s, "net"), table),
                layer=as_str(lnode[1]) if lnode else "",
                width=as_float(wnode[1]) if wnode else 0.0,
                ax=ax,
                ay=ay,
                bx=bx,
                by=by,
            )
        )
    vias = []
    for v in children(root, "via"):
        x, y = _xy(child(v, "at"))
        sz, dr = child(v, "size"), child(v, "drill")
        vias.append(
            Via(
                net=_net_name(child(v, "net"), table),
                x=x,
                y=y,
                size=as_float(sz[1]) if sz else 0.0,
                drill=as_float(dr[1]) if dr else 0.0,
            )
        )
    footprints = [
        _read_footprint(f, table, copper)
        for f in children(root, "footprint")
        if head(f) == "footprint"
    ]
    return Board(Path(path), version, copper, segments, vias, footprints, tuple(_silk_texts(root)))
