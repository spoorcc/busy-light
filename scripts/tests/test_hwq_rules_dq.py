# SPDX-License-Identifier: Apache-2.0
"""Tests of the settings and DRC rules DQ-01 to DQ-03, DQ-05 to DQ-07 (plans 12 and 22)."""

import copy
import json
import tempfile
import unittest
from pathlib import Path
from typing import Any

from hwq import pcb, rules_dq
from hwq.findings import RuleNotRunError
from hwq.thresholds import DEFAULT
from hwq_fixtures import PcbBuilder, board_text, make_policy, write

ROOT = Path(__file__).resolve().parents[2]
BOARD_DIR = ROOT / "hw" / "kicad" / "board"
PRO = BOARD_DIR / "busy_light.kicad_pro"
DRU = BOARD_DIR / "busy_light.kicad_dru"
STRICT = ROOT / "scripts" / "hwq" / "rules" / "strict.kicad_dru"


def good_pro() -> dict[str, Any]:
    return {
        "board": {
            "design_settings": {
                "rule_severities": {"clearance": "error", "silk_overlap": "error"},
                "rules": dict(DEFAULT.floors),
            }
        },
        "erc": {"rule_severities": {"pin_not_connected": "error"}},
    }


class Dq01Tests(unittest.TestCase):
    def test_all_error_passes(self) -> None:
        self.assertEqual(rules_dq.dq01_severities(good_pro()), [])

    def test_warning_and_ignore_fail_in_both_areas(self) -> None:
        pro = good_pro()
        pro["board"]["design_settings"]["rule_severities"]["silk_overlap"] = "warning"
        pro["erc"]["rule_severities"]["pin_not_connected"] = "ignore"
        f = rules_dq.dq01_severities(pro)
        self.assertEqual(sorted(x.where for x in f), ["erc:pin_not_connected", "pcb:silk_overlap"])

    def test_a_missing_required_key_fails(self) -> None:
        f = rules_dq.dq01_severities(good_pro(), required=["clearance", "track_angle"])
        self.assertEqual([x.where for x in f], ["pcb:track_angle"])

    def test_excluded_findings_fail(self) -> None:
        pro = good_pro()
        pro["board"]["design_settings"]["drc_exclusions"] = ["clearance|1|2"]
        f = rules_dq.dq01_severities(pro)
        self.assertEqual([x.where for x in f], ["pcb:drc_exclusions"])

    def test_required_keys_file_is_read_and_not_empty(self) -> None:
        keys = rules_dq.required_drc_keys()
        self.assertGreater(len(keys), 50)
        self.assertEqual(len(keys), len(set(keys)))

    def test_missing_severity_tables_fail(self) -> None:
        f = rules_dq.dq01_severities({})
        self.assertEqual(sorted(x.where for x in f), ["erc", "pcb"])


class Dq02Tests(unittest.TestCase):
    def test_values_at_the_floor_pass(self) -> None:
        self.assertEqual(rules_dq.dq02_setting_floors(good_pro(), DEFAULT), [])

    def test_value_below_the_floor_fails(self) -> None:
        pro = good_pro()
        pro["board"]["design_settings"]["rules"]["min_silk_clearance"] = 0.0
        f = rules_dq.dq02_setting_floors(pro, DEFAULT)
        self.assertEqual([x.where for x in f], ["min_silk_clearance"])

    def test_missing_setting_fails(self) -> None:
        pro = good_pro()
        del pro["board"]["design_settings"]["rules"]["min_clearance"]
        f = rules_dq.dq02_setting_floors(pro, DEFAULT)
        self.assertEqual([x.message for x in f], ["setting is missing"])

    def test_stricter_value_passes(self) -> None:
        pro = good_pro()
        pro["board"]["design_settings"]["rules"]["min_clearance"] = 0.2
        self.assertEqual(rules_dq.dq02_setting_floors(pro, DEFAULT), [])


class Dq03Tests(unittest.TestCase):
    def test_missing_file_fails(self) -> None:
        self.assertEqual(len(rules_dq.dq03_dru_floors(None, DEFAULT)), 1)
        self.assertEqual(len(rules_dq.dq03_dru_floors(Path("/nonexistent.kicad_dru"), DEFAULT)), 1)

    def test_strict_file_passes(self) -> None:
        self.assertEqual(rules_dq.dq03_dru_floors(STRICT, DEFAULT), [])

    def test_loose_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = write(
                Path(tmp) / "x.kicad_dru",
                '(version 1)\n(rule "a" (constraint annular_width (min 0.1mm)))\n',
            )
            f = rules_dq.dq03_dru_floors(p, DEFAULT)
        self.assertEqual([x.where for x in f], ["a"])


