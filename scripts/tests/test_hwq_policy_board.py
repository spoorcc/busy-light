# SPDX-License-Identifier: Apache-2.0
"""The quality-gate policy of the board (plan 13 S4, plan 12).

Every name in it exists in the board netlist, and it names none of the gate nets that the profile
removes. The owner approved it with its SHA-256 at plan 22 gate G0 (D68); its waivers are exactly
the owner-approved ones. Since plan 11 S6 the stored board is the plan 11 board and the gate
(scripts/ci_hw.sh) reads this file."""

import json
import re
import tempfile
import unittest
from pathlib import Path

from hwq import gate, netlist, pcb, policy, rules_dq

ROOT = Path(__file__).resolve().parents[2]
POLICY = ROOT / "scripts" / "hwq" / "policy" / "busy-light.json"
# the netlist of the stored schematic; equal to the generator netlist since plan 22 S5
NET = ROOT / "hw" / "kicad" / "tests" / "data" / "board.net"
SCH = ROOT / "hw" / "kicad" / "board" / "busy_light.kicad_sch"
STORED_NET = NET
# Waivers the owner approved (plan 22 G0, D67, D68); a new one needs an owner decision.
APPROVED_WAIVERS = {("SQ-07", "CC_OUT1_N/VBUS_IC", "DEV-011")}
REMOVED_NETS = {"VDD_U14", "VDD_U15"}  # rails of the removed U14 and U15 (layout_full gate nets)


def board() -> tuple[dict[str, frozenset[tuple[str, str]]], set[str], str]:
    nets = {k.removeprefix("/"): v for k, v in netlist.load_netlist(NET).items()}
    refs = {ref for nodes in nets.values() for ref, _pin in nodes}
    return nets, refs, NET.read_text(encoding="utf-8")


class BoardPolicyTests(unittest.TestCase):
    def test_file_exists_and_has_only_the_approved_waivers(self) -> None:
        self.assertTrue(POLICY.is_file())
        p = policy.load_policy(POLICY)
        self.assertEqual({(w.rule, w.where, w.dev) for w in p.waivers}, APPROVED_WAIVERS)

    def test_it_is_owner_approved_and_names_the_board_file(self) -> None:
        p = policy.load_policy(POLICY)
        self.assertEqual(p.layers.board_file, "hw/kicad/board/busy_light.kicad_pcb")
        self.assertEqual(p.layers.adr, "ADR-0028")
        text = POLICY.read_text(encoding="utf-8")
        self.assertNotIn("PROVISIONAL", text)
        self.assertIn("approved-hashes.json", text)

    def test_dq06_finds_the_stored_two_layer_trial(self) -> None:
        """DQ-06 passes on the stored board with the stored policy (owner decision D83, 2026-12-12).

        The rule checks that the evidence file exists, lies in the report folder and names the
        board file. It does not check that the trial passed: the stored trial FAILED, which is
        the reason for four layers (ADR-0028)."""
        p = policy.load_policy(POLICY)
        board_file = pcb.load(ROOT / p.layers.board_file)
        self.assertEqual(rules_dq.dq06_layer_evidence(board_file, p, ROOT), [])

    def test_dq05_ceilings_equal_the_stored_drc_report(self) -> None:
        """No waiver ceiling of the stored board is above its observed count (D84, 2026-12-12)."""
        known = json.loads(
            (ROOT / "hw" / "kicad" / "board" / "known-open-violations.json").read_text("utf-8")
        )
        report = json.loads(
            (ROOT / "docs/verification/reports/hw-drc/drc_stored.json").read_text("utf-8")
        )
        self.assertEqual(rules_dq.dq05_waiver_ratchet(known, "stitched-4l", report), [])

    def test_button_is_an_exposed_net(self) -> None:
        p = policy.load_policy(POLICY)
        self.assertIn("BUTTON", p.exposed_nets)

    def test_policy_loads_and_dry_runs(self) -> None:
        """The schematic group of the gate runs with this policy: the SQ-07 waiver matches its
        finding and names an Approved deviation (else the gate refuses it). The stored sheet passes
        SQ-09: the three parts that U16 replaced are gone since plan 22 S5."""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "g.json"
            rc = gate.main(
                [
                    "--policy",
                    str(POLICY),
                    "--sch",
                    str(SCH),
                    "--netlist",
                    str(STORED_NET),
                    "--only",
                    "sch",
                    "--root",
                    str(ROOT),
                    "--out",
                    str(out),
                ]
            )
            report = json.loads(out.read_text(encoding="utf-8"))
        self.assertNotEqual(rc, 2, "a rule did not run or a waiver was refused")
        rules = report["rules"]
        self.assertEqual(rules["SQ-07"]["status"], "PASS")
        self.assertEqual(len(rules["SQ-07"]["waived"]), 1)
        self.assertEqual(rules["SQ-09"]["findings"], [])

    def test_every_name_exists_in_the_netlist(self) -> None:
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


if __name__ == "__main__":
    unittest.main()
