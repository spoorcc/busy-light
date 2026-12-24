# SPDX-License-Identifier: Apache-2.0
"""The model behind docs/verification/reports/analysis-flash-limit.md (SYS-057)."""

from __future__ import annotations

import analysis_flash_limit as fl
import pytest

LIMIT = 6


def test_linear_light() -> None:
    assert fl.linear(0) == 0
    assert fl.linear(255) == pytest.approx(1)
    assert fl.linear(0x33) == pytest.approx(0.0331, abs=1e-4)


def test_the_ratio_is_the_michelson_contrast_of_the_recommendation() -> None:
    low, high = 160.0, 180.0
    assert (high - low) / (high + low) == pytest.approx(1 / 17)
    assert fl.ratio(low, high)
    assert not fl.ratio(low, 179.0)


@pytest.mark.parametrize(("period_ms", "want"), [(1000, 2), (500, 4), (360, 6), (334, 6)])
def test_a_flash_is_two_changes(period_ms: int, want: int) -> None:
    assert fl.worst(fl.blink(period_ms, 0, 1), fl.annex) == want
    assert fl.worst(fl.blink(period_ms, 0, 1), fl.ratio) == want


def test_a_dim_fast_blink_is_missed_by_the_annex_rule() -> None:
    values = fl.blink(100, 0, fl.linear(0x33))
    assert fl.worst(values, fl.annex) == 0
    assert fl.worst(values, fl.ratio) > LIMIT


def test_steady_light_and_one_slow_rise_do_not_count() -> None:
    assert fl.worst([0.5] * 100, fl.ratio) == 0
    assert fl.worst([i / 100 for i in range(100)], fl.ratio) == 1


def test_the_report_has_every_case(capsys: pytest.CaptureFixture[str]) -> None:
    assert fl.main() == 0
    assert "#333333, period 100 ms" in capsys.readouterr().out
