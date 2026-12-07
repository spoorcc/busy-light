# SPDX-License-Identifier: Apache-2.0
"""LED cells against the library footprints and through pcbnew (plan 08 section S, S1).

The constants of mech_outline and led_cells are the file coordinates of the library footprints: these tests read the
files (the KiCad library of the container, the stored CUSTOM.pretty of board-p1) and, with pcbnew, place the footprints
for every candidate of the cap rule and measure the courtyard distances. Without the KiCad library or pcbnew the
tests that need them are skipped; the container of the hardware job runs all of them.
"""
import math
import re
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import led_cells as LC  # noqa: E402
import mech_outline as MO  # noqa: E402

try:
    import pcbnew  # noqa: E402
    import pcb_full  # noqa: E402
except ImportError:  # python without KiCad
    pcbnew = None

FP_DIR = Path("/usr/share/kicad/footprints")
CUSTOM = HERE.parent / "board" / "CUSTOM.pretty"
LED_FP = FP_DIR / "LED_SMD.pretty" / "LED_WS2812B-2020_PLCC4_2.0x2.0mm.kicad_mod"
CAP_FP = FP_DIR / "Capacitor_SMD.pretty" / "C_0603_1608Metric.kicad_mod"
SW_FP = FP_DIR / "Button_Switch_SMD.pretty" / "SW_SPST_TL3342.kicad_mod"
J1_FP = CUSTOM / "USB_C_Receptacle_GCT_USB4085_edge.kicad_mod"
U9_FP = CUSTOM / "ESP32-C3-MINI-1.kicad_mod"
B3U_FP = FP_DIR / "Button_Switch_SMD.pretty" / "SW_SPST_B3U-1000P.kicad_mod"
HAVE_LIB = LED_FP.exists() and CAP_FP.exists() and SW_FP.exists()
TOL = 0.02
BOARD = "r58r8"   # plan 20 S1a: the cell tests run on the board profile (the r58 record plus the SW1 courtyard)


def _top_items(text):
    """The top-level items of a footprint file (the children of the (footprint ...) form), as strings."""
    items, depth, start = [], 0, 0
    for i, ch in enumerate(text):
        if ch == "(":
            depth += 1
            if depth == 2:
                start = i
        elif ch == ")":
            if depth == 2:
                items.append(text[start:i + 1])
            depth -= 1
    return items


def _items(text, layer):
    """Lines and rectangles of a footprint file on one layer: (kind, x0, y0, x1, y1)."""
    out = []
    for item in _top_items(text):
        m = re.match(r'\((fp_line|fp_rect)\s+\(start ([-\d.]+) ([-\d.]+)\)\s+\(end ([-\d.]+) ([-\d.]+)\)', item)
        if m and '(layer "%s")' % layer in item:
            out.append((m.group(1), *(float(v) for v in m.group(2, 3, 4, 5))))
    return out


def _bbox(text, layer):
    xs, ys = [], []
    for _, x0, y0, x1, y1 in _items(text, layer):
        xs += [x0, x1]
        ys += [y0, y1]
    return min(xs), min(ys), max(xs), max(ys)


def _pads(text):
    return [tuple(float(v) for v in m) for m in re.findall(
        r'\(pad "\w+" \w+ \w+\s+\(at ([-\d.]+) ([-\d.]+)[^)]*\)\s+\(size ([-\d.]+) ([-\d.]+)\)', text)]


