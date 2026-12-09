# SPDX-License-Identifier: Apache-2.0
"""DSN text helpers of pcb_dsn.py (plan 22 S3 items 3 and 8). Needs pcbnew (pcb_dsn imports it); skipped visibly without it."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))

try:
    import pcb_dsn
except ImportError:
    pcb_dsn = None

DSN = """(pcb "/tmp/x(1).dsn"
  (parser
    (string_quote ")
    (host_cad "KiCad's Pcbnew")
  )
  (resolution um 10)
  (unit um)
  (structure
    (layer F.Cu
      (type signal)
    )
    (keepout "" (polygon B.Cu 0  1 -1  2 -2  3 -3  1 -1))
    (via "Via[0-3]_600:300_um")
    (rule
      (width 150)
      (clearance 150)
    )
  )
  (placement
    (component "R_0402" (place R1 1 2 front 0))
  )
)
"""


@unittest.skipIf(pcb_dsn is None, "pcbnew (KiCad Python) not available")
class SnapAngle(unittest.TestCase):
    def test_inserted_as_the_last_child_of_the_structure_block(self):
        out = pcb_dsn.add_snap_angle(DSN)
        i = out.index("(structure")
        end = pcb_dsn._block_end(out, i)
        block = out[i:end + 1]
        self.assertIn("(snap_angle fortyfive_degree)", block)
        self.assertEqual(block.count("(snap_angle"), 1)
        self.assertTrue(block.rstrip(") \n").endswith("(snap_angle fortyfive_degree"))
        self.assertLess(block.index("(rule"), block.index("(snap_angle"))
        self.assertEqual(out.count("(snap_angle"), 1)

    def test_everything_else_is_unchanged_and_the_text_stays_balanced(self):
        out = pcb_dsn.add_snap_angle(DSN)
        squeeze = lambda t: "".join(t.split())                                   # noqa: E731
        self.assertEqual(squeeze(out).replace("(snap_angle fortyfive_degree)".replace(" ", ""), ""), squeeze(DSN))
        self.assertEqual(pcb_dsn._block_end(out, 0), len(out.rstrip()) - 1)

    def test_it_is_idempotent_and_replaces_another_angle(self):
        once = pcb_dsn.add_snap_angle(DSN)
        self.assertEqual(pcb_dsn.add_snap_angle(once), once)
        other = once.replace("fortyfive_degree", "ninety_degree")
        self.assertEqual(pcb_dsn.add_snap_angle(other), once)

    def test_a_quoted_paren_does_not_end_the_block(self):
        text = DSN.replace('"Via[0-3]_600:300_um"', '"V)ia"')
        out = pcb_dsn.add_snap_angle(text)
        self.assertIn('(via "V)ia")', out)
        self.assertLess(out.index("(snap_angle"), out.index("(placement"))

    def test_no_structure_block_is_an_error(self):
        with self.assertRaises(ValueError):
            pcb_dsn.add_snap_angle("(pcb (parser))")


@unittest.skipIf(pcb_dsn is None, "pcbnew (KiCad Python) not available")
class RingPlanePads(unittest.TestCase):
    """Plan 22 S3 item 8 (B2): the +5V pads of the ring cells are hidden from the router only when an In2 +5V zone exists."""

    @staticmethod
    def board(with_zone, layers):
        import pcbnew
        import led_cells
        b = pcbnew.BOARD()
        b.SetCopperLayerCount(layers)
        net = pcbnew.NETINFO_ITEM(b, "+5V")
        b.Add(net)
        led, cap = led_cells.cell_refs()[0].led, led_cells.cell_refs()[0].cap
        other = pcbnew.FOOTPRINT(b)
        other.SetReference("U7")                       # a part that is not on the ring: keeps its +5V pad
        for ref in (led, cap, "U7"):
            f = other if ref == "U7" else pcbnew.FOOTPRINT(b)
            f.SetReference(ref)
            p = pcbnew.PAD(f)
            p.SetNumber("1")
            p.SetNet(net)
            f.Add(p)
            b.Add(f)
        if with_zone:
            z = pcbnew.ZONE(b)
            z.SetLayer(pcbnew.In2_Cu)
            z.SetNet(net)
            z.Outline().NewOutline()
            for x, y in ((0, 0), (10, 0), (10, 10)):
                z.Outline().Append(pcbnew.FromMM(x), pcbnew.FromMM(y))
            b.Add(z)
        return b

    @staticmethod
    def nets(b):
        return {f.GetReference(): [p.GetNetname() for p in f.Pads()] for f in b.GetFootprints()}

    def test_four_layers_with_the_plane_hide_the_ring_pads_only(self):
        b = self.board(True, 4)
        self.assertEqual(pcb_dsn.hide_ring_plane_pads(b, True), 2)
        nets = self.nets(b)
        self.assertEqual(nets["U7"], ["+5V"])
        self.assertEqual(sorted(v[0] for k, v in nets.items() if k != "U7"), ["", ""])

    def test_two_layers_hide_no_pad(self):
        b = self.board(False, 2)
        self.assertEqual(pcb_dsn.hide_ring_plane_pads(b, True), 0)
        self.assertTrue(all(v == ["+5V"] for v in self.nets(b).values()))

    def test_ring_off_hides_no_pad_even_with_the_plane(self):
        b = self.board(True, 4)
        self.assertEqual(pcb_dsn.hide_ring_plane_pads(b, False), 0)
        self.assertTrue(all(v == ["+5V"] for v in self.nets(b).values()))

    def test_has_in2_5v_zone(self):
        self.assertTrue(pcb_dsn.has_in2_5v_zone(self.board(True, 4)))
        self.assertFalse(pcb_dsn.has_in2_5v_zone(self.board(False, 4)))


if __name__ == "__main__":
    unittest.main()
