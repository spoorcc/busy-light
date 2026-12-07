# SPDX-License-Identifier: Apache-2.0
"""Plan 18 S0: the golden-output recorder normalises old paths and compares records item by item."""

import json
from pathlib import Path

import golden_hw


def test_normalise_maps_the_old_paths_and_the_old_stem() -> None:
    spike = "spike" + "-gate"
    stem = "busy_light_" + "spike"
    text = f"hw/kicad/{spike}/board-p1/{stem}.kicad_pcb hw/kicad/{spike}/src/x.py"
    text += f" hw/kicad/{spike}/tests/a.py"
    want = "hw/kicad/board/busy_light.kicad_pcb hw/kicad/gen/x.py hw/kicad/tests/a.py"
    assert golden_hw.normalise(text) == want


def test_the_same_output_under_both_layouts_has_one_digest() -> None:
    old = "(title busy_light_" + "spike) hw/kicad/" + "spike-gate/src/pcb_full.py"
    new = "(title busy_light) hw/kicad/gen/pcb_full.py"
    assert golden_hw.digest_text(old) == golden_hw.digest_text(new)


def test_one_changed_byte_is_a_difference() -> None:
    assert golden_hw.digest_text("abc") != golden_hw.digest_text("abd")


def test_compare_reports_equal_diff_and_one_sided_keys() -> None:
    lines = golden_hw.compare({"a": "1", "b": "2", "c": "3"}, {"a": "1", "b": "9", "d": "4"})
    assert lines == ["EQUAL a", "DIFF b: 2 != 9", "ONLY-A c", "ONLY-B d"]


def test_pytest_summary_takes_the_last_count_line() -> None:
    out = "....\n==== 3 failed, 830 passed, 2 skipped in 12.34s ====\n"
    assert golden_hw.pytest_summary(out) == "3 failed, 830 passed, 2 skipped"
    line = "857 passed, 1 warning, 11 subtests passed in 18.40s\n"
    assert golden_hw.pytest_summary(line) == "857 passed, 1 warning, 11 subtests passed"
    assert (
        golden_hw.pytest_summary("..\n830 passed, 1 skipped in 9.1s\n") == "830 passed, 1 skipped"
    )
    assert golden_hw.pytest_summary("no summary") == ""


def test_compare_mode_exit_codes(tmp_path: Path) -> None:
    a = tmp_path / "a"
    b = tmp_path / "b"
    a.mkdir()
    b.mkdir()
    (a / "golden.json").write_text(json.dumps({"x": "1"}), encoding="utf-8")
    (b / "golden.json").write_text(json.dumps({"x": "1"}), encoding="utf-8")
    assert golden_hw.main(["compare", str(a), str(b)]) == 0
    (b / "golden.json").write_text(json.dumps({"x": "2"}), encoding="utf-8")
    assert golden_hw.main(["compare", str(a), str(b)]) == 1
    usage_error = 2
    assert golden_hw.main(["bogus"]) == usage_error


def test_unordered_digest_ignores_item_order_and_uuids(tmp_path: Path) -> None:
    a = tmp_path / "a.kicad_pcb"
    b = tmp_path / "b.kicad_pcb"
    a.write_text('(x 1)\n(uuid "aaa")\n(y 2)\n', encoding="utf-8")
    b.write_text('(y 2)\n(uuid "bbb")\n(x 1)\n', encoding="utf-8")
    assert golden_hw.digest_unordered(a) == golden_hw.digest_unordered(b)
    b.write_text("(y 3)\n(x 1)\n", encoding="utf-8")
    assert golden_hw.digest_unordered(a) != golden_hw.digest_unordered(b)


def test_the_s2_names_map_to_the_plain_names() -> None:
    s2 = "hw/kicad/" + "v0/busy_light_" + "v0.kicad_pro"
    assert golden_hw.normalise(s2) == "hw/kicad/board/busy_light.kicad_pro"