@unittest.skipUnless(HAVE_LIB, "the KiCad footprint library is not available")
class LibraryConstants(unittest.TestCase):
    def test_led_courtyard_and_pads(self):
        t = LED_FP.read_text()
        x0, y0, x1, y1 = _bbox(t, "F.CrtYd")
        self.assertAlmostEqual(x1 - x0, MO.LED_COURT_MM[0], delta=TOL)
        self.assertAlmostEqual(y1 - y0, MO.LED_COURT_MM[1], delta=TOL)
        self.assertAlmostEqual((x0 + x1) / 2.0, 0.0, delta=TOL)
        self.assertAlmostEqual((y0 + y1) / 2.0, 0.0, delta=TOL)
        pads = _pads(t)
        self.assertEqual(sorted((x, y) for x, y, _, _ in pads), sorted(MO.LED_PADS_MM))
        self.assertEqual({(w, h) for _, _, w, h in pads}, {(MO.LED_PAD_MM, MO.LED_PAD_MM)})

    def test_cap_courtyard_and_pads(self):
        t = CAP_FP.read_text()
        x0, y0, x1, y1 = _bbox(t, "F.CrtYd")
        self.assertAlmostEqual(x1 - x0, MO.CAP_COURT_MM[0], delta=TOL)
        self.assertAlmostEqual(y1 - y0, MO.CAP_COURT_MM[1], delta=TOL)
        pads = _pads(t)
        self.assertEqual(sorted(x for x, _, _, _ in pads), [-LC.CAP_PAD_CENTRE_MM, LC.CAP_PAD_CENTRE_MM])
        self.assertEqual({(w, h) for _, _, w, h in pads}, {LC.CAP_PAD_SIZE_MM})

    def test_sw1_courtyard(self):
        x0, y0, x1, y1 = _bbox(SW_FP.read_text(), "F.CrtYd")
        self.assertAlmostEqual(x1 - x0, MO.SW1_COURT_MM[0], delta=TOL)
        self.assertAlmostEqual(y1 - y0, MO.SW1_COURT_MM[1], delta=TOL)

    @unittest.skipUnless(B3U_FP.exists(), "KiCad footprint library not present")
    def test_b3u_courtyard_and_pads(self):
        # plan 11 C8: the library file is the source of B3U_COURT_MM; pads 0.9 x 1.7 mm at x = +-1.7 mm (plan A7)
        t = B3U_FP.read_text()
        x0, y0, x1, y1 = _bbox(t, "F.CrtYd")
        self.assertAlmostEqual(x1 - x0, MO.B3U_COURT_MM[0], delta=TOL)
        self.assertAlmostEqual(y1 - y0, MO.B3U_COURT_MM[1], delta=TOL)
        pads = _pads(t)
        self.assertEqual(sorted(x for x, _, _, _ in pads), [-1.7, 1.7])
        self.assertEqual({(w, h) for _, _, w, h in pads}, {(0.9, 1.7)})


class StoredCustomFootprints(unittest.TestCase):
    def test_j1_constants(self):
        t = J1_FP.read_text()
        cx0, cy0, cx1, cy1 = _bbox(t, "F.CrtYd")
        self.assertEqual((cx0, cx1, cy0, cy1), MO.J1_COURT)
        fab = [(y0, y1) for _, _, y0, _, y1 in _items(t, "F.Fab")]
        self.assertAlmostEqual(max(max(a, b) for a, b in fab), MO.J1_FAB_FRONT_Y, delta=TOL)
        pads = _pads(t)
        xs = [x for x, _, w, _ in pads if w == 0.7]            # the 16 signal pads (the shell pins are ovals)
        self.assertEqual(len(xs), 16)
        self.assertAlmostEqual((min(xs) + max(xs)) / 2.0, MO.J1_AXIS_X, delta=TOL)
        self.assertEqual(sorted({y for _, y, w, _ in pads if w == 0.7}), list(MO.J1_PAD_ROWS_Y))
        self.assertAlmostEqual(min(y - 0.35 for _, y, w, _ in pads if w == 0.7), MO.J1_PAD_Y[0], delta=TOL)
        self.assertAlmostEqual(max(y + h / 2.0 for _, y, w, h in pads if w == 0.9), MO.J1_PAD_Y[1], delta=TOL)

    def test_u9_courtyard_is_the_t_shape_of_the_constants(self):
        t = U9_FP.read_text()
        lines = [(x0, y0, x1, y1) for kind, x0, y0, x1, y1 in _items(t, "F.CrtYd") if kind == "fp_line"]
        ys = sorted({v for ln in lines for v in (ln[1], ln[3])})
        xs = sorted({abs(v) for ln in lines for v in (ln[0], ln[2])})
        wide, neck = MO.U9_COURT_WIDE, MO.U9_COURT_NECK
        self.assertEqual((ys[0], ys[-1]), (wide[0], neck[1]))                 # axis -26 to 5.85
        self.assertEqual(xs, [neck[2], wide[2]])                              # half widths 6.85 and 21.6
        self.assertIn(wide[1], ys)                                            # the step at axis -5.6
        self.assertEqual(neck[0], wide[1])

    def test_u9_body_is_the_fab_rectangle_of_the_module(self):
        t = U9_FP.read_text()
        fab = _items(t, "F.Fab")
        ys = [v for _, _, y0, _, y1 in fab for v in (y0, y1)]
        xs = [v for _, x0, _, x1, _ in fab for v in (x0, x1)]
        self.assertAlmostEqual(min(ys), MO.U9_BODY_AXIS0, delta=TOL)          # antenna end of the body
        self.assertAlmostEqual(max(ys) - min(ys), float(MO.m("MOD_L")), delta=TOL)
        self.assertAlmostEqual(max(xs) - min(xs), float(MO.m("MOD_W")), delta=TOL)

    def test_u9_pad_area_is_off_the_body_centre(self):
        """The library puts the pad area 2.7 mm off the centre of the body: 5.7 mm from the antenna end to the first pad
        edge, a pad area of 10.6 mm and 0.3 mm from the last pad to the other end (plan 08 section S)."""
        t = U9_FP.read_text()
        fab_ys = [v for _, _, y0, _, y1 in _items(t, "F.Fab") for v in (y0, y1)]
        body0, body1 = min(fab_ys), max(fab_ys)
        edges = [y + s * h / 2.0 for _, y, _, h in _pads(t) for s in (-1, 1)]
        pad0, pad1 = min(edges), max(edges)
        self.assertAlmostEqual(pad0 - body0, 5.7, delta=0.02)
        self.assertAlmostEqual(pad1 - pad0, 10.6, delta=0.02)
        self.assertAlmostEqual(body1 - pad1, 0.3, delta=0.02)
        self.assertAlmostEqual((pad0 + pad1) / 2.0 - (body0 + body1) / 2.0, 2.7, delta=0.02)


