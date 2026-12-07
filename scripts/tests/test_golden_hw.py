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


# ---- plan 20 S0: the frozen, forward-compatible tool


def test_the_plan_20_rename_table_maps_the_file_names() -> None:
    text = "scripts/fab_p1.sh tests/data/full-r58r8.net test_rev8_room.py rev8_room.py"
    text += " images/p1-pcb.png"
    want = "scripts/fab.sh tests/data/board.net test_proximity_room.py proximity_room.py"
    want += " images/board-pcb.png"
    assert golden_hw.normalise(text) == want


def test_placement_keys_are_stripped() -> None:
    text = json.dumps({"p1": True, "profile": "r58r8", "seed": 3})
    assert json.loads(golden_hw.json_without(text)) == {"seed": 3}
    assert golden_hw.json_without(text) == golden_hw.json_without(json.dumps({"seed": 3}))


def test_the_layout_report_identity_is_masked() -> None:
    a = golden_hw.mask_layout_report(json.dumps({"rules": [], "board": "x", "revision": "g1"}))
    b = golden_hw.mask_layout_report(json.dumps({"rules": [], "board": "y", "revision": "g2"}))
    assert a == b
    assert "board" not in golden_hw.mask_layout_report(json.dumps({"rules": []}))


def test_mask_hides_paths_dates_and_durations(tmp_path: Path) -> None:
    text = f"{tmp_path}/x.json at 2026-12-07T14:00:01Z took 1.5 s"
    assert golden_hw.mask(text, tmp_path) == "<path>/x.json at <time> took <t>"


def _tree(tmp_path: Path, mech: str, rules: str, marker: bool) -> Path:
    gen = tmp_path / "hw" / "kicad" / "gen"
    gen.mkdir(parents=True)
    (gen / "mech_outline.py").write_text(mech, encoding="utf-8")
    (gen / "pcb_rules.py").write_text(rules, encoding="utf-8")
    line = '    "r58: old profile",\n' if marker else ""
    (tmp_path / "pyproject.toml").write_text(f"markers = [\n{line}]\n", encoding="utf-8")
    return gen


def test_the_tree_features_are_detected(tmp_path: Path) -> None:
    old = _tree(
        tmp_path / "old",
        "PROFILES: dict[str, int] = {}\n",
        "def write_dru(path, layers=4, silk_waiver=None, profile=None):\n    pass\n",
        marker=True,
    )
    new = _tree(
        tmp_path / "new",
        "R_PCB = 29.25\n",
        "def write_dru(path, layers=4, silk_waiver=None):\n    pass\n",
        marker=False,
    )
    assert golden_hw.has_profiles(old)
    assert not golden_hw.has_profiles(new)
    assert golden_hw.write_dru_has_profile(old)
    assert not golden_hw.write_dru_has_profile(new)
    assert golden_hw.has_r58_marker(tmp_path / "old")
    assert not golden_hw.has_r58_marker(tmp_path / "new")


def test_the_netlist_is_read_under_either_name(tmp_path: Path) -> None:
    data = tmp_path / "data"
    data.mkdir()
    lay = golden_hw.Layout(tmp_path, tmp_path, tmp_path, "busy_light", data)
    (data / "full-r58r8.net").write_text("x", encoding="utf-8")
    assert golden_hw.netlist(lay).name == "full-r58r8.net"
    (data / "board.net").write_text("x", encoding="utf-8")
    assert golden_hw.netlist(lay).name == "board.net"


def test_skip_lines_drop_line_numbers_and_ids_are_collected() -> None:
    out = "SKIPPED [2] tests/test_a.py:41: no kicad-cli\nx\nSKIPPED [1] tests/test_b.py:7: slow\n"
    assert golden_hw.skip_lines(out) == [
        "SKIPPED [1] tests/test_b.py: slow",
        "SKIPPED [2] tests/test_a.py: no kicad-cli",
    ]
    collected = "tests/test_a.py::A::test_x\ntests/test_a.py::test_y\n\n2 tests collected in 0.1s\n"
    assert golden_hw.collected_ids(collected) == [
        "tests/test_a.py::A::test_x",
        "tests/test_a.py::test_y",
    ]


