# SPDX-License-Identifier: Apache-2.0
"""Plan 22 S3 item 3, assumption A1: Freerouting 2.5.0 keeps its tracks on the 45 degree grid when the DSN states
`(snap_angle fortyfive_degree)` (`pcb_dsn.add_snap_angle`). The test routes a one-net board with the pinned jar. Skipped
without pcbnew, java or the jar (`FREEROUTING_JAR`, or `~/Programming/busy-light-tools/freerouting-2.5.0.jar`).
Limit (S3 report): on this small board the router lays 45 degree segments with and without the statement (checked by hand,
2026-12-09), so the test shows the necessary condition only, not that the statement changes the router's behaviour. The
fallback `pcb_fix.octilinear_pass` is decided from the four-layer dry run (plan item 13)."""
import hashlib
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))

try:
    import pcbnew
    import pcb_dsn
    import pcb_full
except ImportError:
    pcbnew = None

JAR = Path(os.environ.get("FREEROUTING_JAR") or Path.home() / "Programming" / "busy-light-tools" / "freerouting-2.5.0.jar")
PINNED = {"f6f51bb02245e8e717f9359bd260cc9c5c0b1bc0acc8b7cb2cd5b8ffeb5de3c7",
          "7f8c62471f46ccd165bd0e1d20096404602d56d0480af2da59f31b8c5224a976"}


def one_net_board():
    """Pads P1 and P2 of net A, 9.3 mm apart in x and 2.9 mm in y, and an obstacle pad of net B across the straight way."""
    b = pcbnew.BOARD()
    nets = {}
    for name in ("A", "B"):
        n = pcbnew.NETINFO_ITEM(b, name)
        b.Add(n)
        nets[name] = n
    cx, cy = pcb_full.CX, pcb_full.CY
    for ref, net, x, y, w, h in (("P1", "A", cx - 4.7, cy - 1.3, 0.8, 0.8), ("P2", "A", cx + 4.6, cy + 1.6, 0.8, 0.8),
                                 ("O1", "B", cx, cy, 0.8, 2.4)):
        f = pcbnew.FOOTPRINT(b)
        f.SetReference(ref)
        f.SetPosition(pcb_full.vec(x, y))
        p = pcbnew.PAD(f)
        p.SetNumber("1")
        p.SetShape(pcbnew.PAD_SHAPE_RECT)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        p.SetLayerSet(ls)
        p.SetSize(pcbnew.VECTOR2I(pcb_full.mm(w), pcb_full.mm(h)))
        p.SetPosition(pcb_full.vec(x, y))
        p.SetNet(nets[net])
        f.Add(p)
        b.Add(f)
    edge = pcbnew.PCB_SHAPE(b)
    edge.SetShape(pcbnew.SHAPE_T_RECT)
    edge.SetStart(pcb_full.vec(cx - 8, cy - 6))
    edge.SetEnd(pcb_full.vec(cx + 8, cy + 6))
    edge.SetLayer(pcbnew.Edge_Cuts)
    b.Add(edge)
    return b


def route(board, snap: bool, tmp: Path):
    """Export the DSN (with or without the snap angle), run the jar; the segments of the session file in mm."""
    pcb = tmp / "b.kicad_pcb"
    pcbnew.SaveBoard(str(pcb), board)
    dsn, ses = tmp / "b.dsn", tmp / "b.ses"
    b = pcbnew.LoadBoard(str(pcb))
    assert pcbnew.ExportSpecctraDSN(b, str(dsn))
    if snap:
        dsn.write_text(pcb_dsn.add_snap_angle(dsn.read_text(encoding="utf-8")), encoding="utf-8")
    res = subprocess.run(["java", "-jar", str(JAR), "-de", str(dsn), "-do", str(ses), "-mp", "20", "-mt", "1"],
                         capture_output=True, text=True, check=False, timeout=300)
    assert ses.exists(), res.stdout[-500:] + res.stderr[-500:]
    # the segments come from the session file (a path is `(path <layer> <width> x0 y0 x1 y1 ...)` in the file's resolution)
    segs = []
    for m in re.finditer(r"\(path\s+\S+\s+[-\d.]+\s+([-\d.\s]+)\)", ses.read_text(encoding="utf-8")):
        v = [float(x) for x in m.group(1).split()]
        pts = list(zip(v[0::2], v[1::2]))
        segs += [(a[0] / 10000.0, a[1] / 10000.0, c[0] / 10000.0, c[1] / 10000.0) for a, c in zip(pts, pts[1:])]
    return segs


def off_grid(segs, tol_deg=0.5):
    out = []
    for x0, y0, x1, y1 in segs:
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        off = abs(((ang + 22.5) % 45.0) - 22.5)
        if off > tol_deg and math.hypot(x1 - x0, y1 - y0) > 0.3:
            out.append((x0, y0, x1, y1, round(off, 1)))
    return out


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
@unittest.skipUnless(shutil.which("java") and JAR.exists(), "java or the Freerouting jar (FREEROUTING_JAR) not available")
class FreeroutingHonoursSnapAngle(unittest.TestCase):
    def test_the_jar_is_a_pinned_release(self):
        self.assertIn(hashlib.sha256(JAR.read_bytes()).hexdigest(), PINNED)

    def test_with_snap_angle_every_segment_is_on_the_45_degree_grid(self):
        with tempfile.TemporaryDirectory() as t:
            segs = route(one_net_board(), True, Path(t))
        self.assertTrue(segs, "the router laid no track")
        self.assertEqual(off_grid(segs), [])


if __name__ == "__main__":
    unittest.main()
