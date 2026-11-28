# SPDX-License-Identifier: Apache-2.0
"""One netlist per profile and no typed LED references in the generators (plan 08 section S, S1 item 2; pure Python)."""
import ast
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "src"
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(HERE))
import mech_outline as MO  # noqa: E402


class NetlistLoader(unittest.TestCase):
    def test_path_per_profile(self):
        from netlist_path import netlist_path
        data = HERE / "data"
        self.assertEqual(netlist_path("r46"), data / "full.net")
        self.assertEqual(netlist_path("r58"), data / "full-r58.net")
        self.assertEqual(netlist_path(), netlist_path(MO.P1_PROFILE))

    def test_unknown_profile_raises(self):
        from netlist_path import netlist_path
        with self.assertRaises(ValueError):
            netlist_path("r99")

    def test_the_five_consumers_read_the_netlist_through_the_loader(self):
        tests = HERE
        for name in ("test_lib_tables", "test_gate_logic_full", "test_pcb_power_check", "test_pcb_ring", "test_pcb_full"):
            text = (tests / (name + ".py")).read_text()
            self.assertIn("netlist_path", text, name)
            self.assertNotIn('"full.net"', text, name)


class Literals(unittest.TestCase):
    """The ring references come from led_cells, never from a typed literal: the strings "D1", "D8", "D9" and "D16"
    (the D8/D9 wrap and the chain end of the 16-LED ring) appear in no generator source (TestPoint_Pad_D1.5mm does not match)."""
    FILES = ("layout_full.py", "layout_sch.py", "led_cells.py", "mech_outline.py",
             "pcb_full.py", "pcb_ring.py", "pcb_dsn.py", "pcb_quality.py", "pcb_power_check.py")      # S2 added the last five

    def test_no_string_constant_names_a_ring_led_of_the_old_ring(self):
        for name in self.FILES:
            tree = ast.parse((SRC / name).read_text())
            found = [(n.lineno, n.value) for n in ast.walk(tree)
                     if isinstance(n, ast.Constant) and isinstance(n.value, str) and n.value in ("D1", "D8", "D9", "D16")]
            self.assertEqual(found, [], name)


if __name__ == "__main__":
    unittest.main()