@unittest.skipIf(pcbnew is None or not HAVE_LIB, "pcbnew or the KiCad library is not available")
class Readback(unittest.TestCase):
    """Place the library footprints through pcbnew and measure (the courtyard distance of the rule is a model value)."""

    @classmethod
    def setUpClass(cls):
        cls.board = pcbnew.BOARD()
        cls.led = pcb_full.load_fp("LED_SMD:LED_WS2812B-2020_PLCC4_2.0x2.0mm")
        cls.cap = pcb_full.load_fp("Capacitor_SMD:C_0603_1608Metric")
        cls.board.Add(cls.led)
        cls.board.Add(cls.cap)

    def _place(self, fp, mx, my, rot):
        fp.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(100.0 + mx), pcbnew.FromMM(100.0 - my)))
        fp.SetOrientationDegrees(rot)
        return pcb_full.court_poly_mm(fp)

    def _led_poly(self, profile, idx):
        r, az = LC._cell_geometry(profile, idx)
        mx, my = MO.polar(r, az)
        return self._place(self.led, mx, my, MO.led_rotation_deg(az))

    def test_courtyard_readback_matches_the_file_coordinates(self):
        poly = self._place(self.led, 0.0, 0.0, 0.0)
        xs = [p[0] - 100.0 for p in poly]
        self.assertAlmostEqual(max(xs) - min(xs), MO.LED_COURT_MM[0], delta=0.02)

    def test_every_candidate_clears_the_own_and_the_neighbour_leds_when_placed(self):
        """Plan 08 section S: the readback distances are at least LED_CAP_GAP - 0.01 mm for every cell and every candidate."""
        cands = LC.led_cap_candidates(BOARD)
        cells = LC.cell_refs(BOARD)
        worst = math.inf
        count = 0
        for idx, cell in enumerate(cells):
            led_polys = {j: self._led_poly(BOARD, j) for j in [idx, *LC.led_neighbours(BOARD, idx)]}
            r, az = LC._cell_geometry(BOARD, idx)
            for pose in cands[cell.led]:
                (cx, cy), _ = LC._cap_centre(BOARD, idx, pose, 0.0)
                cap_poly = self._place(self.cap, cx, cy, MO.led_rotation_deg(az))
                for j, lp in led_polys.items():
                    d = MO.poly_distance(cap_poly, lp)
                    worst = min(worst, d)
                    self.assertGreaterEqual(d, LC.LED_CAP_GAP - 0.01, (cell.led, pose, cells[j].led))
                count += 1
        print("readback: %d candidates, smallest courtyard distance %.4f mm" % (count, worst))
        self.assertGreater(count, 1500)

    def test_cap_pads_are_on_the_rule_positions(self):
        az = MO.ring_azimuths(BOARD)[4]
        pose = LC.CapPose("inside", 0.4, 0.05)
        (cx, cy), _ = LC._cap_centre(BOARD, 4, pose, 0.0)
        self._place(self.cap, cx, cy, MO.led_rotation_deg(az))
        pads = sorted(((pcbnew.ToMM(p.GetPosition().x) - 100.0, 100.0 - pcbnew.ToMM(p.GetPosition().y)) for p in self.cap.Pads()))
        want = sorted((sum(c[0] for c in poly) / 4.0, sum(c[1] for c in poly) / 4.0) for poly in LC.cap_pad_polys(BOARD, 4, pose))
        for got, exp in zip(pads, want):
            self.assertAlmostEqual(got[0], exp[0], delta=1e-4)
            self.assertAlmostEqual(got[1], exp[1], delta=1e-4)


