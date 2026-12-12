# SPDX-License-Identifier: Apache-2.0
"""Plan 18 S2: the project rename changes only the three file-name fields of a .kicad_pro."""

import json
from pathlib import Path

import hw_rename_project as hrp
import pytest

PRO = """{
  "board": {
    "design_settings": {"x": 1}
  },
  "meta": {
    "filename": "old_stem.kicad_pro",
    "version": 3
  },
  "schematic": {
    "top_level_sheets": [
      {
        "filename": "old_stem.kicad_sch",
        "name": "old_stem",
        "uuid": "u-1"
      }
    ]
  }
}
"""


def test_only_the_three_fields_change() -> None:
    out = hrp.rename(PRO, "old_stem", "new_stem")
    a = PRO.splitlines()
    b = out.splitlines()
    changed = [(x, y) for x, y in zip(a, b, strict=True) if x != y]
    assert changed == [
        ('    "filename": "old_stem.kicad_pro",', '    "filename": "new_stem.kicad_pro",'),
        ('        "filename": "old_stem.kicad_sch",', '        "filename": "new_stem.kicad_sch",'),
        ('        "name": "old_stem",', '        "name": "new_stem",'),
    ]
    assert json.loads(out)["schematic"]["top_level_sheets"][0]["uuid"] == "u-1"


def test_a_project_of_another_stem_is_refused() -> None:
    with pytest.raises(ValueError, match="unexpected file-name fields"):
        hrp.rename(PRO, "other", "new_stem")


def test_main_rewrites_the_file_and_reports_errors(tmp_path: Path) -> None:
    pro = tmp_path / "p.kicad_pro"
    pro.write_text(PRO, encoding="utf-8")
    assert hrp.main([str(pro), "old_stem", "new_stem"]) == 0
    assert '"name": "new_stem"' in pro.read_text(encoding="utf-8")
    assert hrp.main([str(pro), "old_stem", "x"]) == 1
    usage_error = 2
    assert hrp.main([str(pro)]) == usage_error


def test_the_stored_project_has_the_expected_shape() -> None:
    """The real project file parses and names one stem in all three fields (before or after S2)."""
    root = Path(__file__).resolve().parents[2]
    pros = sorted(root.glob("hw/kicad/**/*.kicad_pro"))
    pros = [p for p in pros if "/tests/data/" not in str(p)]
    assert pros
    for p in pros:
        fields = hrp._fields(json.loads(p.read_text(encoding="utf-8")))
        assert fields == [f"{p.stem}.kicad_pro", f"{p.stem}.kicad_sch", p.stem], p
