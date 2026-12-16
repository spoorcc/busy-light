# SPDX-License-Identifier: Apache-2.0
"""Board identity: the only writer of identity values into the stored design files (plan 21; HW-024, ADR-0034).

The stored files carry no revision. The board has one mirrored B.SilkS text `lumnal ${HW_REV}`, both title blocks
carry the revision `${HW_REV}`, and the project file sets `HW_REV` to `unreleased`. `scripts/fab_identity.py` writes
the real revision into a work copy at fab time. The free place of the board text is reserved for RESERVE_STRIP_TEXT, the
widest text a stamp can give (seven of the widest hex glyph plus `-dirty`; digits are the widest, plan 21 S0).

pcbnew, kiutils and pcb_finish are imported inside the functions, so the constants can be read without KiCad.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PRODUCT = "lumnal"
VAR = "HW_REV"
PLACEHOLDER = "unreleased"
REVISION = "${HW_REV}"
BOARD_TEXT = "lumnal ${HW_REV}"
WIDEST_HEX = "0"
# sizing string, not a product name: it pins the free strip at the width of plan 21, so the rename moves nothing
RESERVE_STRIP_TEXT = "busy-light " + 7 * WIDEST_HEX + "-dirty"
TEXT_H_MM = 1.0
TEXT_STROKE_MM = 0.15
TITLE = "lumnal"
COMPANY = "lumnal"
COMMENT_1 = "Revision: the hw-x.y.z tag of the fab package (ADR-0034)"
LIBRARY = "lumnal"
RESERVE_MARGIN_MM = 1.0  # clearance of the reserved box to its neighbours
NM = 1e6

Rect = tuple[float, float, float, float]


def apply_to_schematic(sch: Any) -> None:
    """Set the title block of a kiutils Schematic (no date node)."""
    from kiutils.items.common import TitleBlock  # noqa: PLC0415

    sch.titleBlock = TitleBlock(title=TITLE, date=None, revision=REVISION, company=COMPANY, comments={1: COMMENT_1})


def apply_to_project(pro: Path) -> bool:
    """Set text_variables.HW_REV = PLACEHOLDER in a project file; KiCad's layout (indent 2, newline). True if changed."""
    data = json.loads(pro.read_text(encoding="utf-8"))
    variables = data.get("text_variables")
    if not isinstance(variables, dict):
        variables = {}
    if variables.get(VAR) == PLACEHOLDER:
        return False
    variables[VAR] = PLACEHOLDER
    data["text_variables"] = variables
    pro.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return True


def set_title_block(board: Any) -> None:
    """Set the title block of a pcbnew BOARD (empty date, one comment)."""
    tb = board.GetTitleBlock()
    tb.SetTitle(TITLE)
    tb.SetRevision(REVISION)
    tb.SetDate("")
    tb.SetCompany(COMPANY)
    for i in range(9):
        tb.SetComment(i, "")
    tb.SetComment(0, COMMENT_1)
    board.SetTitleBlock(tb)


def _box(item: Any) -> Rect:
    bb = item.GetBoundingBox()
    return (bb.GetLeft() / NM, bb.GetTop() / NM, bb.GetRight() / NM, bb.GetBottom() / NM)


def bottom_obstacles(board: Any, exclude: Any = None) -> list[Rect]:
    """The boxes a bottom text must clear: the obstacle boxes of the B.Cu parts and of J1, the vias
    (`pcb_finish.main`), and every visible text on B.SilkS, board-level or footprint field, except `exclude`."""
    import pcbnew  # noqa: PLC0415
    import pcb_finish  # noqa: PLC0415

    fps = list(board.GetFootprints())
    out = [x for g in fps if g.GetLayerName() == "B.Cu" for x in pcb_finish.obstacle_boxes(g)]
    out += [x for g in fps if g.GetReference() == "J1" for x in pcb_finish.obstacle_boxes(g)]
    tracks = board.Tracks()
    for i in range(tracks.size()):
        if tracks[i].GetClass() == "PCB_VIA":
            out.append(_box(tracks[i]))
    for d in board.GetDrawings():
        if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.B_SilkS and not (exclude is not None and d == exclude):
            out.append(_box(d))
    for f in fps:
        for field in f.GetFields():
            if field.IsVisible() and field.GetLayer() == pcbnew.B_SilkS:
                out.append(_box(field))
    return out


def place_board_text(board: Any, obstacles: list[Rect]) -> tuple[float, float] | None:
    """Add BOARD_TEXT in the first place free for RESERVE_STRIP_TEXT (margin RESERVE_MARGIN_MM); its centre, or None."""
    import pcbnew  # noqa: PLC0415
    import pcb_finish  # noqa: PLC0415

    saved = pcb_finish._measure  # a module global: restored, so no later caller gets this board's measure
    pcb_finish._measure = lambda s, h: pcb_finish.measure_with_pcbnew(s, h, thickness=TEXT_STROKE_MM, board=board)
    try:
        inside_box, bounds = pcb_finish.board_geometry(board)
        pos = pcb_finish.first_free_box(RESERVE_STRIP_TEXT, TEXT_H_MM, obstacles, inside_box, bounds, margin=RESERVE_MARGIN_MM)
    finally:
        pcb_finish._measure = saved
    if pos is None:
        return None
    txt = pcbnew.PCB_TEXT(board)
    txt.SetText(BOARD_TEXT)
    txt.SetLayer(pcbnew.B_SilkS)
    txt.SetTextSize(pcbnew.VECTOR2I(int(TEXT_H_MM * NM), int(TEXT_H_MM * NM)))
    txt.SetTextThickness(int(TEXT_STROKE_MM * NM))
    txt.SetMirrored(True)
    txt.SetPosition(pcbnew.VECTOR2I(int(pos[0] * NM), int(pos[1] * NM)))
    board.Add(txt)
    return pos
