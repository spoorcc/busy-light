# SPDX-License-Identifier: Apache-2.0
"""Orientation marks (plan 34 L1): the pure functions of gen/orientation_marks.py."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "gen"))
import orientation_marks as O  # noqa: E402


def box(x, y, w, h):
    return [(x - w / 2, y - h / 2), (x + w / 2, y - h / 2), (x + w / 2, y + h / 2), (x - w / 2, y + h / 2)]


PAD1, PAD2, BODY = box(-1, 0, 0.6, 0.6), box(1, 0, 0.6, 0.6), box(0, 0, 2.6, 1.4)


class Dot(unittest.TestCase):
    def place(self, rivals=(PAD2,), extra=(), bodies=(BODY,), inside=lambda x, y: True, dots=()):
        return O.dot_place(PAD1, (0.0, 0.0), [PAD1, PAD2, *extra], [*rivals], list(bodies), list(dots), inside)

    def test_the_dot_is_beside_pad_1_and_not_under_the_part(self):
        p = self.place()
        self.assertIsNotNone(p)
        self.assertGreaterEqual(O.quad_dist(p, PAD1), O.DOT_R + O.PAD_CLEAR)
        self.assertGreaterEqual(O.quad_dist(p, BODY), O.DOT_R)
        self.assertLess(O.quad_dist(p, PAD1), O.quad_dist(p, PAD2))

    def test_the_dot_keeps_away_from_the_pad_of_a_neighbour(self):
        near = box(-2.0, 0, 0.6, 3.0)
        p = self.place(extra=(near,))
        self.assertIsNotNone(p)
        self.assertGreaterEqual(O.quad_dist(p, near), O.DOT_R + O.PAD_CLEAR)

    def test_no_room_gives_none(self):
        self.assertIsNone(self.place(bodies=(box(0, 0, 12, 12),)))
        self.assertIsNone(self.place(inside=lambda x, y: False))

    def test_two_dots_do_not_touch(self):
        first = self.place()
        self.assertNotEqual(self.place(dots=(first,)), first)


class Wanted(unittest.TestCase):
    def test_the_policy_list_covers_the_leds_the_chips_and_the_diodes(self):
        policy = json.loads(O.POLICY.read_text(encoding="utf-8"))
        got = O.wanted_pads(policy, ["D1", "D36", "U7", "U9", "TVS2", "R1", "C2"])
        self.assertEqual(got, {"D1": "1", "D36": "1", "U7": "1", "U9": "1", "TVS2": "1"})


class OnABoard(unittest.TestCase):
    """The lines that the strict silkscreen rule also measures (fab and courtyard)."""

    def setUp(self):
        import pcbnew
        self.k = pcbnew
        self.b = pcbnew.CreateEmptyBoard()
        self.f = pcbnew.FOOTPRINT(self.b)
        self.f.SetReference("U7")
        self.f.SetValue("LONG VALUE")
        for n, x in (("1", -1.0), ("2", 1.0)):
            p = pcbnew.PAD(self.f)
            p.SetNumber(n)
            p.SetAttribute(pcbnew.PAD_ATTRIB_SMD)
            p.SetLayerSet(p.SMDMask())
            p.SetSize(pcbnew.VECTOR2I(600000, 600000))
            p.SetPosition(pcbnew.VECTOR2I(int(x * 1e6), 0))
            self.f.Add(p)
        for layer, w, h in ((pcbnew.F_Fab, 1.3, 0.7), (pcbnew.F_CrtYd, 1.6, 0.8)):
            s = pcbnew.PCB_SHAPE(self.f)
            s.SetShape(pcbnew.SHAPE_T_RECT)
            s.SetLayer(layer)
            s.SetStart(pcbnew.VECTOR2I(int(-w * 1e6), int(-h * 1e6)))
            s.SetEnd(pcbnew.VECTOR2I(int(w * 1e6), int(h * 1e6)))
            s.SetWidth(50000)
            self.f.Add(s)
        self.f.Value().SetLayer(pcbnew.F_Fab)
        self.f.Value().SetPosition(pcbnew.VECTOR2I(-2000000, 0))
        self.b.Add(self.f)

    def test_the_dot_is_clear_of_the_courtyard_line_and_the_value_text_gives_way(self):
        placed, missing = O.add_marks(self.b, lambda x, y: True)
        self.assertEqual(missing, [])
        x, y = placed["U7"]
        line = max(abs(x) - 1.6, abs(y) - 0.8)          # outside the courtyard rectangle
        self.assertGreaterEqual(line, O.DOT_R + O.PAD_CLEAR)
        box = self.f.Value().GetBoundingBox()
        box.Inflate(int((O.DOT_R + O.PAD_CLEAR) * 1e6))
        self.assertFalse(box.Contains(self.k.VECTOR2I(int(x * 1e6), int(y * 1e6))))

    def test_the_value_text_gives_way_to_a_silkscreen_name(self):
        box = self.f.Value().GetBoundingBox()
        name = tuple(v / 1e6 for v in (box.GetLeft(), box.GetTop(), box.GetRight(), box.GetBottom()))
        self.assertEqual(O.move_values(self.b, [], O.VALUE_CLEAR, [name]), ["U7"])
        self.assertFalse(self.f.Value().GetBoundingBox().Intersects(box))
        self.assertEqual(O.move_values(self.b, [], O.VALUE_CLEAR, [name]), [])


if __name__ == "__main__":
    unittest.main()
