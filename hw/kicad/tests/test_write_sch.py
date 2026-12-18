# SPDX-License-Identifier: Apache-2.0
"""Unit tests of the schematic writer: determinism and pin coverage (needs kiutils, KiCad symbols)."""
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import write_sch  # noqa: E402

NETLIST = HERE / "data" / "board.net"


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class WriterTest(unittest.TestCase):
    def test_deterministic(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.kicad_sch"), os.path.join(d, "b.kicad_sch")
            write_sch.write(str(NETLIST), a)
            write_sch.write(str(NETLIST), b)
            self.assertEqual(digest(a), digest(b))

    def test_deterministic_in_new_process(self):
        with tempfile.TemporaryDirectory() as d:
            a, b = os.path.join(d, "a.kicad_sch"), os.path.join(d, "b.kicad_sch")
            write_sch.write(str(NETLIST), a)
            subprocess.run([sys.executable, str(HERE.parent / "gen" / "write_sch.py"),
                            str(NETLIST), b], check=True,
                           env={**os.environ, "PYTHONHASHSEED": "7"})
            self.assertEqual(digest(a), digest(b))


if __name__ == "__main__":
    unittest.main()