class Dq05Tests(unittest.TestCase):
    @staticmethod
    def _known(**ceilings: int) -> dict[str, Any]:
        allow = {k: {"max": v, "reason": "x"} for k, v in ceilings.items()}
        return {"drc": {"p": {"strict_allow": allow}}}

    @staticmethod
    def _report(**counts: int) -> dict[str, Any]:
        items = [{"type": k, "severity": "error"} for k, n in counts.items() for _ in range(n)]
        return {"violations": items, "unconnected_items": [], "ignored_checks": 0}

    def test_ceiling_at_or_below_the_observed_count_passes(self) -> None:
        f = rules_dq.dq05_waiver_ratchet(self._known(a=4), "p", self._report(a=4))
        self.assertEqual(f, [])
        f = rules_dq.dq05_waiver_ratchet(self._known(a=3), "p", self._report(a=4))
        self.assertEqual(f, [])

    def test_ceiling_above_the_observed_count_fails(self) -> None:
        f = rules_dq.dq05_waiver_ratchet(self._known(a=14, b=1), "p", self._report(a=4, b=1))
        self.assertEqual([x.where for x in f], ["a"])
        self.assertIn("14 is above the 4", f[0].message)

    def test_class_not_in_the_report_has_ceiling_zero(self) -> None:
        f = rules_dq.dq05_waiver_ratchet(self._known(a=1, b=0), "p", self._report())
        self.assertEqual([x.where for x in f], ["a"])

    def test_ignored_checks_count_as_a_class(self) -> None:
        report = {"violations": [], "ignored_checks": [{"x": 1}]}
        f = rules_dq.dq05_waiver_ratchet(self._known(ignored_checks=1), "p", report)
        self.assertEqual(f, [])
        f = rules_dq.dq05_waiver_ratchet(self._known(ignored_checks=2), "p", report)
        self.assertEqual(len(f), 1)

    def test_no_report_or_unknown_profile_is_not_run(self) -> None:
        with self.assertRaises(RuleNotRunError):
            rules_dq.dq05_waiver_ratchet(self._known(a=1), "p", None)
        with self.assertRaises(RuleNotRunError):
            rules_dq.dq05_waiver_ratchet(self._known(a=1), "other", self._report(a=1))


class Dq06Tests(unittest.TestCase):
    def _case(
        self,
        layers: int,
        count: int,
        adr: bool,
        evidence: str | None,
        ev_dir: str = "docs/verification/reports",
    ) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "docs" / "decisions").mkdir(parents=True)
            if adr:
                (root / "docs" / "decisions" / "ADR-0020-layers.md").write_text("x")
            ev_path: str | None = None
            if evidence is not None:
                (root / ev_dir).mkdir(parents=True, exist_ok=True)
                (root / ev_dir / "trial.md").write_text(evidence)
                ev_path = f"{ev_dir}/trial.md"
            b = PcbBuilder(layers=tuple(["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"][:layers]))
            board = pcb.load(write(root / "t.kicad_pcb", b.text()))
            policy = make_policy(
                root,
                layers={
                    "count": count,
                    "adr": "ADR-0020",
                    "board_file": "hw/kicad/board/busy_light.kicad_pcb",
                    "two_layer_evidence": ev_path,
                },
            )
            return [f.where for f in rules_dq.dq06_layer_evidence(board, policy, root)]

    def test_four_layers_with_adr_and_trial_of_the_board_pass(self) -> None:
        self.assertEqual(
            self._case(
                4, 4, True, "two-layer trial of hw/kicad/board/busy_light.kicad_pcb: result"
            ),
            [],
        )

    def test_missing_trial_adr_or_board_name_fail(self) -> None:
        self.assertEqual(self._case(4, 4, True, None), ["evidence"])
        self.assertEqual(self._case(4, 4, False, "hw/kicad/board/busy_light.kicad_pcb"), ["adr"])
        self.assertEqual(self._case(4, 4, True, "trial of the older spike board"), ["evidence"])

    def test_layer_count_must_equal_the_policy(self) -> None:
        self.assertEqual(self._case(4, 2, True, "hw/kicad/board/busy_light.kicad_pcb"), ["layers"])

    def test_the_board_file_must_be_a_whole_path(self) -> None:
        """Plan 20: DQ-06 ties the evidence to the board file (the profile name is gone)."""
        self.assertEqual(
            self._case(4, 4, True, "hw/kicad/board/busy_light.kicad_pcb.bak: result"), ["evidence"]
        )
        self.assertEqual(
            self._case(4, 4, True, "old/hw/kicad/board/busy_light.kicad_pcb: result"), ["evidence"]
        )
        self.assertEqual(
            self._case(4, 4, True, "trial of hw/kicad/board/busy_light.kicad_pcb."), []
        )
        self.assertEqual(
            self._case(4, 4, True, "trial of hw/kicad/board/busy_light.kicad_pcb, result"), []
        )

    def test_evidence_outside_the_report_folder_fails(self) -> None:
        self.assertEqual(
            self._case(4, 4, True, "hw/kicad/board/busy_light.kicad_pcb", ev_dir="elsewhere"),
            ["evidence"],
        )

    def test_two_layers_need_no_trial(self) -> None:
        self.assertEqual(self._case(2, 2, True, None), [])


