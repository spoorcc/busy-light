# SPDX-License-Identifier: Apache-2.0
"""Producer tags of the routed copper (plan 22 S1 item 4; assumption A2).

Usage: python3 prod_tags.py tag <before.kicad_pcb> <after.kicad_pcb> <producer>
           put every track and via of <after> that is not in <before> (by KIID) and in no group yet into a
           group named "prod:<producer>" (ring, usb, router, stitch, fix); <after> is rewritten
       python3 prod_tags.py strip <board.kicad_pcb>
           remove every "prod:*" group (the items stay); run_finish.sh calls it before storing
Work folders only: the stored board never holds a "prod:" group (test_stored_board.py). Needs pcbnew.
Exit 0 done; 2 usage error.
"""

from __future__ import annotations

import sys

PREFIX = "prod:"
PRODUCERS = ("ring", "usb", "router", "stitch", "fix")


def track_ids(board) -> set[str]:
    return {t.m_Uuid.AsString() for t in board.GetTracks()}


def tag(board, before_ids: set[str], producer: str) -> int:
    """Group the tracks of `board` that are not in `before_ids` and not grouped; returns how many."""
    import pcbnew  # noqa: PLC0415  pcbnew only inside KiCad

    new = [t for t in board.GetTracks() if t.m_Uuid.AsString() not in before_ids and t.GetParentGroup() is None]
    if not new:
        return 0
    group = pcbnew.PCB_GROUP(board)
    group.SetName(PREFIX + producer)
    board.Add(group)
    for t in new:
        group.AddItem(t)
    return len(new)


def strip(board) -> int:
    """Remove the producer groups (not their items); returns how many groups."""
    gone = [g for g in board.Groups() if g.GetName().startswith(PREFIX)]
    for g in gone:
        for item in list(g.GetItems()):
            g.RemoveItem(item)
        board.Remove(g)
    return len(gone)


def main(argv: list[str]) -> int:
    import pcbnew  # noqa: PLC0415  pcbnew only inside KiCad

    if len(argv) == 4 and argv[0] == "tag" and argv[3] in PRODUCERS:  # noqa: PLR2004
        before = track_ids(pcbnew.LoadBoard(argv[1]))
        board = pcbnew.LoadBoard(argv[2])
        n = tag(board, before, argv[3])
        pcbnew.SaveBoard(argv[2], board)
        print(f"prod_tags: {n} item(s) tagged {PREFIX}{argv[3]} in {argv[2]}")
        return 0
    if len(argv) == 2 and argv[0] == "strip":  # noqa: PLR2004
        board = pcbnew.LoadBoard(argv[1])
        n = strip(board)
        pcbnew.SaveBoard(argv[1], board)
        print(f"prod_tags: {n} producer group(s) removed from {argv[1]}")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
