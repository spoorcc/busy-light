"""Tests for orientation_sensor_i2c.py (plan 30 step 2, HW-011)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import orientation_sensor_i2c as m  # noqa: E402


# ---  rise time ----------------------------------------------------------------------------------------------------
def test_rise_time_at_board_budget_passes():
    assert m.rise_time(m.CB_BOARD) == pytest.approx(0.8473 * 4700 * 50e-12)
    assert m.rise_time(m.CB_BOARD) < m.TR_LIMIT_FAST


def test_largest_bus_capacitance_for_4k7_is_about_75_pf():
    assert m.max_bus_capacitance() == pytest.approx(75.3e-12, rel=0.01)


def test_ten_kohm_example_fails_at_board_budget():
    # the datasheet example value (LIS2DW12.i2c_pullup_example) is not an option for this board (plan 4.4)
    assert m.rise_time(m.CB_BOARD, 10_000.0) > m.TR_LIMIT_FAST


# ---  bus current --------------------------------------------------------------------------------------------------
def test_line_current_low_is_3v3_over_4k7():
    assert m.line_current_low() == pytest.approx(3.3 / 4700)  # 0.70 mA, finding F4


def test_poll_ceiling_keeps_bound_within_budget():
    f = m.poll_ceiling()
    assert m.average_current(f) == pytest.approx(m.BUDGET_I)
    assert 600 < f < 750  # about 678 Hz with the assumed 210 us transaction


def test_average_at_100_hz_is_within_budget():
    assert m.average_current(100.0) < m.BUDGET_I


def test_transaction_time_is_210_us_at_400_khz():
    assert m.transaction_time() == pytest.approx(84 / 400_000)


# ---  back-drive, netlist -----------------------------------------------------------------------------------------
REAL_NETLIST = m.DEFAULT_NETLIST


@pytest.fixture(scope="module")
def nets():
    return m.load_nets(REAL_NETLIST)


def test_real_netlist_has_the_planned_nodes_only(nets):
    results = m.backdrive_check(nets)
    assert results[0].passed is True, results[0].note


def test_real_netlist_ties_sensor_and_pull_ups_to_3v3(nets):
    results = m.backdrive_check(nets)
    assert results[1].passed is True, results[1].note


def test_regulator_is_the_only_power_source_on_3v3(nets):
    sources = {(n.ref, n.pin) for n in nets["+3V3"] if n.pintype in ("output", "power_out")}
    assert sources == {("U8", "5")}


def test_extra_node_on_sda_is_reported(tmp_path):
    text = REAL_NETLIST.read_text(encoding="utf-8")
    # add a node to the SDA net: a pin that is not in the plan
    extra = (
        '\t\t\t(node\n\t\t\t\t(ref "U2")\n\t\t\t\t(pin "1")\n\t\t\t\t(pintype "input")\n\t\t\t)\n'
    )
    marker = '(name "/I2C_SDA")'
    idx = text.index(marker)
    end = text.index("\n\t\t)\n", idx)
    doctored = tmp_path / "doctored.net"
    doctored.write_text(text[:end] + extra + text[end:], encoding="utf-8")
    results = m.backdrive_check(m.load_nets(doctored))
    assert results[0].passed is False
    assert "I2C_SDA: U2.1" in results[0].note


def test_missing_sensor_pin_is_reported(tmp_path):
    text = REAL_NETLIST.read_text(encoding="utf-8")
    idx = text.index('(name "/I2C_SCL")')
    block_end = text.index("\n\t\t)\n", idx)
    block = text[idx:block_end]
    patched = block.replace('(ref "U17")\n\t\t\t\t(pin "1")', '(ref "U17")\n\t\t\t\t(pin "99")', 1)
    assert patched != block
    doctored = tmp_path / "doctored.net"
    doctored.write_text(text[:idx] + patched + text[block_end:], encoding="utf-8")
    results = m.backdrive_check(m.load_nets(doctored))
    assert results[0].passed is False
    assert "I2C_SCL: U17.1 missing" in results[0].note


def test_back_drive_bounds():
    assert m.backdrive_check(m.load_nets(REAL_NETLIST))[3].value == "0.57 mA per line"
    assert m.backdrive_check(m.load_nets(REAL_NETLIST))[4].value == "10 mA"


# --- whole run -------------------------------------------------------------------------------------------------------
def test_run_passes_on_the_real_netlist():
    results = m.run(REAL_NETLIST)
    assert all(r.passed is not False for r in results)


def test_main_exit_code_zero_on_real_netlist(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["orientation_sensor_i2c.py", "--netlist", str(REAL_NETLIST)])
    assert m.main() == 0
    assert "not released" in capsys.readouterr().out