@unittest.skipIf(pcbnew is None, "pcbnew (KiCad Python) not available")
class AgreesWithPcbFull(unittest.TestCase):
    def test_ring_cells_of_pcb_ring_are_the_cell_pairs(self):
        import pcb_ring
        self.assertEqual(pcb_ring.cells("r58r8"), [(c.led, c.cap) for c in LC.cell_refs("r58r8")])

    def test_panel_tab_boxes_equal_the_ones_of_pcb_full_after_the_frame_change(self):
        want = dict(pcb_full.tab_keepouts())
        got = dict(MO.panel_tab_keepouts())
        self.assertEqual(sorted(want), sorted(got))
        for name, poly in got.items():
            for (mx, my), (kx, ky) in zip(poly, want[name]):
                x, y = pcb_full.K(mx, my)
                self.assertAlmostEqual(x, kx, places=9)
                self.assertAlmostEqual(y, ky, places=9)



def _sexpr(text):
    """Minimal s-expression reader: nested lists of strings."""
    toks = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    stack = [[]]
    for t in toks:
        if t == "(":
            stack.append([])
        elif t == ")":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(t.strip('"'))
    return stack[0][0]


def _field(node, key):
    return next(x for x in node if isinstance(x, list) and x and x[0] == key)


def _netlist(path):
    """({ref: footprint}, {net name: [(ref, pin)]}) of a KiCad netlist file."""
    root = _sexpr(path.read_text())
    comps = {}
    for comp in _field(root, "components")[1:]:
        comps[_field(comp, "ref")[1]] = _field(comp, "footprint")[1]
    nets = {}
    for net in _field(root, "nets")[1:]:
        nets[_field(net, "name")[1]] = [(_field(n, "ref")[1], _field(n, "pin")[1]) for n in net if isinstance(n, list) and n[0] == "node"]
    return comps, nets


def _footprint_file(spec):
    lib, name = spec.split(":", 1)
    return (CUSTOM if lib == "CUSTOM" else FP_DIR / (lib + ".pretty")) / (name + ".kicad_mod")


def _pad_box(fp_text):
    """Bounding box of all pads of a footprint file (footprint frame, rotation 0)."""
    pads = _pads(fp_text)
    return (min(x - w / 2 for x, _, w, _ in pads), min(y - h / 2 for _, y, _, h in pads),
            max(x + w / 2 for x, _, w, _ in pads), max(y + h / 2 for _, y, _, h in pads))


def _court_or_pad_box(fp_text):
    try:
        return _bbox(fp_text, "F.CrtYd")
    except ValueError:                     # no courtyard lines
        return _pad_box(fp_text)


STORED_NETLIST = HERE / "data" / "full-r58r8.net"
RING_PARTS = {"J1", "U9", "SW1"} | {c.led for c in LC.cell_refs("r58r8")} | {c.cap for c in LC.cell_refs("r58r8")}
# plan 08 section 4.2 input path (pcb_full.INPUT_PATH_RULES): part, J1 net or pin name, limit mm from the part centre
J1_SIDE_RULES = (("TVS1", "VBUS", 6.0), ("U6", "VBUS", 8.0), ("R22", "VBUS", 8.0), ("TVS3", "CC1", 6.0), ("TVS4", "CC2", 6.0))


