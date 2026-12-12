# SPDX-License-Identifier: Apache-2.0
"""Plan 22 S3 item 8: run_pcb.sh and run_finish.sh follow the copper layer count. Stubs stand in for the KiCad tools; no
pcbnew, no Freerouting."""
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

GEN = Path(__file__).resolve().parent.parent / "gen"
RUN_PCB = GEN / "run_pcb.sh"
RUN_FINISH = GEN / "run_finish.sh"

STUB = """#!/bin/sh
# stand-in for python3: logs RING and the arguments, writes the files pcb_full.py would write
echo "RING=[$RING] $*" >> "$STUB_LOG"
case "$1" in
  *pcb_full.py) mkdir -p "$3"; : > "$3/busy_light.kicad_pcb"; : > "$3/busy_light.kicad_pro"; : > "$3/busy_light.kicad_dru";;
esac
exit 0
"""


@unittest.skipIf(shutil.which("sh") is None, "sh not available")
class RingOnTwoLayers(unittest.TestCase):
    def ring_seen(self, layers, ring_env=None):
        with tempfile.TemporaryDirectory() as t:
            t = Path(t)
            stub = t / "stubpy"
            stub.write_text(STUB)
            stub.chmod(0o755)
            (t / "in").mkdir()
            (t / "in" / "kicad.net").write_text("")
            (t / "in" / "full.kicad_sch").write_text("")
            env = {k: v for k, v in os.environ.items() if k not in ("RING", "FREEROUTING_JAR")}
            env.update(PCB_PYTHON=str(stub), STUB_LOG=str(t / "log"))
            if ring_env is not None:
                env["RING"] = ring_env
            res = subprocess.run(["sh", str(RUN_PCB), str(t / "in"), str(t / "out"), str(layers)], env=env, capture_output=True,
                                 text=True, check=False)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            log = (t / "log").read_text().splitlines()
        return {re.match(r"RING=\[(.*?)\]", ln).group(1) for ln in log}

    def test_two_layers_force_ring_off_even_when_the_caller_asks_for_it(self):
        self.assertEqual(self.ring_seen(2), {"0"})
        self.assertEqual(self.ring_seen(2, "1"), {"0"})

    def test_four_layers_keep_the_callers_choice(self):
        self.assertEqual(self.ring_seen(4), {""})            # unset: the script's default 1 applies in its own tests
        self.assertEqual(self.ring_seen(4, "1"), {"1"})
        self.assertEqual(self.ring_seen(4, "0"), {"0"})


class UsbPairStep(unittest.TestCase):
    """Plan 22 S3 item 5: the pair is routed and locked after the ring (and the pre-stitch) and before the first router export."""

    def test_the_step_comes_before_the_key_net_export_and_its_result_becomes_the_base(self):
        text = RUN_PCB.read_text()
        pair = text.index("pcb_usb_pair.py")
        self.assertLess(text.index('pcb_ring.py" "$BASE"'), pair)
        self.assertLess(pair, text.index('pcb_dsn.py" export "$BASE" "$A/s1.dsn"'))
        self.assertLess(pair, text.index('pcb_dsn.py" export "$BASE" "$A/b.dsn"'))
        self.assertLess(text.index('pcb_dsn.py" lock "$A/usb.kicad_pcb"'), text.index('pcb_dsn.py" export "$BASE" "$A/b.dsn"'))
        self.assertIn('BASE="$A/usb_locked.kicad_pcb"', text)

    def test_a_pair_that_cannot_be_routed_stops_the_run_without_a_final_board(self):
        text = RUN_PCB.read_text()
        self.assertRegex(text, r'\[ -f "\$A/usb\.kicad_pcb" \] \|\| \{[^}]*exit 1;')

    def test_the_producer_tag_is_a_known_one(self):
        import sys
        sys.path.insert(0, str(GEN))
        try:
            import prod_tags
        except ImportError:
            self.skipTest("pcbnew not available")
        self.assertIn("usb", prod_tags.PRODUCERS)


@unittest.skipIf(shutil.which("sh") is None or shutil.which("grep") is None, "sh or grep not available")
class FinishProfile(unittest.TestCase):
    """The two lines of run_finish.sh that count the copper layers of the board text."""

    @staticmethod
    def lines():
        text = RUN_FINISH.read_text()
        m = re.search(r"^LAYERS=\$\(grep .*$", text, re.M)
        assert m, "no LAYERS line in run_finish.sh"
        return m.group(0)

    def layers_of(self, board_text):
        with tempfile.TemporaryDirectory() as t:
            b = Path(t) / "b.kicad_pcb"
            b.write_text(board_text)
            res = subprocess.run(["sh", "-c", self.lines() + '\necho "$LAYERS"'], env=dict(os.environ, B=str(b)), capture_output=True,
                                 text=True, check=False)
        return res.stdout.strip()

    def test_the_layer_count_is_read_from_the_layers_block(self):
        two = '(kicad_pcb\n\t(layers\n\t\t(0 "F.Cu" signal)\n\t\t(2 "B.Cu" signal)\n\t\t(9 "F.Adhes" user "F.Adhesive")\n\t)\n)'
        four = two.replace('\t\t(2 "B.Cu" signal)', '\t\t(4 "In1.Cu" signal)\n\t\t(6 "In2.Cu" signal)\n\t\t(2 "B.Cu" signal)')
        self.assertEqual(self.layers_of(two), "2")
        self.assertEqual(self.layers_of(four), "4")

    def test_the_stored_board_has_four(self):
        stored = (GEN.parent / "board" / "busy_light.kicad_pcb").read_text()
        self.assertEqual(self.layers_of(stored), "4")

    def test_the_drc_call_uses_the_derived_profile_and_no_fixed_one(self):
        text = RUN_FINISH.read_text()
        self.assertIn('"stitched-${LAYERS}l"', text)
        self.assertNotIn("stitched-4l", text)


if __name__ == "__main__":
    unittest.main()
