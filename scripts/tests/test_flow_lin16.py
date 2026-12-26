# SPDX-License-Identifier: Apache-2.0
"""The table of linear light (T41, SYS-057): the stored header is current, and known values hold."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import flow_lin16
import pytest


def test_the_stored_table_is_the_output_of_the_script(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert flow_lin16.main(["--check"]) == 0
    other = tmp_path / "flow_lin16.h"
    other.write_text(flow_lin16.text().replace("65535U", "65534U"), encoding="utf-8")
    monkeypatch.setattr(flow_lin16, "HEADER", other)
    assert flow_lin16.main(["--check"]) == 1
    assert flow_lin16.main([]) == 0
    assert flow_lin16.main(["--check"]) == 0


def test_known_values() -> None:
    body = flow_lin16.text().split("{", 1)[1].split("}", 1)[0]
    table = [int(v.strip(" \tU")) for v in body.replace("\n", "").split(",") if v.strip()]
    # IEC 61966-2-1: black, the first code, mid grey (21.59 %) and white
    assert (len(table), table[0], table[1], table[128], table[255]) == (256, 0, 20, 14146, 65535)
    assert table == sorted(set(table))