@unittest.skipUnless(HAVE_LIB and STORED_NETLIST.exists(), "the KiCad footprint library or the stored netlist is missing")
class LandAndJ1Side(unittest.TestCase):
    """Reported, not accepted: no acceptance value at S1 (the S3 report states the J1-side figure first)."""
    STEP = 0.1

    @classmethod
    def setUpClass(cls):
        cls.comps, cls.nets = _netlist(STORED_NETLIST)
        cls.j1_pins = {pin: net for net, nodes in cls.nets.items() for ref, pin in nodes if ref == "J1"}
        txt = J1_FP.read_text()
        cls.j1_pad_xy = {m[0]: (float(m[1]), float(m[2])) for m in re.findall(r'\(pad "(\w+)" thru_hole \w+\s+\(at ([-\d.]+) ([-\d.]+)', txt)}

    def _targets(self, net_or_pin):
        if net_or_pin == "VBUS":
            names = [pin for pin, net in self.j1_pins.items() if net == "VBUS"]
        else:
            names = [pin for pin, net in self.j1_pins.items() if net == "/" + net_or_pin]
        return [MO.j1_to_mech(*self.j1_pad_xy[n], BOARD) for n in names]

    def _legal_area(self, ref, limit):
        x0, y0, x1, y1 = _pad_box(_footprint_file(self.comps[ref]).read_text())
        hx, hy = (x1 - x0) / 2.0 + 0.3, (y1 - y0) / 2.0 + 0.3
        targets = self._targets(dict((r, n) for r, n, _ in J1_SIDE_RULES)[ref])
        self.assertTrue(targets, ref)
        step, n = self.STEP, 0
        x = 10.0
        while x < MO.r_move(BOARD):
            y = -12.0
            while y < 12.0:
                near = min(math.hypot(x - tx, y - ty) for tx, ty in targets)
                if near <= limit and MO.movable_region_ok(x - hx, y - hy, x + hx, y + hy, "F", BOARD):
                    n += 1
                y += step
            x += step
        return n * step * step

    def test_j1_side_metric_is_reported_and_reproducible(self):
        first = {ref: round(self._legal_area(ref, lim), 2) for ref, _, lim in J1_SIDE_RULES}
        second = {ref: round(self._legal_area(ref, lim), 2) for ref, _, lim in J1_SIDE_RULES}
        print("J1-side metric, area of legal part-centre positions (mm2, 0.1 mm cells):", first)
        self.assertEqual(first, second)
        for ref, area in first.items():
            self.assertGreater(area, 0.0, ref)

    def test_movable_part_courtyards_against_the_land(self):
        movable = [r for r in self.comps if r not in RING_PARTS]
        self.assertEqual(len(movable), 133 - 36 - 36 - 3)    # the 133 netlist parts of the board (test_layout_full_r58r8) minus the ring parts
        total = 0.0
        for ref in movable:
            x0, y0, x1, y1 = _court_or_pad_box(_footprint_file(self.comps[ref]).read_text())
            total += (x1 - x0) * (y1 - y0)
        r1, r0 = MO.r_move(BOARD), MO.CENTRE_NO_PART_R
        mx0, my0, mx1, my1 = MO.module_rect(BOARD)
        step, cells, x = 0.1, 0, -r1
        while x < r1:
            y = -r1
            while y < r1:
                cx, cy = x + step / 2, y + step / 2
                in_module = mx0 - 0.3 < cx < mx1 + 0.3 and my0 - 0.3 < cy < my1 + 0.3
                if r0 <= math.hypot(cx, cy) <= r1 and not in_module:
                    cells += 1
                y += step
            x += step
        land = cells * step * step
        print("%d movable parts: courtyard (bounding box) area %.0f mm2 against a land of %.0f mm2 before the J1 block, "
              "the feet and the keep-outs" % (len(movable), total, land))
        self.assertLess(total, land)


if __name__ == "__main__":
    unittest.main()
