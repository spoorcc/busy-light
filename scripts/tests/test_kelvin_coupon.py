# SPDX-License-Identifier: Apache-2.0
"""Plan 11 S1, G-K1: the coupon board with the Kelvin footprint passes the strict DRC."""

import importlib.util
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "kelvin_coupon.py"
STOCK = Path("/usr/share/kicad/footprints/Resistor_SMD.pretty/R_1206_3216Metric.kicad_mod")
HAVE = shutil.which("kicad-cli") and importlib.util.find_spec("pcbnew") and STOCK.exists()


@unittest.skipUnless(HAVE, "needs pcbnew, kicad-cli and the KiCad footprint library")
class Coupon(unittest.TestCase):
    def test_drc_is_clean_and_gerbers_exist(self) -> None:
        spec = importlib.util.spec_from_file_location("kelvin_coupon", SCRIPT)
        assert spec is not None
        assert spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        sys.modules["kelvin_coupon"] = mod
        spec.loader.exec_module(mod)
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(mod.main([t]), 0)
            d = json.loads((Path(t) / "drc.json").read_text())
            self.assertEqual(d["ignored_checks"], [])
            self.assertEqual([len(d[k]) for k in ("violations", "unconnected_items")], [0, 0])
            self.assertTrue((Path(t) / "gerber" / "kelvin_coupon-F_Cu.gtl").exists())
            text = (Path(t) / "kelvin_coupon.kicad_pcb").read_text()
            for net in ("VBUS", "VBUS_IC", "VBUS_KS", "VBUS_IC_KS"):
                self.assertIn(f'"{net}"', text)


if __name__ == "__main__":
    unittest.main()
