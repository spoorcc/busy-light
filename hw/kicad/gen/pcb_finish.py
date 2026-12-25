# SPDX-License-Identifier: Apache-2.0
"""Finish a routed spike board for assembly (HW-010): reference designators and fiducials.

Usage: python3 pcb_finish.py <board.kicad_pcb> [drc.json of a first pass: its silkscreen findings leave those texts off]     (needs pcbnew; rewrites the file; no track, via or part moves)
References (plan 22 S3 item 7, owner decisions D49 and D63): every reference text is 1.0 mm high with 0.15 mm stroke. The key
references KEY_REFS (connectors, the button, the test points, the polarity part TVS2) go to the silkscreen of their side, in free
space beside the part (clear of every part box, the board edge and the other texts); every other reference stays on the Fab layer
of its side (F.Fab or B.Fab), placed the same way, and is read from the assembly drawing (`scripts/fab.sh`). A part with no room keeps
no text and is listed. `fab_overlaps(board)` reports Fab references that overlap (0 are required).
Fiducials: three round 1.0 mm pads with a 2.0 mm mask opening on each side, in copper-free spots far from each other.
There is no bottom map any more (owner answer 13 of 2026-11-17 replaced by the assembly drawing, D63). Identification (RV-016 row 18;
plan 21, HW-024): one B.SilkS text "lumnal ${HW_REV}" and the title block, written by identity.py; the place is the first one
free for the widest stamp (identity.RESERVE_STRIP_TEXT). It takes its place before the references: the board must carry it, a reference may be
left off. No room: exit 1 (no shorter text). Orientation marks: a dot of 0.4 mm at pin 1 or the cathode of each polarised part
(orientation_marks.py, plan 34 L1); a part without room for its dot: exit 1.
The geometry is in pure functions (tests/test_pcb_finish.py); the DRC of the finished board is the check.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import orientation_marks

# Text box estimate, calibrated on the boxes that pcbnew.PCB_TEXT.GetBoundingBox() gives (KiCad 10.0.8, thickness 0.15 mm, 2026-11-29): width per
# character 0.94 to 1.05 of the text height (0.85 at 0.8 mm), box height 1.70 for 1.0 mm text and 1.46 for 0.8 mm text. The earlier 0.8 and 1.0
# were too small: two bottom texts 4 mm apart overlapped (DRC silk_overlap, plan 08 S4).
CHAR_W = 1.05                      # box width per character as a share of the text height (KiCad stroke font, with spacing and stroke)
TEXT_H = 1.85                      # box height as a share of the text height
MARGIN = 0.19                      # mm between a text and anything else: silk_clearance (0.15 mm) of scripts/hwq/rules/strict.kicad_dru and half the stroke that `text_size` leaves out, rounded down
Rect = tuple[float, float, float, float]
# References on the silkscreen (DQ-07, owner decision D49); every other reference is on the Fab layer. TVS2 is the polarity part.
KEY_REFS = ("J1", "SW1", "U9", *(f"TP{i}" for i in range(1, 17)), "TVS2",
            "D1", "D16", "D17", "D32",                       # the ends of the two LED arcs
            "D33", "D34", "D35", "D36",                      # the four LEDs in the middle
            "U1", "U5", "U7", "U8", "U11", "U16", "TVS1", "R22", "R_ILIM1")     # parts that are probed
REF_HEIGHT, REF_THICKNESS = 1.0, 0.15          # mm: the text floors of the gate (thresholds.min_text_height, min_text_thickness)


def overlap(a: Rect, b: Rect, margin: float) -> bool:
    return not (a[2] + margin <= b[0] or b[2] + margin <= a[0] or a[3] + margin <= b[1] or b[3] + margin <= a[1])


def in_rects(x: float, y: float, rects: list[Rect], margin: float) -> bool:
    return any(r[0] - margin <= x <= r[2] + margin and r[1] - margin <= y <= r[3] + margin for r in rects)


def refs_in_silk_findings(drc: dict) -> set[str]:
    """References whose text is named in a silkscreen finding of a kicad-cli DRC report (these texts get no silkscreen place)."""
    out = set()
    for v in drc.get("violations", []):
        if v["type"].startswith("silk"):
            for it in v["items"]:
                d = it["description"]
                if d.startswith("Reference field of "):
                    out.add(d[len("Reference field of "):].strip())
    return out


def strip_library_silk(pretty) -> int:
    """Plan 22 S5 (owner: no silk in footprints): take every silkscreen graphic off the footprint files of a .pretty folder (the work copy
    of CUSTOM.pretty), the same strip `strip_footprint_silk` makes on the board, so board and library stay equal (no lib_footprint_mismatch).
    Returns the number of files that changed; a second run changes none."""
    import custom_fp  # noqa: PLC0415
    changed = 0
    for f in sorted(Path(pretty).glob("*.kicad_mod")):
        text = f.read_text(encoding="utf-8")
        new = custom_fp.silk_clean(text, drop_silk=True)[0]
        if new != text:
            f.write_text(new, encoding="utf-8")
            changed += 1
    return changed


def strip_footprint_silk(board, names=None) -> tuple[int, list]:
    """Remove every silkscreen graphic (lines, polygons, arcs, circles; not the reference text) from the footprints of a pcbnew board whose
    library name is in `names` (the footprint files of the project's CUSTOM.pretty; None: every footprint). A footprint that comes from a
    system library stays as it is: the library copy keeps its silk, and a stripped board footprint would not match it.
    Returns the count and the removed items: the caller keeps them referenced, because freeing them crashed the save (SWIG ownership)."""
    import pcbnew  # noqa: PLC0415
    kept = []
    for f in board.GetFootprints():
        if names is not None and str(f.GetFPID().GetLibItemName()) not in names:
            continue
        for g in list(f.GraphicalItems()):
            if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                f.Remove(g)
                kept.append(g)
    return len(kept), kept


_measure = None     # set by main(): (text, height) -> (width, height) measured by KiCad; None gives the pure estimate


def measure_with_pcbnew(s: str, height: float, thickness: float = 0.15, board=None) -> tuple[float, float]:
    """Width and height (mm) of the box that KiCad gives a silkscreen text of this height and stroke thickness
    (PCB_TEXT.GetBoundingBox). Measured once per string and height on `board` (the board being finished: a second BOARD object
    in the process crashed the save of the first), the text is taken off the board again and kept referenced."""
    import pcbnew  # noqa: PLC0415
    key = (s, round(height, 3), round(thickness, 3))
    if key not in _MEASURED:
        if board is None:
            board = _MEASURED.setdefault("scratch", pcbnew.BOARD())
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetTextSize(pcbnew.VECTOR2I(int(height * 1e6), int(height * 1e6)))
        t.SetTextThickness(int(thickness * 1e6))
        t.SetPosition(pcbnew.VECTOR2I(0, 0))
        board.Add(t)                                # GetBoundingBox needs the text on a board
        box = t.GetBoundingBox()
        board.Remove(t)
        _MEASURED.setdefault("texts", []).append(t)  # a removed item stays referenced (the Python wrapper would free it twice)
        _MEASURED[key] = (box.GetWidth() / 1e6, box.GetHeight() / 1e6)
    return _MEASURED[key]


_MEASURED: dict = {}


def text_size(s: str, height: float) -> tuple[float, float]:
    if _measure is not None:
        return _measure(s, height)
    return (len(s) * CHAR_W * height, TEXT_H * height)


def text_box(s: str, pos: tuple[float, float], height: float) -> Rect:
    w, h = text_size(s, height)
    return (pos[0] - w / 2, pos[1] - h / 2, pos[0] + w / 2, pos[1] + h / 2)


TP_PAD_RADIUS = 0.75     # the round test pad
TP_LABEL_MAX_GAP = 2.0   # mm from the edge of its own pad to a test point label
TP_LABEL_LEAD = 0.5      # mm that every other test pad is farther from the label than the own pad


KEY_NEAR_MM = 2.0        # from a named part to its silkscreen name, when the name is not beside it in one of the eight directions


NAME_SLACK = 0.5         # mm that another named part may be nearer to a name than its own part (more than this misleads)


def near_part(box: Rect, part: Rect) -> bool:
    """True when the text `box` lies within KEY_NEAR_MM of the box of the part that it names."""
    return math.hypot(max(part[0] - box[2], 0.0, box[0] - part[2]), max(part[1] - box[3], 0.0, box[1] - part[3])) <= KEY_NEAR_MM


def box_gap(a: Rect, b: Rect) -> float:
    """Distance (mm) between two boxes, 0 when they touch."""
    return math.hypot(max(b[0] - a[2], 0.0, a[0] - b[2]), max(b[1] - a[3], 0.0, a[1] - b[3]))


def name_belongs(box: Rect, part: Rect, others: list[Rect]) -> bool:
    """True when the name in `box` lies near its part and not nearer to another named part: a person who probes the board reads it as
    the name of the nearest one."""
    return near_part(box, part) and all(box_gap(box, o) > box_gap(box, part) - NAME_SLACK for o in others)


def pad_gap(box: Rect, pos: tuple[float, float]) -> float:
    """Distance (mm) from the box to the edge of the round test pad at pos."""
    return math.hypot(max(box[0] - pos[0], 0.0, pos[0] - box[2]), max(box[1] - pos[1], 0.0, pos[1] - box[3])) - TP_PAD_RADIUS


def label_belongs(box: Rect, own: tuple[float, float], others: list[tuple[float, float]]) -> bool:
    """True when the label in `box` reads as the label of the test pad at `own` and of no other one (HW-008)."""
    gap = pad_gap(box, own)
    return gap <= TP_LABEL_MAX_GAP and all(pad_gap(box, o) >= gap + TP_LABEL_LEAD for o in others)


def label_order(ref: str, area: float, pads: dict) -> tuple:
    """Sort key of the designator placement: test points first, the most crowded ones first (few spots read as theirs, and a
    neighbour's label placed earlier can take them); then the other silkscreen names (KEY_REFS), smallest part first (a large part
    has room for its name on more sides), the LED names after them (open board lies beside the LEDs; J1 has one spot only); then
    the Fab names, largest first."""
    if ref not in pads:
        return (2 if ref.startswith("D") and ref[1:].isdigit() else 1, area) if ref in KEY_REFS else (3, -area)
    near = sorted(math.dist(pads[ref], p) for r, p in pads.items() if r != ref)[:3]
    return (0, sum(near))


def place_in_rounds(order: list, one_round, names, rounds: int = 4) -> tuple[list, list]:
    """Run `one_round(order)`, which places every text and returns the references without a spot. While a silkscreen name (`names`)
    has none, put those first and run again. Returns the last order and what it left out."""
    for _ in range(rounds):
        missing = one_round(order)
        lost = [r for r in missing if r in names]
        if not lost:
            break
        order = lost + [r for r in order if r not in lost]
    return order, missing


def place_text(ref: str, part: Rect, obstacles: list[Rect], inside, height: float):
    """Centre of the nearest free spot for the text of `ref` beside its part box, or None. Horizontal text only."""
    w, h = text_size(ref, height)
    cx, cy = (part[0] + part[2]) / 2, (part[1] + part[3]) / 2
    cands = []
    for d in (0.15, 0.35, 0.7, 1.2, 2.0):
        for dx, dy in ((0, -1), (0, 1), (1, 0), (-1, 0), (1, -1), (-1, -1), (1, 1), (-1, 1)):
            x = cx + dx * ((part[2] - part[0]) / 2 + w / 2 * (1 if dx else 0) + d) if dx else cx
            y = cy + dy * ((part[3] - part[1]) / 2 + h / 2 + d) if dy else cy
            cands.append((abs(x - cx) + abs(y - cy), x, y))
    for _, x, y in sorted(cands):
        box = text_box(ref, (x, y), height)
        if overlap(box, part, MARGIN) or not inside(box):
            continue
        if any(overlap(box, o, MARGIN) for o in obstacles):
            continue
        return (x, y)
    return None


def place_label(ref: str, part: Rect, obstacles: list[Rect], inside, height: float, step: float = 0.2):
    """`place_text` for a named part; when its eight directions find nothing, the free spot of a grid around the part that lies nearest.
    The caller's `inside` carries the ownership rule, which bounds how far the grid is of use."""
    pos = place_text(ref, part, obstacles, inside, height)
    if pos is not None:
        return pos
    cx, cy = (part[0] + part[2]) / 2, (part[1] + part[3]) / 2
    n = int(6.0 / step)
    for i, j in sorted(((i, j) for i in range(-n, n + 1) for j in range(-n, n + 1)), key=lambda v: (v[0] * v[0] + v[1] * v[1], v)):
        x, y = cx + i * step, cy + j * step
        box = text_box(ref, (x, y), height)
        if not inside(box) or overlap(box, part, MARGIN) or any(overlap(box, o, MARGIN) for o in obstacles):
            continue
        return (x, y)
    return None


def free_spot(items: list[tuple[float, float, float]], inside, clearance: float, step: float, far_from: list,
              min_far: float = 0.0, bounds: tuple = (-100.0, -100.0, 100.0, 100.0)):
    """A point at least `clearance` from the edge of every copper item (x, y, radius), accepted by `inside` and at least
    `min_far` from the points in far_from; the one farthest from those points (the first one when there are none)."""
    best, best_d = None, -1.0
    nx = int((bounds[2] - bounds[0]) / step) + 1
    ny = int((bounds[3] - bounds[1]) / step) + 1
    for i in range(nx):
        x = bounds[0] + i * step
        for j in range(ny):
            y = bounds[1] + j * step
            if not inside(x, y):
                continue
            if any(math.hypot(x - ix, y - iy) < r + clearance for ix, iy, r in items):
                continue
            d = min((math.hypot(x - fx, y - fy) for fx, fy in far_from), default=1e9)
            if d < min_far:
                continue
            if not far_from:
                return (x, y)
            if d > best_d:
                best, best_d = (x, y), d
    return best


def first_free_box(text: str, height: float, obstacles: list[Rect], inside, bounds: tuple, step: float = 0.5,
                   margin: float = MARGIN):
    """Centre of the first free place (row by row over `bounds`) for a text box, `margin` from every obstacle, or None."""
    nx, ny = int((bounds[2] - bounds[0]) / step) + 1, int((bounds[3] - bounds[1]) / step) + 1
    for j in range(ny):
        for i in range(nx):
            pos = (bounds[0] + i * step, bounds[1] + j * step)
            box = text_box(text, pos, height)
            if inside(box) and not any(overlap(box, o, margin) for o in obstacles):
                return pos
    return None


def box_points(r: Rect, step: float = 0.5) -> list[tuple[float, float]]:
    """Points on a grid over a box (corners and edges included), so a slot inside the box is found."""
    nx, ny = max(1, int((r[2] - r[0]) / step)), max(1, int((r[3] - r[1]) / step))
    return [(r[0] + (r[2] - r[0]) * i / nx, r[1] + (r[3] - r[1]) * j / ny) for i in range(nx + 1) for j in range(ny + 1)]


NM = 1e6


def part_box(f) -> Rect:
    bb = f.GetBoundingBox(False)
    return (bb.GetLeft() / NM, bb.GetTop() / NM, bb.GetRight() / NM, bb.GetBottom() / NM)


def obstacle_boxes(g) -> list[Rect]:
    """Boxes a text must avoid: the whole box of a small part; only the pads of a large one (the module box covers its antenna area)."""
    bx = part_box(g)
    if max(bx[2] - bx[0], bx[3] - bx[1]) <= 8.0:
        return [bx]
    pl = g.Pads()
    out = []
    for i in range(len(pl)):
        q = pl[i].GetBoundingBox()
        out.append((q.GetLeft() / NM, q.GetTop() / NM, q.GetRight() / NM, q.GetBottom() / NM))
    return out


def body_box(g) -> Rect:
    """The box that a name stands beside: `part_box`, or the box of the pads for a part with a courtyard above 8 mm (module, J1)."""
    bx = part_box(g)
    if max(bx[2] - bx[0], bx[3] - bx[1]) <= 8.0:
        return bx
    pads = obstacle_boxes(g)
    return (min(q[0] for q in pads), min(q[1] for q in pads), max(q[2] for q in pads), max(q[3] for q in pads))


def drawn_boxes(g, values: bool = True) -> list[Rect]:
    """Drawings of a footprint that the DRC silkscreen rule sees and `obstacle_boxes` leaves out: the courtyard lines of a large part
    (only its pads are in) and, with `values`, a value text on a Fab layer."""
    import pcbnew  # noqa: PLC0415
    out = []
    bx = part_box(g)
    if max(bx[2] - bx[0], bx[3] - bx[1]) > 8.0:
        out += [_box_mm(d.GetBoundingBox()) for d in g.GraphicalItems() if d.GetLayer() in (pcbnew.F_CrtYd, pcbnew.B_CrtYd)]
    if values and g.Value().IsVisible():
        out.append(_box_mm(g.Value().GetBoundingBox()))
    return out


def _box_mm(bb) -> Rect:
    return (bb.GetLeft() / NM, bb.GetTop() / NM, bb.GetRight() / NM, bb.GetBottom() / NM)


def in_board_test(board):
    """in_board(x, y, m): the point and its eight neighbours at distance m lie inside the board outline."""
    import pcbnew  # noqa: PLC0415
    outline = pcbnew.SHAPE_POLY_SET()
    board.GetBoardPolygonOutlines(outline, False)

    def in_board(x, y, m):
        return all(outline.Contains(pcbnew.VECTOR2I(int((x + dx) * NM), int((y + dy) * NM)))
                   for dx, dy in ((m, 0), (-m, 0), (0, m), (0, -m), (m, m), (-m, -m), (m, -m), (-m, m)))
    return in_board


def board_geometry(board):
    """(inside_box, bounds): inside_box(r) is true when every grid point of the box lies 0.5 mm inside the outline
    (slots and cut-outs included); bounds is the box of the board edges (mm)."""
    in_board = in_board_test(board)
    bb = board.GetBoardEdgesBoundingBox()
    bounds = (bb.GetLeft() / NM, bb.GetTop() / NM, bb.GetRight() / NM, bb.GetBottom() / NM)

    def inside_box(r):
        return all(in_board(x, y, 0.5) for x, y in box_points(r))
    return inside_box, bounds


def overlapping_pairs(boxes: dict[str, Rect], margin: float = 0.0) -> list[tuple[str, str]]:
    """Pairs of names whose boxes overlap (by more than `margin` closer), in name order."""
    names = sorted(boxes)
    return [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if overlap(boxes[a], boxes[b], margin)]


def fab_overlaps(board) -> list[tuple[str, str]]:
    """Pairs of references whose texts overlap on a Fab layer of `board` (plan 22 S3 item 7); only visible texts count, each side apart.
    The box is the one KiCad measures for the text (`measure_with_pcbnew`)."""
    import pcbnew  # noqa: PLC0415
    out = []
    for fab in (pcbnew.F_Fab, pcbnew.B_Fab):
        boxes = {}
        for f in board.GetFootprints():
            t = f.Reference()
            if t.IsVisible() and t.GetLayer() == fab:
                bb = t.GetBoundingBox()
                boxes[f.GetReference()] = (bb.GetLeft() / NM, bb.GetTop() / NM, bb.GetRight() / NM, bb.GetBottom() / NM)
        out += overlapping_pairs(boxes)
    return out


def main(argv: list[str]) -> int:
    import pcbnew  # noqa: PLC0415
    global _measure
    b = pcbnew.LoadBoard(argv[1])
    pretty = Path(argv[1]).parent / "CUSTOM.pretty"
    n_silk, silk_kept = strip_footprint_silk(b, {f.stem for f in pretty.glob("*.kicad_mod")} if pretty.is_dir() else None)
    n_lib = strip_library_silk(pretty) if pretty.is_dir() else 0
    print(f"footprint silk graphics removed: {n_silk} (library files changed: {n_lib})")
    # a later pass replaces the bottom texts of an earlier one: every board-level text on B.SilkS is this script's
    old_texts = [d for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.B_SilkS]
    if old_texts:
        for d in old_texts:
            b.Delete(d)
        b.Save(argv[1])
        b = pcbnew.LoadBoard(argv[1])
    board = b
    _measure = lambda s, height: measure_with_pcbnew(s, height, board=board)      # noqa: E731  the real box of every text, not the estimate
    in_board = in_board_test(b)
    fps = list(b.GetFootprints())

    # fiducials first: their spots depend only on copper and the outline; the designators then avoid them (board p1b13:
    # placed after the texts, a fiducial took the spot of a designator in each of three passes)
    inside_box, bounds = board_geometry(b)
    keep_out = [part_box(g) for g in fps if g.GetReference() in ("U9", "J1")]
    za = b.Zones()
    for i in range(len(za)):
        if za[i].GetIsRuleArea():
            zb = za[i].GetBoundingBox()
            keep_out.append((zb.GetLeft() / NM, zb.GetTop() / NM, zb.GetRight() / NM, zb.GetBottom() / NM))
    fid_count = 0
    for side, copper in (("F", pcbnew.F_Cu), ("B", pcbnew.B_Cu)):
        items = []
        for f in fps:
            pl = f.Pads()
            for i in range(len(pl)):
                p = pl[i]
                if p.IsOnLayer(copper):
                    items.append((p.GetPosition().x / NM, p.GetPosition().y / NM, max(p.GetSizeX(), p.GetSizeY()) / 2 / NM))
        tr = b.Tracks()
        for i in range(tr.size()):
            t = tr[i]
            if t.GetClass() == "PCB_VIA" or t.GetLayer() == copper:
                s, e = t.GetStart(), t.GetEnd()
                n = max(1, int(math.hypot(e.x - s.x, e.y - s.y) / (0.5 * NM)))
                w = (pcbnew.Cast_to_PCB_VIA(t).GetWidth(copper) if t.GetClass() == "PCB_VIA" else t.GetWidth()) / 2 / NM
                for k in range(n + 1):
                    items.append(((s.x + (e.x - s.x) * k / n) / NM, (s.y + (e.y - s.y) * k / n) / NM, w))
        mine = []
        for k in range(3):
            spot = free_spot(items + [(x, y, 0.5) for x, y in mine], lambda x, y: in_board(x, y, 2.5) and not in_rects(x, y, keep_out, 2.5), 1.6, 0.5, mine,
                             min_far=12.0 if mine else 0.0, bounds=bounds)
            if spot is None:
                break
            mine.append(spot)
            fid = pcbnew.FOOTPRINT(b)
            fid.SetReference("FID%d" % (len(mine) + (3 if side == "B" else 0)))
            fid.SetValue("Fiducial")
            fid.SetAttributes(pcbnew.FP_BOARD_ONLY | pcbnew.FP_EXCLUDE_FROM_POS_FILES | pcbnew.FP_EXCLUDE_FROM_BOM)
            pad = pcbnew.PAD(fid)
            pad.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
            pad.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            pad.SetSize(pcbnew.VECTOR2I(int(1.0 * NM), int(1.0 * NM)))
            pad.SetLayerSet(pcbnew.LSET())
            pad.SetLocalSolderMaskMargin(int(0.5 * NM))
            pad.SetNumber("")
            fid.Add(pad)
            cy = pcbnew.PCB_SHAPE(fid)
            cy.SetShape(pcbnew.SHAPE_T_CIRCLE)
            cy.SetLayer(pcbnew.F_CrtYd)
            cy.SetStart(pcbnew.VECTOR2I(0, 0))
            cy.SetEnd(pcbnew.VECTOR2I(int(1.0 * NM), 0))
            cy.SetWidth(int(0.05 * NM))
            fid.Add(cy)
            fid.Reference().SetVisible(False)
            fid.Value().SetVisible(False)
            b.Add(fid)
            fid.SetPosition(pcbnew.VECTOR2I(int(spot[0] * NM), int(spot[1] * NM)))
            if side == "B":
                fid.Flip(fid.GetPosition(), False)
            ls = pcbnew.LSET()
            ls.AddLayer(pcbnew.B_Cu if side == "B" else pcbnew.F_Cu)
            ls.AddLayer(pcbnew.B_Mask if side == "B" else pcbnew.F_Mask)
            pad.SetLayerSet(ls)
            fid_count += 1
    marks, no_mark = orientation_marks.add_marks(b, lambda x, y: in_board(x, y, 0.5))       # plan 34 L1; before the texts, which avoid the dots
    print(f"orientation marks: {len(marks)} placed, without room {no_mark}")
    dots = [(x - 0.2, y - 0.2, x + 0.2, y + 0.2) for x, y in marks.values()]
    fps_all = list(b.GetFootprints())                     # the parts and the new fiducials: obstacles for the texts
    import json  # noqa: PLC0415
    skip = refs_in_silk_findings(json.load(open(argv[2], encoding="utf-8"))) if len(argv) > 2 else set()
    placed, missing = {"F": [], "B": []}, []
    # the identification text (B.SilkS, mirrored) goes first: the board must carry it, a designator may be left out. The texts of an
    # earlier pass were removed when the board was loaded
    bottom_obst = [x for g in fps_all if g.GetLayerName() == "B.Cu" for x in obstacle_boxes(g)]
    bottom_obst += [x for g in fps_all if g.GetReference() == "J1" for x in obstacle_boxes(g)]
    tr = b.Tracks()
    for i in range(tr.size()):
        if tr[i].GetClass() == "PCB_VIA":
            vb = tr[i].GetBoundingBox()
            bottom_obst.append((vb.GetLeft() / NM, vb.GetTop() / NM, vb.GetRight() / NM, vb.GetBottom() / NM))
    import identity  # noqa: PLC0415
    identity.set_title_block(b)
    id_pos = identity.place_board_text(b, bottom_obst)
    if id_pos is not None:
        placed["B"].append(text_box(identity.RESERVE_STRIP_TEXT, id_pos, identity.TEXT_H_MM))
    pads = {g.GetReference(): (g.GetPosition().x / NM, g.GetPosition().y / NM) for g in fps if g.GetReference().startswith("TP")}
    by_ref = {f.GetReference(): f for f in fps}
    order = [f.GetReference() for f in sorted(fps, key=lambda f: label_order(f.GetReference(), (part_box(f)[2] - part_box(f)[0]) * (part_box(f)[3] - part_box(f)[1]), pads))]
    identity_texts = {k: list(v) for k, v in placed.items()}

    def one_round(order):
        missing.clear()
        for k, v in identity_texts.items():
            placed[k][:] = v
        for f in (by_ref[r] for r in order):
            side = "B" if f.GetLayerName() == "B.Cu" else "F"
            ref = f.GetReference()
            if f.GetAttributes() & pcbnew.FP_BOARD_ONLY:
                continue
            boxes = [x for g in fps_all if g is not f and (g.GetLayerName() == f.GetLayerName() or g.GetReference() == "J1") for x in obstacle_boxes(g)]   # tracks and tented vias may carry silk
            boxes += [x for g in fps_all if g.GetLayerName() == f.GetLayerName() for x in drawn_boxes(g, values=ref not in KEY_REFS or side == "B")]   # f's own too; a value text gives way to a name (below)
            boxes += dots if side == "F" else []
            own = body_box(f)
            pos = None
            mine = f.GetPosition()
            others = [(g.GetPosition().x / NM, g.GetPosition().y / NM) for g in fps if g is not f and g.GetReference().startswith("TP")]
            named = [body_box(g) for g in fps if g is not f and g.GetReference() in KEY_REFS and g.GetLayerName() == f.GetLayerName()]
            for h, t in (() if ref in skip else ((REF_HEIGHT, REF_THICKNESS),)):
                pos = (place_label if ref in KEY_REFS else place_text)(ref, own, boxes + placed[side], lambda r: in_board((r[0] + r[2]) / 2, (r[1] + r[3]) / 2, 0.0)
                                 and in_board(r[0], r[1], 0.5) and in_board(r[2], r[3], 0.5)
                                 and (label_belongs(r, (mine.x / NM, mine.y / NM), others) if ref.startswith("TP")
                                      else ref not in KEY_REFS or name_belongs(r, own, named)), h)
                if pos:
                    break
            t_ = f.Reference()
            if pos is None:
                missing.append(ref)
                t_.SetVisible(False)
                continue
            placed[side].append(text_box(ref, pos, h))
            key = ref in KEY_REFS
            t_.SetLayer((pcbnew.B_SilkS if key else pcbnew.B_Fab) if side == "B" else (pcbnew.F_SilkS if key else pcbnew.F_Fab))
            t_.SetTextSize(pcbnew.VECTOR2I(int(h * NM), int(h * NM)))
            t_.SetTextThickness(int(t * NM))
            t_.SetKeepUpright(False)
            t_.SetTextAngleDegrees(0)
            t_.SetMirrored(side == "B")
            t_.SetPosition(pcbnew.VECTOR2I(int(pos[0] * NM), int(pos[1] * NM)))
            t_.SetVisible(True)
        return missing

    place_in_rounds(order, one_round, set(KEY_REFS) - skip)

    names = [_box_mm(f.Reference().GetBoundingBox()) for f in fps if f.Reference().IsVisible() and f.Reference().GetLayer() == pcbnew.F_SilkS]
    orientation_marks.move_values(b, list(marks.values()), orientation_marks.VALUE_CLEAR, names)

    n_designators = len(placed["F"]) + len(placed["B"]) - (id_pos is not None)

    b.Save(argv[1])
    # a text on a rotated footprint can move 1 nm at the next load and save; do that save now, so that the version
    # stamp of the order package finds the stored board unchanged (plan 21)
    pcbnew.LoadBoard(argv[1]).Save(argv[1])
    overlaps = fab_overlaps(b)
    print("references: %d placed (%d on the silkscreen), %d without room %s; fiducials: %d" % (
        n_designators, sum(1 for f in fps if f.Reference().IsVisible() and f.Reference().GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS)),
        len(missing), missing, fid_count))
    print("fab reference overlaps: %d %s; identification %r: %s" % (
        len(overlaps), overlaps, identity.BOARD_TEXT, "placed" if id_pos else "NO ROOM"))
    return 0 if id_pos is not None and not no_mark else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
