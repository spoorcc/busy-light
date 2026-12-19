# SPDX-License-Identifier: Apache-2.0
"""Tests of scripts/check_port_boundary.py (ADR-0040, plan 30 step 9)."""

from __future__ import annotations

from pathlib import Path

import check_port_boundary as cpb
import pytest

REPO = Path(__file__).resolve().parents[2]
CLEAN = '#include <stdint.h>\n#include "power_cap.h"\n'


def make_tree(tmp_path: Path, overrides: dict[str, str] | None = None, drop: str = "") -> Path:
    src = tmp_path / "sw/app/src"
    files = {name: CLEAN for name in cpb.CORE_FILES}
    files.update(overrides or {})
    for name, text in files.items():
        if name == drop:
            continue
        (src / name).parent.mkdir(parents=True, exist_ok=True)
        (src / name).write_text(text, encoding="utf-8")
    return src


def test_clean_tree_passes(tmp_path: Path) -> None:
    assert cpb.scan(make_tree(tmp_path)) == []


@pytest.mark.parametrize(
    "line",
    [
        "#include <zephyr/kernel.h>",
        '#include "zephyr/device.h"',
        '#include "power_cap_hw.h"',
        '#include "../power_cap_zephyr.h"',
        '#include "led_driver_stub.h"',
        '#include "app_config.h"',
    ],
)
def test_core_file_with_forbidden_include_fails(tmp_path: Path, line: str) -> None:
    src = make_tree(tmp_path, {"app/power_cap_app.c": line + "\n"})
    problems = cpb.scan(src)
    assert len(problems) == 1
    assert "app/power_cap_app.c:1" in problems[0]


def test_port_header_with_adapter_include_fails(tmp_path: Path) -> None:
    src = make_tree(tmp_path, {"ports/power_state.h": '#include "power_cap_hw.h"\n'})
    assert any("ports/power_state.h:1" in p for p in cpb.scan(src))


def test_domain_file_with_zephyr_include_fails(tmp_path: Path) -> None:
    src = make_tree(tmp_path, {"led_out.c": '#include "led_out.h"\n#include <zephyr/kernel.h>\n'})
    problems = cpb.scan(src)
    assert len(problems) == 1
    assert "led_out.c:2" in problems[0]


def test_comment_may_name_a_forbidden_header(tmp_path: Path) -> None:
    text = "/* not #include <zephyr/kernel.h> here */\n// #include \"power_cap_hw.h\"\n" + CLEAN
    assert cpb.scan(make_tree(tmp_path, {"power_cap.c": text})) == []


def test_string_is_not_an_include(tmp_path: Path) -> None:
    text = 'const char *s = "#include <zephyr/kernel.h>";\n' + CLEAN
    assert cpb.scan(make_tree(tmp_path, {"power_cap.c": text})) == []


def test_missing_core_file_is_reported(tmp_path: Path) -> None:
    src = make_tree(tmp_path, drop="app/power_cap_app.h")
    assert cpb.scan(src) == ["core file missing: app/power_cap_app.h"]
    assert cpb.main(["--src", str(src)]) == cpb.EXIT_MISSING


def test_violation_exit_code(tmp_path: Path) -> None:
    src = make_tree(tmp_path, {"power_cap.h": "#include <zephyr/kernel.h>\n"})
    assert cpb.main(["--src", str(src)]) == cpb.EXIT_VIOLATION


def test_missing_source_folder(tmp_path: Path) -> None:
    assert cpb.main(["--src", str(tmp_path / "nope")]) == cpb.EXIT_MISSING


def test_clean_exit_code(tmp_path: Path) -> None:
    assert cpb.main(["--src", str(make_tree(tmp_path))]) == cpb.EXIT_OK


def test_real_tree_passes() -> None:
    assert cpb.main(["--root", str(REPO)]) == cpb.EXIT_OK