def dq07(b: PcbBuilder) -> list[str]:
    with tempfile.TemporaryDirectory() as tmp:
        board = pcb.load(write(Path(tmp) / "t.kicad_pcb", b.text()))
        return sorted(f"{f.where}: {f.message}" for f in rules_dq.dq07_silk_refs(board))


class Dq07Tests(unittest.TestCase):
    def _board(self) -> PcbBuilder:
        b = PcbBuilder()
        b.footprint("R1", 0, 0, [("1", 0, 0, "A")])
        b.footprint("C3", 5, 0, [("1", 0, 0, "A")])
        b.footprint("U9", 9, 0, [("1", 0, 0, "A")])
        b.parts.append(board_text())  # busy-light ${HW_REV}
        return b

    def test_identity_text_and_reference_fields_pass(self) -> None:
        self.assertEqual(dq07(self._board()), [])

    def test_free_texts_equal_to_a_reference_fail(self) -> None:
        b = self._board()
        b.parts += [
            board_text("R1", layer="F.SilkS"),
            board_text(" r1 ", layer="F.SilkS"),
            board_text("C3", kind="gr_text_box"),
            board_text("R1", layer="F.Fab"),
        ]
        b.footprint("D1", 20, 0, [("1", 0, 0, "A")], user_texts=(("U9", "F.SilkS"),))
        self.assertEqual(len(dq07(b)), 4)

    def test_reference_variable_expands_to_the_owner(self) -> None:
        b = self._board()
        b.footprint("D2", 20, 0, [("1", 0, 0, "A")], user_texts=(("${REFERENCE}", "B.SilkS"),))
        self.assertEqual(len(dq07(b)), 1)
        b = self._board()
        b.footprint("D3", 20, 0, [("1", 0, 0, "A")], user_texts=(("${REFERENCE}", "F.Fab"),))
        self.assertEqual(dq07(b), [])


class StoredBoardTests(unittest.TestCase):
    """Invariants of the stored project files. The live finding counts are in the dated baseline
    report, not here: a board revision that fixes a finding must not turn a test red."""

    def test_the_stored_files_exist(self) -> None:
        # A missing file is a failure here, never a skip (a skip in CI is a test that did not run).
        for path in (PRO, DRU, STRICT):
            self.assertTrue(path.is_file(), path)

    def test_the_project_file_states_every_required_severity_key(self) -> None:
        pro = json.loads(PRO.read_text(encoding="utf-8"))
        missing = [
            f for f in rules_dq.dq01_severities(pro, rules_dq.required_drc_keys())
            if "missing" in f.message
        ]  # fmt: skip
        self.assertEqual(missing, [])

    def test_setting_findings_name_floor_keys_only(self) -> None:
        pro = json.loads(PRO.read_text(encoding="utf-8"))
        for f in rules_dq.dq02_setting_floors(pro, DEFAULT):
            self.assertIn(f.where, DEFAULT.floors)

    def test_the_strict_rule_file_meets_its_own_floors(self) -> None:
        self.assertEqual(rules_dq.dq03_dru_floors(STRICT, DEFAULT), [])

    def test_good_pro_is_not_changed_by_the_checks(self) -> None:
        pro = good_pro()
        before = copy.deepcopy(pro)
        rules_dq.dq01_severities(pro)
        rules_dq.dq02_setting_floors(pro, DEFAULT)
        self.assertEqual(pro, before)


if __name__ == "__main__":
    unittest.main()
