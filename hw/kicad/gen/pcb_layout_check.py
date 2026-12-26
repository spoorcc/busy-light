# SPDX-License-Identifier: Apache-2.0
"""Placement rules measured on a placed or routed board (plan 08 sections 4.2 and 4.3; RV-016 rows 11 and 12; ADR-0016,
HW-003, HW-016, HW-017).

The placer keeps its best seed when no seed meets the rules (`pcb_place.place`), so a rule miss could reach a stored board
without a message (the first stored board: 5 of 15 `layout_rules()` and all 4 `input_path_rules()` missed). This check measures the rules on
the board file itself. A part position is the centre of the placer's part extent (`pcb_full.pad_extent_mm` with
`MARGIN_EXT`), the same point the placer moves. A partner written "J1:VBUS" is the nearest pad centre of J1 on net VBUS.

Copper checks (plan 11 S3, C2 and C7; HW-009 amendment criterion 3; every board, the document gets `copper` and
`copper_failed`): `strip` (no +3V3 copper closer than 3.0 mm, edge of copper to the antenna strip, any layer) and `vias` (at least
2 +5V vias on the main In2 +5V fill, reached from the output pad of U7 over F.Cu +5V tracks alone; on a two-layer board there is no +5V plane and the row says
`not_applicable: no +5V plane`, outside `missing` and `copper_failed`). A missing item gives `met: null`, counts in
`missing` and makes the exit code 2. The document names the board: `board`, `board_sha256`, `revision` (criterion 4; plan 20).

Usage: python3 pcb_layout_check.py <board.kicad_pcb> [--json <out>]
Exit: 0 every rule and copper check met, 1 a rule missed or a copper check failed, 2 usage error or a rule part (or a copper
item) missing from the board.
"""
import hashlib
import json
import math
import os
import sys

import pcbnew

import pcb_full
from part_pins import U7_OUT


def part_centre(fp):
    """Centre (mm) of the part extent that the placer positions (pcb_full.centre_at)."""
    x0, y0, x1, y1 = pcb_full.pad_extent_mm(fp, pcb_full.MARGIN_EXT)
    return (x0 + x1) / 2.0, (y0 + y1) / 2.0


def partner_point(fps, spec, near):
    """Point (mm) of a rule partner: a part centre, or for "REF:NET" the pad centre of REF on NET nearest to `near`."""
    if ":" not in spec:
        return part_centre(fps[spec])
    ref, net = spec.split(":", 1)
    pads = [p for p in fps[ref].Pads() if p.GetNetname() == net]
    if not pads:
        raise KeyError(spec)
    pts = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)) for p in pads]
    return min(pts, key=lambda q: math.dist(q, near))


def measure(board, rules):
    """One dict per rule: part, partner, limit_mm, distance_mm (None if a part is missing), met (None if missing)."""
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    out = []
    for a, b, lim in rules:
        row = {"part": a, "partner": b, "limit_mm": lim, "distance_mm": None, "met": None}
        if a in fps and b.split(":", 1)[0] in fps:
            try:
                ca = part_centre(fps[a])
                d = math.dist(ca, partner_point(fps, b, ca))
            except KeyError:
                d = None
            if d is not None:
                row["distance_mm"] = round(d, 2)
                row["met"] = d <= lim
        out.append(row)
    return out


def all_rules():
    """Layout and input-path rules of the board."""
    return tuple(pcb_full.layout_rules()) + tuple(pcb_full.input_path_rules())


def stored_all_rules():
    """The rules of the stored board until S5 (it still has U6, TVS3 and TVS4; plan 22 S2b)."""
    return tuple(pcb_full.layout_rules()) + tuple(pcb_full.stored_input_path_rules())


def rules_for(board):
    """The rule set that fits the parts on `board`: the ESD array U16 (ADR-0035) takes `all_rules()`, a board with the old
    U6, TVS3 and TVS4 takes `stored_all_rules()`. Staging until S5 stores a board with U16; then this function goes."""
    has_array = any(fp.GetReference() == "U16" for fp in board.GetFootprints())
    return all_rules() if has_array else stored_all_rules()