def _record(folder: Path, digests: dict[str, str], ids: dict[str, list[str]]) -> Path:
    rec = golden_hw.Record()
    rec.digests.update(digests)
    for key, values in ids.items():
        rec.text(key, "\n".join(values) + "\n", raw=True)
    rec.write(folder)
    return folder


def test_compare_ids_through_the_map(tmp_path: Path) -> None:
    a = _record(tmp_path / "a", {"x": "1"}, {"pytest.ids.hw": ["t::a", "t::b", "t::c"]})
    b = _record(tmp_path / "b", {"x": "1"}, {"pytest.ids.hw": ["t::a", "u::b", "t::d"]})
    m = tmp_path / "map.tsv"
    m.write_text(
        "# step map\npytest.ids.hw\tt::b\tu::b\npytest.ids.hw\tt::c\t-\npytest.ids.hw\t-\tt::d\n",
        encoding="utf-8",
    )
    assert golden_hw.compare_dirs(a, b, m) == ["EQUAL pytest.ids.hw (ids, 3 map lines)", "EQUAL x"]
    lines = golden_hw.compare_dirs(a, b, None)
    assert lines[0].startswith("DIFF pytest.ids.hw: unexplained in B: t::d")


def test_an_item_only_on_one_side_must_be_explained_in_full(tmp_path: Path) -> None:
    ids = {"pytest.ids.hw": ["t::a"], "pytest.ids.hw-r58": ["t::a", "t::r"]}
    a = _record(tmp_path / "a", {}, ids)
    b = _record(tmp_path / "b", {}, {"pytest.ids.hw": ["t::a"]})
    m = tmp_path / "map.tsv"
    m.write_text("pytest.ids.hw-r58\tt::a\t-\n", encoding="utf-8")
    lines = golden_hw.compare_dirs(a, b, m)
    assert "DIFF pytest.ids.hw-r58: unexplained in A: t::r" in lines
    m.write_text("pytest.ids.hw-r58\tt::a\t-\npytest.ids.hw-r58\tt::r\t-\n", encoding="utf-8")
    assert golden_hw.compare_dirs(a, b, m) == [
        "EQUAL pytest.ids.hw (ids, 0 map lines)",
        "EQUAL pytest.ids.hw-r58 (ids, 2 map lines)",
    ]


def test_a_map_line_for_a_missing_id_and_a_bad_line_are_errors(tmp_path: Path) -> None:
    out = golden_hw.compare_ids("k", {"a"}, {"a"}, [("zz", "-")])
    assert out == ["DIFF k: map removes an id that is not there: zz"]
    bad = tmp_path / "bad.tsv"
    bad.write_text("pytest.ids.hw\tonly-two\n", encoding="utf-8")
    try:
        golden_hw.read_id_map(bad)
    except ValueError as exc:
        assert "bad.tsv:1" in str(exc)
    else:
        raise AssertionError("a bad map line must raise")


def test_not_run_on_both_sides_is_not_run_and_on_one_side_a_diff() -> None:
    nr = "NOT RUN (freecad)"
    assert golden_hw.compare({"m": nr}, {"m": nr}) == ["NOT RUN m"]
    assert golden_hw.compare({"m": nr}, {"m": "abc"})[0].startswith("DIFF m")


def test_compare_mode_prints_a_text_diff_and_not_run_passes(tmp_path: Path, capsys) -> None:  # type: ignore[no-untyped-def]
    a = tmp_path / "a"
    b = tmp_path / "b"
    for folder, text in ((a, "line 1\nline 2\n"), (b, "line 1\nline 3\n")):
        rec = golden_hw.Record()
        rec.text("fab/fab_check.txt", text)
        rec.not_run("ci_mech.txt", "freecad")
        rec.write(folder)
    assert golden_hw.main(["compare", str(a), str(b)]) == 1
    out = capsys.readouterr().out
    assert "NOT RUN ci_mech.txt" in out
    assert "-line 2" in out and "+line 3" in out
    usage = 2
    assert golden_hw.main(["compare", str(a), str(b), "--id-map"]) == usage
