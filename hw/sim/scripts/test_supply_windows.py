# SPDX-License-Identifier: Apache-2.0
"""PC-1 (plan 34): the new input circuit passes, the board with the zener fails."""

import load_switch as ls
import pytest
import supply_windows as sw


def test_the_new_circuit_has_no_finding() -> None:
    assert sw.findings(sw.NEW) == []
    assert sw.main([]) == 0


def test_the_present_board_fails_at_the_supply_of_u1() -> None:
    found = sw.findings(sw.PRESENT)
    assert found
    assert all(f.startswith("U1 (VDD_U1)") and "minimum" in f for f in found)
    assert sw.main(["--present"]) == 1


def test_a_voltage_above_the_maximum_is_a_finding() -> None:
    def high(v: float, i: float) -> dict[str, float]:
        return {**sw.NEW(v, i), "+3V3": 3.7}

    assert any("U9" in f and "maximum" in f for f in sw.findings(high))


def test_the_zener_model_meets_its_two_datasheet_points() -> None:
    assert sw.zener_low_v(5e-3) == pytest.approx(4.8)
    assert sw.zener_low_v(1e-3) == pytest.approx(4.8 - 60 * 4e-3)
    assert sw.zener_low_v(0.5e-3) < sw.zener_low_v(1e-3)


def test_the_supply_of_u1_is_the_one_of_load_switch() -> None:
    assert sw.NEW(4.75, ls.I_LOAD_A)["VDD_U1"] == pytest.approx(ls.vdd_u1(4.75))


def test_every_window_names_a_net_of_both_circuits() -> None:
    for circuit in (sw.NEW, sw.PRESENT):
        assert {w.net for w in sw.WINDOWS} <= set(circuit(5.0, 0.0))