# ------------------------------------------------------------------------------------------------ copper checks
STRIP_NET = "+3V3"
STRIP_LIMIT_MM = 3.0
VIA_MIN = 2
_EPS = 1e-4        # mm: coordinates are integer nm, so an edge at exactly the limit must pass


def rect_gap(a, b):
    """Gap (mm) between two axis-aligned rectangles (x0, y0, x1, y1); 0 when they touch or overlap."""
    dx = max(a[0] - b[2], b[0] - a[2], 0.0)
    dy = max(a[1] - b[3], b[1] - a[3], 0.0)
    return math.hypot(dx, dy)


def _pt_seg_dist(p, a, b):
    ax, ay, bx, by = a[0], a[1], b[0], b[1]
    dx, dy = bx - ax, by - ay
    n = dx * dx + dy * dy
    t = 0.0 if n == 0 else max(0.0, min(1.0, ((p[0] - ax) * dx + (p[1] - ay) * dy) / n))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def _seg_cross(p1, p2, p3, p4):
    def o(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    d1, d2, d3, d4 = o(p3, p4, p1), o(p3, p4, p2), o(p1, p2, p3), o(p1, p2, p4)
    return d1 * d2 < 0 and d3 * d4 < 0


def seg_rect_gap(a, b, rect):
    """Gap (mm) from the segment a-b (centre line) to the rectangle; 0 when it touches, starts in or crosses it."""
    x0, y0, x1, y1 = rect
    inside = lambda p: x0 <= p[0] <= x1 and y0 <= p[1] <= y1       # noqa: E731
    if inside(a) or inside(b):
        return 0.0
    corners = ((x0, y0), (x1, y0), (x1, y1), (x0, y1))
    for i in range(4):
        if _seg_cross(a, b, corners[i], corners[(i + 1) % 4]):
            return 0.0
    return min([_pt_seg_dist(c, a, b) for c in corners]
               + [rect_gap((p[0], p[1], p[0], p[1]), rect) for p in (a, b)])


def strip_rect():
    """Antenna strip of the active profile in the board frame (x0, y0, x1, y1) mm (x = CX + mx, y = CY - my)."""
    ax0, ay0, ax1, ay1 = pcb_full.MO.antenna_strip()
    return (pcb_full.CX + ax0, pcb_full.CY - ay1, pcb_full.CX + ax1, pcb_full.CY - ay0)


def _mm(v):
    return pcbnew.ToMM(v)


def _box_mm(b):
    return (_mm(b.GetX()), _mm(b.GetY()), _mm(b.GetX() + b.GetWidth()), _mm(b.GetY() + b.GetHeight()))


def _is_via(t):
    return t.GetClass() == "PCB_VIA"


def _via_dia(v):
    try:
        return _mm(v.GetWidth(pcbnew.F_Cu))
    except TypeError:
        return _mm(v.GetWidth())


def strip_check(board, net=STRIP_NET, limit=STRIP_LIMIT_MM):
    """Row of check `strip`: the smallest gap (mm) from any `net` copper edge on any layer to the antenna strip."""
    strip = strip_rect()
    gaps = []
    for t in board.GetTracks():
        if t.GetNetname() != net:
            continue
        if _is_via(t):
            c = (_mm(t.GetPosition().x), _mm(t.GetPosition().y))
            gaps.append(rect_gap((c[0], c[1], c[0], c[1]), strip) - _via_dia(t) / 2.0)
        else:
            pts = [(_mm(t.GetStart().x), _mm(t.GetStart().y))]
            if t.GetClass() == "PCB_ARC":
                pts.append((_mm(t.GetMid().x), _mm(t.GetMid().y)))
            pts.append((_mm(t.GetEnd().x), _mm(t.GetEnd().y)))
            w = _mm(t.GetWidth()) / 2.0
            gaps += [seg_rect_gap(pts[i], pts[i + 1], strip) - w for i in range(len(pts) - 1)]
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() == net:
                gaps.append(rect_gap(_box_mm(pad.GetBoundingBox()), strip))
    for z in board.Zones():
        if z.GetNetname() != net:
            continue
        ol = z.Outline()
        for k in range(ol.OutlineCount()):
            ch = ol.Outline(k)
            pts = [(_mm(ch.CPoint(i).x), _mm(ch.CPoint(i).y)) for i in range(ch.PointCount())]
            edges = [seg_rect_gap(pts[i], pts[(i + 1) % len(pts)], strip) for i in range(len(pts))]
            cx, cy = (strip[0] + strip[2]) / 2.0, (strip[1] + strip[3]) / 2.0
            gaps.append(0.0 if ch.PointInside(pcbnew.VECTOR2I(pcbnew.FromMM(cx), pcbnew.FromMM(cy))) else min(edges))
    if not gaps:
        return {"name": "strip", "limit": limit, "measured": None, "met": None}
    g = min(gaps)
    return {"name": "strip", "limit": limit, "measured": round(max(g, 0.0), 2), "met": g >= limit - _EPS}


def _snap(p):
    return (round(_mm(p.x) * 1000.0), round(_mm(p.y) * 1000.0))


def _main_fill(board, net):
    """(SHAPE_LINE_CHAIN outline, its holes) of the largest filled `net` polygon on In2, or None."""
    best, best_area = None, -1.0
    for z in board.Zones():
        if z.GetNetname() != net or not z.IsOnLayer(pcbnew.In2_Cu):
            continue
        fp = z.GetFilledPolysList(pcbnew.In2_Cu)
        for i in range(fp.OutlineCount()):
            ch = fp.Outline(i)
            area = abs(ch.Area())
            if area > best_area:
                best, best_area = (ch, [fp.Hole(i, j) for j in range(fp.HoleCount(i))]), area
    return best


def via_check(board, ref="U7", pad_num=U7_OUT, limit=VIA_MIN):
    """Row of check `vias`: +5V vias on the main In2 fill reached from the pad over F.Cu tracks of its net alone, without
    crossing another pad."""
    row = {"name": "vias", "limit": limit, "measured": None, "met": None}
    if board.GetCopperLayerCount() < 4:                       # plan 22 S3 item 8: HW-018 (3) needs the In2 +5V plane
        row["not_applicable"] = "no +5V plane"
        return row
    fps = {f.GetReference(): f for f in board.GetFootprints()}
    start = next((p for p in fps[ref].Pads() if p.GetNumber() == pad_num), None) if ref in fps else None
    if start is None or not start.GetNetname():
        return row
    net = start.GetNetname()
    fill = _main_fill(board, net)
    if fill is None:
        return row
    sbox = _box_mm(start.GetBoundingBox())
    others = [_box_mm(p.GetBoundingBox()) for f in board.GetFootprints() for p in f.Pads() if p is not start and
              not (f.GetReference() == ref and p.GetNumber() == pad_num)]
    inside = lambda b, q: b[0] - 1e-6 <= q[0] <= b[2] + 1e-6 and b[1] - 1e-6 <= q[1] <= b[3] + 1e-6   # noqa: E731
    tracks = [t for t in board.GetTracks() if not _is_via(t) and t.GetNetname() == net and t.GetLayer() == pcbnew.F_Cu]
    ends = {}
    for t in tracks:
        ends.setdefault(_snap(t.GetStart()), []).append(t)
        ends.setdefault(_snap(t.GetEnd()), []).append(t)
    xy = lambda k: (k[0] / 1000.0, k[1] / 1000.0)                                                  # noqa: E731
    reached = {k for k in ends if inside(sbox, xy(k))}
    todo = list(reached)
    while todo:
        k = todo.pop()
        for t in ends[k]:
            for q in (_snap(t.GetStart()), _snap(t.GetEnd())):
                if q in reached or any(inside(o, xy(q)) for o in others):
                    continue
                reached.add(q)
                todo.append(q)
    count = set()
    chain, holes = fill
    for v in board.GetTracks():
        if not _is_via(v) or v.GetNetname() != net:
            continue
        k = _snap(v.GetPosition())
        if k not in reached and not inside(sbox, xy(k)):
            continue
        if chain.PointInside(v.GetPosition()) and not any(h.PointInside(v.GetPosition()) for h in holes):
            count.add(k)
    row["measured"] = len(count)
    row["met"] = len(count) >= limit
    return row


def copper_checks(board):
    """The two copper checks of the board (HW-009 amendment criterion 3), in a fixed order: `strip`, `vias`."""
    return [strip_check(board), via_check(board)]


def revision():
    """`git describe --always --dirty` of the repository, or "unknown" when git fails (the CI hardware job runs as root
    on a checkout git may refuse)."""
    import subprocess  # noqa: PLC0415
    try:
        return subprocess.run(["git", "describe", "--always", "--dirty"], capture_output=True, text=True, check=True,
                              cwd=os.path.dirname(os.path.abspath(__file__))).stdout.strip() or "unknown"
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def board_identity(board_path):
    """`board` (path relative to the repository, else as given), `board_sha256` and `revision` of the board file (HW-009
    amendment criterion 4: the report names the board, so that a result cannot be read for another revision; plan 20, owner
    decision D22). All three are None when `board_path` is None (an in-memory board of a unit test)."""
    if board_path is None:
        return {"board": None, "board_sha256": None, "revision": None}
    path = os.path.abspath(board_path)
    root = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
    rel = os.path.relpath(path, root) if path.startswith(root + os.sep) else board_path
    with open(path, "rb") as fh:
        sha = hashlib.sha256(fh.read()).hexdigest()
    return {"board": rel, "board_sha256": sha, "revision": revision()}


def build_document(board, rules, board_path=None):
    """(document, exit code) of one board. The copper checks run on every board (`copper`, `copper_failed`); a missing copper
    item counts in `missing`, so a missing item is exit 2 and a failed check is exit 1. `board`, `board_sha256` and `revision`
    name the board (`board_identity`)."""
    rows = measure(board, rules)
    missing = [r for r in rows if r["met"] is None]
    missed = [r for r in rows if r["met"] is False]
    doc = {**board_identity(board_path), "rules": rows, "missed": len(missed), "missing": len(missing)}
    copper = copper_checks(board)
    failed = sum(1 for r in copper if r["met"] is False)
    doc["missing"] += sum(1 for r in copper if r["met"] is None and "not_applicable" not in r)     # not applicable is not missing
    doc["copper"] = copper
    doc["copper_failed"] = failed
    doc["not_applicable"] = [{"name": r["name"], "reason": r["not_applicable"]} for r in copper if "not_applicable" in r]
    return doc, (2 if doc["missing"] else (1 if doc["missed"] or failed else 0))


def main(argv):
    if len(argv) not in (1, 3) or (len(argv) == 3 and argv[1] != "--json"):
        print(__doc__, file=sys.stderr)
        return 2
    board = pcbnew.LoadBoard(argv[0])
    doc, code = build_document(board, rules_for(board), argv[0])
    missed = [r for r in doc["rules"] if r["met"] is False]
    text = json.dumps(doc, indent=1)
    print(text)
    if len(argv) == 3:
        with open(argv[2], "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
    for r in missed:
        print("MISSED %s to %s: %.2f mm (rule %.1f mm)" % (r["part"], r["partner"], r["distance_mm"], r["limit_mm"]),
              file=sys.stderr)
    for r in doc.get("not_applicable", []):
        print("NOT APPLICABLE %s: %s" % (r["name"], r["reason"]), file=sys.stderr)
    for r in doc.get("copper", []):
        if r["met"] is not True and "not_applicable" not in r:
            print("COPPER %s: %s (limit %s)" % (r["name"], "not measurable" if r["met"] is None else r["measured"], r["limit"]),
                  file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
