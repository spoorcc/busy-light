# SPDX-License-Identifier: Apache-2.0
"""The quality-gate policy of the profile r58r8 (plan 13 S4, plan 12): every name in it exists in the
r58r8 netlist, and it names none of the 10 gate nets that the profile removes.

The file is provisional and owner-read. It is not wired into scripts/ci_hw.sh: the stored board stays
r58 until plan 11 S6, so the gate keeps reading busy-light-p1.json."""

import re
import unittest
from pathlib import Path

from hwq import netlist, policy

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "scripts" / "hwq" / "policy" / "busy-light-p1-r58r8.json"
STORED = ROOT / "scripts" / "hwq" / "policy" / "busy-light-p1.json"
NET = ROOT / "hw" / "kicad" / "spike-gate" / "tests" / "data" / "full-r58r8.net"
REMOVED_NETS = {"VDD_U14", "VDD_U15"}  # rails of the removed U14 and U15 (layout_full gate nets)


def board() -> tuple[dict[str, frozenset[tuple[str, str]]], set[str], str]:
    nets = {k.removeprefix("/"): v for k, v in netlist.load_netlist(NET).items()}
    refs = {ref for nodes in nets.values() for ref, _pin in nodes}
    return nets, refs, NET.read_text(encoding="utf-8")


class R58R8PolicyTests(unittest.TestCase):
    def test_file_exists_and_loads_without_waiver(self) -> None:
        self.assertTrue(POLICY.is_file())
        p = policy.load_policy(POLICY)
        self.assertEqual(p.waivers, [], "only the owner adds a waiver")

    def test_it_is_marked_provisional_and_profile_r58r8(self) -> None:
        p = policy.load_policy(POLICY)
        self.assertEqual(p.layers.board_profile, "r58r8")
        self.assertIn("PROVISIONAL", POLICY.read_text(encoding="utf-8"))

    def test_it_keeps_the_stored_policy_except_the_removed_rails(self) -> None:
        new, old = policy.load_policy(POLICY), policy.load_policy(STORED)
        self.assertEqual(set(old.rails) - set(new.rails), REMOVED_NETS)
        self.assertEqual(set(new.rails) - set(old.rails), set())
        for field in ("ground_nets", "rail_sources", "connectors", "protection_refs", "diff_pairs"):
            self.assertEqual(getattr(new, field), getattr(old, field), field)
        self.assertEqual(new.mcu, old.mcu)

    def test_every_name_exists_in_the_r58r8_netlist(self) -> None:
        nets, refs, text = board()
        p = policy.load_policy(POLICY)
        for ref in [*p.connectors, *p.protection_refs, p.mcu.ref]:
            self.assertIn(ref, refs, ref)
        for src in p.rail_sources:
            self.assertIn((src.ref, src.pin), nets[src.net], src)
        for net in [*p.rails, *p.ground_nets]:
            self.assertIn(net, nets, net)
            self.assertGreater(len(nets[net]), 1, f"{net} is a one-pin net")
        self.assertEqual(REMOVED_NETS & set(p.rails), set())
        libpin = set(re.findall(r'\(pin\s+\(num "[^"]+"\)\s+\(name "([^"]+)"\)', text))
        short = {name.split("_")[0] for name in libpin}
        for pin_name in [*p.mcu.debug_pins, *p.mcu.strap_pins, *p.mcu.reserved_pins]:
            self.assertIn(pin_name, short, pin_name)
        for pair in p.diff_pairs:
            for n in (*pair.p, *pair.n):
                self.assertIn(n, nets, n)

    def test_the_removed_rails_are_not_in_the_netlist(self) -> None:
        nets, _refs, _text = board()
        self.assertEqual(REMOVED_NETS & set(nets), set())

    def test_the_stored_policy_still_names_the_removed_rails(self) -> None:
        """The stored r58 board keeps U14 and U15 until S6; its policy must not change before then."""
        self.assertTrue(REMOVED_NETS <= set(policy.load_policy(STORED).rails))


if __name__ == "__main__":
    unittest.main()
