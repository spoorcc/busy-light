# SPDX-License-Identifier: Apache-2.0
"""Plan 13 annex C: gate-only files are frozen at S4 (kept, running against `r58`) and deleted at
plan 11 S6 on the owner's word. Each carries a dated header; this test keeps the header in place and
keeps the tests of the frozen models in the tree."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SPIKE = ROOT / "hw" / "kicad" / "spike-gate"
HEADER = "HISTORICAL (frozen 2026-12-06, plan 13 S4): describes the profile r58 gate"
FROZEN = (
    SPIKE / "sim" / "readback_margin.py",
    SPIKE / "sim" / "gate_rework_levels.py",
    SPIKE / "sim" / "sw005_holdoff_timing.py",
    SPIKE / "src" / "gen_gate.py",
    SPIKE / "src" / "check_gate.py",
    SPIKE / "run_gate.sh",
    ROOT / "hw" / "sim" / "scripts" / "amendment2_numbers.py",
    ROOT / "hw" / "sim" / "scripts" / "ilim_switch_leakage.py",
)
# Not gate-only: ilim_steps.py keeps the U7 limit model (annex C, RV-024 12-TD-4).
KEPT_UNFROZEN = (SPIKE / "sim" / "ilim_steps.py",)
FROZEN_TESTS = (
    SPIKE / "tests" / "test_readback_margin.py",
    SPIKE / "tests" / "test_gate_rework_levels.py",
    SPIKE / "tests" / "test_sw005_holdoff_timing.py",
    SPIKE / "tests" / "test_gate_logic.py",
    ROOT / "hw" / "sim" / "scripts" / "test_amendment2_numbers.py",
    ROOT / "hw" / "sim" / "scripts" / "test_ilim_switch_leakage.py",
)


def test_every_frozen_gate_file_carries_the_dated_header() -> None:
    for path in FROZEN:
        head = path.read_text(encoding="utf-8")[:700]
        assert HEADER in head, path.name


def test_the_header_names_the_deletion_rule() -> None:
    for path in FROZEN:
        head = path.read_text(encoding="utf-8")[:900]
        assert "plan 11 S6" in head, path.name


def test_ilim_steps_is_not_frozen() -> None:
    for path in KEPT_UNFROZEN:
        assert HEADER not in path.read_text(encoding="utf-8")[:700], path.name


def test_tests_of_the_frozen_models_stay_in_the_tree() -> None:
    assert [p.name for p in FROZEN_TESTS if not p.exists()] == []
