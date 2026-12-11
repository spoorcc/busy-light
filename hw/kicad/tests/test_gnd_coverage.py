# SPDX-License-Identifier: Apache-2.0
"""Plan 22 S3 item 9: `gnd_coverage.coverage` on synthetic boards (a full pour, a slot under the pair, an island, the antenna
strip). Zone refill needs pcbnew: skipped without it, required in CI like the canary."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))

try:
    import pcbnew
    import gnd_coverage as GC
except ImportError:
    pcbnew = None

X0, Y0, W, H = 30.0, 30.0, 20.0, 20.0           # board rectangle, mm


def mm(v):
    return pcbnew.FromMM(v)


def vec(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


class Synth:
    def __init__(self):
        self.b = pcbnew.BOARD()
        self.b.SetCopperLayerCount(2)
        self.nets = {}
        edge = pcbnew.PCB_SHAPE(self.b)
        edge.SetShape(pcbnew.SHAPE_T_RECT)
        edge.SetStart(vec(X0, Y0))
        edge.SetEnd(vec(X0 + W, Y0 + H))
        edge.SetLayer(pcbnew.Edge_Cuts)
        edge.SetWidth(mm(0.1))
        self.b.Add(edge)

    def net(self, name):
        if name not in self.nets:
            self.nets[name] = pcbnew.NETINFO_ITEM(self.b, name)
            self.b.Add(self.nets[name])
        return self.nets[name]

    def zone(self, pts, net="GND", layer=None):
        z = pcbnew.ZONE(self.b)
        z.SetLayer(layer if layer is not None else pcbnew.B_Cu)
        z.SetNet(self.net(net))
        z.SetMinThickness(mm(0.2))
        z.SetLocalClearance(mm(0.2))
        ol = z.Outline()
        ol.NewOutline()
        for x, y in pts:
            ol.Append(mm(x), mm(y))
        self.b.Add(z)
        return z

    def full_pour(self):
        return self.zone([(X0 + 0.5, Y0 + 0.5), (X0 + W - 0.5, Y0 + 0.5), (X0 + W - 0.5, Y0 + H - 0.5), (X0 + 0.5, Y0 + H - 0.5)])

    def track(self, x0, y0, x1, y1, net, layer=None, w=0.2):
        t = pcbnew.PCB_TRACK(self.b)
        t.SetStart(vec(x0, y0))
        t.SetEnd(vec(x1, y1))
        t.SetWidth(mm(w))
        t.SetLayer(layer if layer is not None else pcbnew.F_Cu)
        t.SetNet(self.net(net))
        self.b.Add(t)

    def pair(self, names=("USB_DP", "USB_DN")):
        self.track(X0 + 3, Y0 + 9, X0 + 17, Y0 + 9, names[0])
        self.track(X0 + 3, Y0 + 10, X0 + 17, Y0 + 10, names[1])

    def antenna(self, x0, y0, x1, y1):
        z = pcbnew.ZONE(self.b)
        z.SetIsRuleArea(True)
        z.SetZoneName("antenna_strip")
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        ls.AddLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
        z.SetDoNotAllowTracks(True)
        z.SetDoNotAllowVias(True)
        z.SetDoNotAllowZoneFills(True)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
            ol.Append(mm(x), mm(y))
        self.b.Add(z)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class CoverageNumbers(unittest.TestCase):
    def test_a_full_pour_covers_nearly_the_whole_board_without_an_island(self):
        s = Synth()
        s.full_pour()
        s.pair()
        c = GC.coverage(s.b)
        self.assertAlmostEqual(c.board_area_mm2, W * H, delta=0.5)
        self.assertGreater(c.fraction, 0.90)
        self.assertLessEqual(c.fraction, 1.0)
        self.assertEqual(c.islands, 0)
        self.assertTrue(c.usb_pair_over_gnd)
        self.assertEqual(c.pair_points_not_over_gnd, 0)

    def test_no_pour_gives_zero_and_a_pair_not_over_gnd(self):
        s = Synth()
        s.pair()
        c = GC.coverage(s.b)
        self.assertEqual(c.fraction, 0.0)
        self.assertEqual(c.islands, 0)
        self.assertFalse(c.usb_pair_over_gnd)
        self.assertGreater(c.pair_points_not_over_gnd, 100)

    def test_a_slot_under_the_pair_is_found(self):
        s = Synth()
        # two pours with a 4 mm gap (x 8 to 12 of the board) under both tracks
        s.zone([(X0 + 0.5, Y0 + 0.5), (X0 + 8, Y0 + 0.5), (X0 + 8, Y0 + H - 0.5), (X0 + 0.5, Y0 + H - 0.5)])
        s.zone([(X0 + 12, Y0 + 0.5), (X0 + W - 0.5, Y0 + 0.5), (X0 + W - 0.5, Y0 + H - 0.5), (X0 + 12, Y0 + H - 0.5)])
        s.pair()
        c = GC.coverage(s.b)
        self.assertFalse(c.usb_pair_over_gnd)                 # the slot (x 8 to 12) lies under both tracks
        self.assertGreater(c.pair_points_not_over_gnd, 0)
        self.assertLess(c.pair_points_not_over_gnd, 100)      # but the rest of the tracks is over GND

    def test_a_separate_piece_of_pour_is_an_island_until_a_track_joins_it(self):
        s = Synth()
        s.zone([(X0 + 0.5, Y0 + 0.5), (X0 + W - 5, Y0 + 0.5), (X0 + W - 5, Y0 + H - 0.5), (X0 + 0.5, Y0 + H - 0.5)])
        s.zone([(X0 + W - 3, Y0 + 2), (X0 + W - 0.5, Y0 + 2), (X0 + W - 0.5, Y0 + 6), (X0 + W - 3, Y0 + 6)])
        self.assertEqual(GC.coverage(s.b).islands, 1)
        s.track(X0 + 10, Y0 + 4, X0 + W - 1.5, Y0 + 4, "GND", pcbnew.B_Cu)
        self.assertEqual(GC.coverage(s.b).islands, 0)

    def test_the_antenna_strip_is_taken_out_of_the_area_it_is_measured_against(self):
        s = Synth()
        s.full_pour()
        s.antenna(X0 + 0.5, Y0 + 0.5, X0 + W - 0.5, Y0 + 5.5)
        c = GC.coverage(s.b)
        self.assertAlmostEqual(c.antenna_area_mm2, (W - 1.0) * 5.0, delta=0.5)
        self.assertGreater(c.fraction, 0.85)                  # no pour in the strip, and the strip is not counted against it
        self.assertLess(c.gnd_area_mm2, W * H - (W - 1.0) * 5.0 + 0.5)

    def test_points_inside_a_pad_of_the_pair_are_not_counted(self):
        s = Synth()
        s.full_pour()
        f = pcbnew.FOOTPRINT(s.b)
        f.SetReference("J1")
        f.SetPosition(vec(X0 + 3, Y0 + 9))
        p = pcbnew.PAD(f)
        p.SetNumber("1")
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
        ls = pcbnew.LSET()
        ls.AddLayer(pcbnew.F_Cu)
        p.SetLayerSet(ls)
        p.SetSize(pcbnew.VECTOR2I(mm(0.7), mm(0.7)))
        p.SetPosition(vec(X0 + 3, Y0 + 9))
        p.SetNet(s.net("USB_DP"))
        f.Add(p)
        s.b.Add(f)
        s.pair()
        self.assertTrue(GC.coverage(s.b).usb_pair_over_gnd)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class PairNamesAndFailClosed(unittest.TestCase):
    """Plan 24 part B (owner D3 of 2026-12-11): the generated and the stored board name the pair `/USB_DP` and `/USB_DN`; the check looked for the
    names without the slash, found no pair track and returned True (the two-layer trial recorded that as a pass). A check that finds nothing must fail."""

    def test_the_slash_names_of_the_generated_board_are_found_not_over_gnd(self):
        s = Synth()
        s.pair(("/USB_DP", "/USB_DN"))                         # no pour at all: the pair is not over GND
        c = GC.coverage(s.b)
        self.assertEqual(c.pair_tracks, 2)
        self.assertFalse(c.usb_pair_over_gnd)
        self.assertGreater(c.pair_points_not_over_gnd, 100)

    def test_the_slash_names_over_a_full_pour_pass(self):
        s = Synth()
        s.full_pour()
        s.pair(("/USB_DP", "/USB_DN"))
        c = GC.coverage(s.b)
        self.assertEqual(c.pair_tracks, 2)
        self.assertTrue(c.usb_pair_over_gnd)
        self.assertEqual(c.pair_points_not_over_gnd, 0)

    def test_a_board_without_any_pair_track_fails(self):
        s = Synth()
        s.full_pour()                                         # a good pour, but no pair track: nothing was checked
        c = GC.coverage(s.b)
        self.assertEqual(c.pair_tracks, 0)
        self.assertFalse(c.usb_pair_over_gnd)

    def test_other_net_names_are_not_taken_for_the_pair(self):
        s = Synth()
        s.full_pour()
        s.pair(("/CC1", "/CC2"))
        self.assertEqual(GC.coverage(s.b).pair_tracks, 0)


def tht_part(s, ref, pads):
    """A through-hole part at the origin of its first pad; pads = [(number, x, y, net)] in board mm."""
    f = pcbnew.FOOTPRINT(s.b)
    f.SetReference(ref)
    f.SetPosition(vec(pads[0][1], pads[0][2]))
    for num, x, y, net in pads:
        p = pcbnew.PAD(f)
        p.SetNumber(num)
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetLayerSet(pcbnew.LSET.AllCuMask())
        p.SetSize(pcbnew.VECTOR2I(mm(0.7), mm(0.7)))
        p.SetDrillSize(pcbnew.VECTOR2I(mm(0.4), mm(0.4)))
        p.SetPosition(vec(x, y))
        p.SetNet(s.net(net))
        f.Add(p)
    s.b.Add(f)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class ExemptHoles(unittest.TestCase):
    """HW-025 amendment (owner decision D81 of 2026-12-11): the clearance ring around the vias and pads of the pair and the field of
    through-hole pads of a part that carries a pair pad are exempt, because the plane has a hole there; everything else stays strict."""

    def zone_with_hole_free_pair(self):
        s = Synth()
        s.zone([(X0 + 0.5, Y0 + 0.5), (X0 + W - 0.5, Y0 + 0.5), (X0 + W - 0.5, Y0 + 5), (X0 + 0.5, Y0 + 5)])      # GND only in the top strip
        return s

    def test_a_point_inside_the_ring_of_a_pair_via_is_exempt(self):
        s = self.zone_with_hole_free_pair()
        v = pcbnew.PCB_VIA(s.b)
        v.SetPosition(vec(X0 + 10, Y0 + 10))
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(s.net("/USB_DP"))
        s.b.Add(v)
        s.track(X0 + 10, Y0 + 10, X0 + 10.6, Y0 + 10, "/USB_DP", pcbnew.F_Cu)    # ends 0.6 mm from the via centre: 0.3 mm outside its edge
        c = GC.coverage(s.b)
        self.assertEqual(c.pair_points_not_over_gnd, 0)
        self.assertTrue(c.usb_pair_over_gnd)

    def test_a_point_beyond_the_ring_is_not_exempt(self):
        s = self.zone_with_hole_free_pair()
        v = pcbnew.PCB_VIA(s.b)
        v.SetPosition(vec(X0 + 10, Y0 + 10))
        v.SetWidth(mm(0.6))
        v.SetDrill(mm(0.3))
        v.SetNet(s.net("/USB_DP"))
        s.b.Add(v)
        s.track(X0 + 10, Y0 + 10, X0 + 12, Y0 + 10, "/USB_DP", pcbnew.F_Cu)
        c = GC.coverage(s.b)
        self.assertGreater(c.pair_points_not_over_gnd, 5)                          # 1.35 mm of the track is outside the ring
        self.assertFalse(c.usb_pair_over_gnd)

    def test_the_pad_field_of_a_through_hole_part_with_a_pair_pad_is_exempt(self):
        s = self.zone_with_hole_free_pair()
        tht_part(s, "J1", [("A6", X0 + 10, Y0 + 10, "/USB_DP"), ("A7", X0 + 10, Y0 + 11, "/USB_DN"), ("A4", X0 + 10, Y0 + 13, "VBUS")])
        s.track(X0 + 10, Y0 + 10, X0 + 10, Y0 + 13.2, "/USB_DP", pcbnew.F_Cu)     # inside the field (pads down to y 13) and its margin
        c = GC.coverage(s.b)
        self.assertEqual(c.pair_points_not_over_gnd, 0)

    def test_a_point_outside_the_field_and_its_margin_is_not_exempt(self):
        s = self.zone_with_hole_free_pair()
        tht_part(s, "J1", [("A6", X0 + 10, Y0 + 10, "/USB_DP"), ("A7", X0 + 10, Y0 + 11, "/USB_DN"), ("A4", X0 + 10, Y0 + 13, "VBUS")])
        s.track(X0 + 10, Y0 + 10, X0 + 10, Y0 + 15, "/USB_DP", pcbnew.F_Cu)
        c = GC.coverage(s.b)
        self.assertGreater(c.pair_points_not_over_gnd, 5)

    def test_a_surface_mount_part_has_no_exempt_field(self):
        s = self.zone_with_hole_free_pair()
        s.track(X0 + 10, Y0 + 10, X0 + 10, Y0 + 12, "/USB_DP", pcbnew.F_Cu)        # no pad, no via: strict
        self.assertGreater(GC.coverage(s.b).pair_points_not_over_gnd, 5)


if __name__ == "__main__":
    unittest.main()
