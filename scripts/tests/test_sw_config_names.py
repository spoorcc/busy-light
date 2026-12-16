# SPDX-License-Identifier: Apache-2.0
"""Plan 25 S2 (TC-325, SYS-048 (3)): the firmware carries the product name Lumnal."""

from pathlib import Path

import check_product_name as cpn
import pytest

OLD_SYMBOL = "CONFIG_BUSY" + "_LIGHT_"
BUILD_CONFIGS = sorted((cpn.ROOT / "build").glob("**/zephyr/.config"))


def test_sw_has_no_former_product_name() -> None:
    assert [str(f) for f in cpn.check(cpn.ROOT, ["sw"])] == []


@pytest.mark.skipif(not BUILD_CONFIGS, reason="NOT RUN: no firmware build under build/")
def test_generated_config_uses_the_new_symbols() -> None:
    for config in BUILD_CONFIGS:
        text = Path(config).read_text(encoding="utf-8")
        assert "CONFIG_LUMNAL_" in text, config
        assert OLD_SYMBOL not in text, config
