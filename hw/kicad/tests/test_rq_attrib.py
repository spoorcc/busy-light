# SPDX-License-Identifier: Apache-2.0
"""rq_attrib.py (plan 22 S1 item 4): RQ findings attributed to the producer group of the nearest segment.

Run: cd hw/kicad && python3 -m pytest tests/test_rq_attrib.py   (no pcbnew needed)
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gen"))
import rq_attrib  # noqa: E402

BOARD = """(kicad_pcb (version 20260206)
  (net 0 "") (net 1 "GND") (net 2 "/+5V")
  (segment (start 0 0) (end 1 0.3) (width 0.2) (layer "F.Cu") (net 1) (uuid "s1"))
  (segment (start 5 5) (end 6 5) (width 0.2) (layer "F.Cu") (net 2) (uuid "s2"))
  (segment (start 9 9) (end 9 10) (width 0.2) (layer "F.Cu") (net 1) (uuid "s3"))
  (group "prod:stitch" (uuid "g1") (members "s1"))
  (group "prod:ring" (uuid "g2") (members "s2"))
  (group "other" (uuid "g3") (members "s3")))
"""


def report(*findings):
    rules = {}
    for rule, where in findings:
        rules.setdefault(rule, {"status": "FAIL", "findings": []})["findings"].append({"where": where})
    rules["SQ-01"] = {"status": "FAIL", "findings": [{"where": "U1"}]}
    return {"rules": rules}


class AttribTests(unittest.TestCase):
    def test_findings_go_to_the_group_of_the_nearest_segment(self):
        rep = report(("RQ-02", "GND@0.500,0.150"), ("RQ-03", "+5V@5.000,5.000"), ("RQ-02", "GND@9.000,9.500"))
        got = rq_attrib.attribute(BOARD, rep)
        self.assertEqual(
            dict(got), {("RQ-02", "stitch"): 1, ("RQ-03", "ring"): 1, ("RQ-02", "untagged"): 1}
        )

    def test_no_segment_near_and_non_rq_rules(self):
        got = rq_attrib.attribute(BOARD, report(("RQ-04", "GND@30.000,30.000"), ("RQ-05", "CC1_IC")))
        self.assertEqual(dict(got), {("RQ-04", "no segment"): 1, ("RQ-05", "no location"): 1})

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            b, g = Path(tmp) / "b.kicad_pcb", Path(tmp) / "g.json"
            b.write_text(BOARD, encoding="utf-8")
            g.write_text(json.dumps(report(("RQ-02", "GND@0.500,0.150"))), encoding="utf-8")
            self.assertEqual(rq_attrib.main([str(b), str(g)]), 0)
            self.assertEqual(rq_attrib.main([str(b)]), 2)


if __name__ == "__main__":
    unittest.main()
