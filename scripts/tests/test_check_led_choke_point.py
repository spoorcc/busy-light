# SPDX-License-Identifier: Apache-2.0
"""Tests of scripts/check_led_choke_point.py (plan 13 S2): a passing tree, trees that must fail."""

from __future__ import annotations

from pathlib import Path

import check_led_choke_point as clcp
import pytest

REPO = Path(__file__).resolve().parents[2]
DRIVER_H = "void led_driver_send(const struct led_rgb *frame, uint16_t n_led);\n"
LED_OUT_C = '#include "led_driver.h"\nvoid f(void) { led_driver_send(0, 0); }\n'
STUB_C = '#include "led_driver.h"\nvoid led_driver_send(const struct led_rgb *f, uint16_t n) {}\n'
MAIN_C = '#include "power_cap_zephyr.h"\nint main(void) { return 0; }\n'


def make_tree(tmp_path: Path, extra: dict[str, str] | None = None, drop: str = "") -> Path:
    src = tmp_path / "sw/app/src"
    src.mkdir(parents=True)
    files = {
        "led_driver.h": DRIVER_H,
        "led_out.c": LED_OUT_C,
        "led_driver_stub.c": STUB_C,
        "main.c": MAIN_C,
    }
    files.update(extra or {})
    for name, text in files.items():
        if name != drop:
            (src / name).parent.mkdir(parents=True, exist_ok=True)
            (src / name).write_text(text)
    # a test directory that defines the stub is not scanned
    tests = tmp_path / "sw/app/tests/led_out/src"
    tests.mkdir(parents=True)
    (tests / "led_driver_stub.c").write_text(STUB_C)
    (tests / "main.c").write_text('#include "led_driver.h"\n')
    return tmp_path


def check(root: Path) -> int:
    return clcp.main(["--root", str(root)])


def test_the_repository_tree_passes() -> None:
    assert clcp.main(["--root", str(REPO)]) == clcp.EXIT_OK


def test_a_passing_tree(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert check(make_tree(tmp_path)) == clcp.EXIT_OK
    assert "only led_out.c" in capsys.readouterr().out


def test_a_second_includer_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    root = make_tree(
        tmp_path, {"main.c": '#include "led_driver.h"\nint main(void) { return 0; }\n'}
    )
    assert check(root) == clcp.EXIT_VIOLATION
    assert "main.c:1: includes led_driver.h" in capsys.readouterr().err


def test_an_include_with_a_path_or_angle_brackets_fails(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"main.c": "#include <app/led_driver.h>\n"})
    assert check(root) == clcp.EXIT_VIOLATION


def test_the_symbol_named_in_another_file_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make_tree(tmp_path, {"effects.c": "void g(void) { led_driver_send(0, 0); }\n"})
    assert check(root) == clcp.EXIT_VIOLATION
    assert "effects.c:1: names led_driver_send" in capsys.readouterr().err


def test_the_driver_header_missing_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    assert check(make_tree(tmp_path, drop="led_driver.h")) == clcp.EXIT_VIOLATION
    assert "led_driver.h is missing" in capsys.readouterr().err


def test_a_driver_file_outside_the_allowed_names_fails(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"ws2812_driver.c": STUB_C})
    assert check(root) == clcp.EXIT_VIOLATION


def test_a_driver_file_with_an_allowed_name_passes(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"led_driver_ws2812.c": STUB_C})
    assert check(root) == clcp.EXIT_OK


def test_a_header_named_like_a_driver_file_fails(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"led_driver_extra.h": DRIVER_H})
    assert check(root) == clcp.EXIT_VIOLATION


@pytest.mark.parametrize("entry", ["led_strip_update_rgb", "led_strip_update_channels"])
def test_a_zephyr_led_strip_call_in_main_fails(
    tmp_path: Path, entry: str, capsys: pytest.CaptureFixture[str]
) -> None:
    root = make_tree(tmp_path, {"main.c": f"int main(void) {{ {entry}(dev, px, 36); }}\n"})
    assert check(root) == clcp.EXIT_VIOLATION
    assert f"names {entry}" in capsys.readouterr().err


def test_a_call_in_a_nested_folder_fails(tmp_path: Path) -> None:
    root = make_tree(tmp_path, {"anim/pulse.c": "void p(void) { led_driver_send(0, 0); }\n"})
    assert check(root) == clcp.EXIT_VIOLATION


def test_a_comment_may_name_the_symbol(tmp_path: Path) -> None:
    text = "/* only led_out.c calls led_driver_send */\n// led_strip_update_rgb is not used\n"
    assert check(make_tree(tmp_path, {"main.c": text})) == clcp.EXIT_OK


def test_a_comment_marker_in_a_string_does_not_hide_a_call(tmp_path: Path) -> None:
    text = 'void h(void) { puts("http://x"); led_driver_send(0, 0); }\n'
    assert check(make_tree(tmp_path, {"main.c": text})) == clcp.EXIT_VIOLATION


def test_a_longer_name_is_not_the_symbol(tmp_path: Path) -> None:
    text = "void led_driver_send_all(void);\nint my_led_strip_update_rgb;\n"
    assert check(make_tree(tmp_path, {"main.c": text})) == clcp.EXIT_OK


def test_a_missing_source_folder_exits_2(tmp_path: Path) -> None:
    assert check(tmp_path) == clcp.EXIT_MISSING


@pytest.mark.parametrize("call", ["led_out_submit(o, f);", "led_out_set_reference(o, 0);"])
def test_only_the_mux_gives_frames(tmp_path: Path, call: str) -> None:
    code = f"void g(void) {{ {call} }}\n"
    assert check(make_tree(tmp_path / "mux", {"frame_mux.c": code})) == clcp.EXIT_OK
    for number, name in enumerate(["main.c", "flow/flow_fx.c", "sim/panel.c", "led_driver_sim.c"]):
        tree = make_tree(tmp_path / str(number), {name: code})
        assert check(tree) == clcp.EXIT_VIOLATION, name


@pytest.mark.parametrize(
    ("name", "header", "result"),
    [
        ("flow/flow_fx.h", "../led_rgb.h", clcp.EXIT_OK),
        ("flow/flow_fx.h", "../led_out.h", clcp.EXIT_VIOLATION),
        ("flow/deep/x.c", "led_out.h", clcp.EXIT_VIOLATION),
        ("frame_mux.h", "led_out.h", clcp.EXIT_OK),
    ],
)
def test_a_flow_module_knows_colours_only(
    tmp_path: Path, name: str, header: str, result: int
) -> None:
    assert check(make_tree(tmp_path, {name: f'#include "{header}"\n'})) == result
