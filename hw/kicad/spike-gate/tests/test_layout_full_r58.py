# SPDX-License-Identifier: Apache-2.0
"""Full-board schematic of the r58 profile (plan 08 section S, S1 item 2): 36 LEDs in one chain on an A2 sheet.

The r58 sheet is built in a separate process (P1_PROFILE=r58): `layout_full.PLACE` is mutated by a build, so two
profiles are never built in one process. Needs KiCad's Python package kiutils and, for the ERC and the netlist
comparison, kicad-cli (the container of the hardware job has both).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(HERE))
import led_cells as LC  # noqa: E402
from netlist_path import netlist_path  # noqa: E402

try:
    import kiutils  # noqa: E402,F401
    from kiutils.schematic import Schematic  # noqa: E402
except ImportError:
    Schematic = None
HAVE_KICAD_CLI = shutil.which("kicad-cli") is not None
A2_MM = (594.0, 420.0)
A3_MM = (420.0, 297.0)
FRAME_MARGIN_MM = 10.0
LED_DOUT, LED_VSS, LED_DIN, LED_VDD = "1", "2", "3", "4"      # pins of the KiCad symbol LED:WS2812B-2020
R58 = "r58"


def build_sheet(profile, out_dir):
    """Run layout_full.py for `profile` in its own process; returns (schematic path, intent dict)."""
    env = {k: v for k, v in os.environ.items() if k != "P1_PROFILE"}
    if profile:
        env["P1_PROFILE"] = profile
    sch, intent = Path(out_dir) / "full.kicad_sch", Path(out_dir) / "intent.json"
    r = subprocess.run([sys.executable, str(SRC / "layout_full.py"), str(sch), str(intent)], env=env,
                       capture_output=True, text=True, cwd=str(HERE.parent))
    if r.returncode:
        raise AssertionError(r.stderr[-2000:])
    return sch, json.loads(intent.read_text())


def strip_design(text):
    """The netlist without its (design ...) header (absolute scratch path and date)."""
    i = text.index("(design")
    depth = 0
    for j in range(i, len(text)):
        depth += {"(": 1, ")": -1}.get(text[j], 0)
        if depth == 0:
            return text[:i] + text[j + 1:]
    raise ValueError("unbalanced netlist")


def export_netlist(sch, out):
    subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(out), str(sch)],
                   check=True, capture_output=True)
    return Path(out).read_text()


@unittest.skipIf(Schematic is None, "kiutils is not available")
class LayoutR58(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.sch_path, cls.intent = build_sheet(R58, cls.tmp.name)
        cls.pin_net = {tuple(p): n for n, pins in cls.intent.items() for p in pins}
        cls.sch = Schematic.from_file(str(cls.sch_path))

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def refs(self):
        return [next(p.value for p in sym.properties if p.key == "Reference") for sym in self.sch.schematicSymbols]

    def test_references_are_unique_and_there_are_36_leds_and_36_led_capacitors(self):
        refs = [r for r in self.refs() if not r.startswith("#")]
        self.assertEqual(len(refs), len(set(refs)))
        cells = LC.cell_refs(R58)
        self.assertEqual(sum(1 for r in refs if re.fullmatch(r"D\d+", r)), 36)
        for cell in cells:
            self.assertIn(cell.led, refs)
            self.assertIn(cell.cap, refs)

    def test_chain_follows_chain_links(self):
        for link in LC.chain_links(R58):
            if link.src == "INPUT":
                self.assertEqual(self.pin_net[("R10", "2")], self.pin_net[(link.dst, LED_DIN)])
                continue
            self.assertEqual(self.pin_net[(link.src, LED_DOUT)], self.pin_net[(link.dst, LED_DIN)], link)

    def test_chain_end_has_no_data_link(self):
        self.assertNotIn(("D36", LED_DOUT), self.pin_net)
        nets_of_d36_in = self.pin_net[("D36", LED_DIN)]
        self.assertEqual([p for p in self.intent[nets_of_d36_in] if p[1] == LED_DOUT and p[0] != "D35"], [])

    def test_every_led_and_capacitor_is_on_5v_and_ground(self):
        for cell in LC.cell_refs(R58):
            self.assertEqual(self.pin_net[(cell.led, LED_VDD)], "+5V", cell.led)
            self.assertEqual(self.pin_net[(cell.led, LED_VSS)], "GND", cell.led)
            self.assertEqual(self.pin_net[(cell.cap, "1")], "+5V", cell.cap)
            self.assertEqual(self.pin_net[(cell.cap, "2")], "GND", cell.cap)

    def test_the_sheet_is_a2_and_every_symbol_and_label_lies_inside_the_frame(self):
        self.assertEqual(self.sch.paper.paperSize, "A2")
        w, h = A2_MM
        items = [(sym.position.X, sym.position.Y) for sym in self.sch.schematicSymbols]
        items += [(lb.position.X, lb.position.Y) for lb in self.sch.labels]
        items += [(lb.position.X, lb.position.Y) for lb in self.sch.globalLabels]
        self.assertGreater(len(items), 100)
        for x, y in items:
            self.assertTrue(FRAME_MARGIN_MM <= x <= w - FRAME_MARGIN_MM and FRAME_MARGIN_MM <= y <= h - FRAME_MARGIN_MM, (x, y))

    def test_the_led_block_is_four_rows_of_nine_in_chain_order(self):
        pos = {next(p.value for p in s.properties if p.key == "Reference"): (s.position.X, s.position.Y)
               for s in self.sch.schematicSymbols}
        order = [c.led for c in LC.chain_order(R58)]
        rows = sorted({round(pos[d][1], 3) for d in order})
        self.assertEqual(len(rows), 4)
        for k, d in enumerate(order[:-1]):
            if (k + 1) % 9:
                self.assertEqual(pos[d][1], pos[order[k + 1]][1], d)
                self.assertGreater(pos[order[k + 1]][0], pos[d][0])
            else:
                self.assertGreater(pos[order[k + 1]][1], pos[d][1], d)

    def test_wrap_nets_exist_for_each_row_end(self):
        names = {n for n in self.intent if n.startswith("LED_ROW")}
        self.assertEqual(names, {"LED_ROW2", "LED_ROW3", "LED_ROW4"})

    def test_counts_of_parts_and_named_nets(self):
        text = netlist_path(R58).read_text()
        self.assertEqual(len(re.findall(r"\(comp\b", text)), 144)
        named = {n for n in re.findall(r'\(name "([^"]*)"\)', text[text.index("(nets"):]) if not n.startswith("unconnected-")}
        self.assertEqual(len(named), 78)

    @unittest.skipUnless(HAVE_KICAD_CLI, "kicad-cli is not available")
    def test_strict_erc_has_no_error(self):
        rpt = Path(self.tmp.name) / "erc.rpt"
        subprocess.run(["kicad-cli", "sch", "erc", "--format", "report", "--severity-error", "-o", str(rpt), str(self.sch_path)],
                       check=True, capture_output=True)
        self.assertEqual(re.findall(r"^\[(\w+)\]: (.*)$", rpt.read_text(), re.M), [])

    @unittest.skipUnless(HAVE_KICAD_CLI, "kicad-cli is not available")
    def test_regenerated_netlist_equals_the_stored_one(self):
        net = export_netlist(self.sch_path, Path(self.tmp.name) / "kicad.net")
        self.assertEqual(strip_design(net), strip_design(netlist_path(R58).read_text()))

    def test_two_builds_are_identical(self):
        with tempfile.TemporaryDirectory() as other:
            sch2, _ = build_sheet(R58, other)
            self.assertEqual(self.sch_path.read_bytes(), sch2.read_bytes())


@unittest.skipIf(Schematic is None or not HAVE_KICAD_CLI, "kiutils or kicad-cli is not available")
class LayoutR46Unchanged(unittest.TestCase):
    """P1_PROFILE=r46 still draws the sheet of before S6a: A3 and the netlist of tests/data/full.net (until S6b)."""

    def test_regenerated_netlist_equals_the_stored_one(self):
        with tempfile.TemporaryDirectory() as d:
            sch, _ = build_sheet("r46", d)
            net = export_netlist(sch, Path(d) / "kicad.net")
            self.assertEqual(strip_design(net), strip_design(netlist_path("r46").read_text()))
            self.assertEqual(Schematic.from_file(str(sch)).paper.paperSize, "A3")

    def test_r46_symbols_lie_inside_the_a3_frame(self):
        with tempfile.TemporaryDirectory() as d:
            sch, _ = build_sheet("r46", d)
            s = Schematic.from_file(str(sch))
            w, h = A3_MM
            for sym in s.schematicSymbols:
                self.assertTrue(0 < sym.position.X < w and 0 < sym.position.Y < h, (sym.position.X, sym.position.Y))


@unittest.skipIf(Schematic is None or not HAVE_KICAD_CLI, "kiutils or kicad-cli is not available")
class LayoutDefaultIsR58(unittest.TestCase):
    """Plan 08 S6a: with P1_PROFILE unset the generator draws the r58 sheet (A2) and the netlist of tests/data/full-r58.net."""

    def test_the_default_netlist_equals_the_stored_r58_netlist(self):
        with tempfile.TemporaryDirectory() as d:
            sch, _ = build_sheet(None, d)
            net = export_netlist(sch, Path(d) / "kicad.net")
            self.assertEqual(strip_design(net), strip_design(netlist_path("r58").read_text()))
            self.assertEqual(Schematic.from_file(str(sch)).paper.paperSize, "A2")


if __name__ == "__main__":
    unittest.main()
