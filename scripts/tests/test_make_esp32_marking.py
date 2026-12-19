# SPDX-License-Identifier: Apache-2.0
"""Module marking texture: the specification identifier and the printed fields follow the PDF."""

from pathlib import Path
from typing import Any

import make_esp32_marking as mm
import pytest
from PIL import Image


def test_spec_identifier_mass_production_forms() -> None:
    # PDF section 2.1: "XXN4: 4 MB flash and no PSRAM"
    assert mm.spec_identifier(4, "N") == "XXN4"
    assert mm.spec_identifier(4, "H") == "XXH4"
    assert mm.spec_identifier(2, "N", status="MN") == "MNN2"


@pytest.mark.parametrize("flash", [3, 6, 64, "4"])
def test_spec_identifier_rejects_flash_not_in_convention(flash: Any) -> None:
    with pytest.raises(ValueError):
        mm.spec_identifier(flash, "H")


@pytest.mark.parametrize("temperature", ["X", "h", "FH"])
def test_spec_identifier_rejects_temperature_not_in_convention(temperature: Any) -> None:
    with pytest.raises(ValueError):
        mm.spec_identifier(4, temperature)


def test_spec_identifier_rejects_npi_status() -> None:
    # E1, D2, P3 mark NPI products; this module is mass production
    with pytest.raises(ValueError):
        mm.spec_identifier(4, "H", status="E1")


def test_repository_variant_gives_its_identifier() -> None:
    # sourcing/avl/esp32-c3-mini-1.yaml and decision D102: ESP32-C3-MINI-1-H4X (4 MB, 105 degC)
    assert mm.spec_from_mpn("ESP32-C3-MINI-1-H4X") == "XXH4"
    assert mm.spec_from_mpn("ESP32-C3-MINI-1-N4X") == "XXN4"


def test_spec_from_mpn_rejects_other_names() -> None:
    with pytest.raises(ValueError):
        mm.spec_from_mpn("ESP32-C3-MINI-1U-H4X")


def test_regulatory_fields_in_convention_order() -> None:
    # Fig. 11 lists FCC ID, IC ID, CMIIT ID
    assert mm.REGULATORY_LINES == ("FCC ID:", "IC ID:", "CMIIT ID:")


def test_company_line_is_the_chinese_legal_name() -> None:
    # Fig. 11: Espressif Systems (Shanghai) Co., Ltd, in Chinese
    assert "".join(mm.COMPANY_LINES) == "乐鑫信息科技（上海）股份有限公司"


def test_main_writes_the_texture(tmp_path: Path) -> None:
    out = tmp_path / "marking.png"
    mm.main(str(out))
    with Image.open(out) as img:
        assert img.size == (mm.W, mm.H)
