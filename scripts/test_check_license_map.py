# SPDX-License-Identifier: Apache-2.0
"""Tests for check_license_map: a code file under the CC licence is reported."""

from check_license_map import is_code, violations


def _f(path: str, lic: str) -> dict[str, object]:
    return {"path": path, "spdx_expressions": [{"value": lic}]}


def test_code_under_cc_is_reported() -> None:
    files = [_f("hw/sim/run.py", "CC-BY-NC-SA-4.0"), _f("docs/a.md", "CC-BY-NC-SA-4.0")]
    assert violations(files) == ["hw/sim/run.py"]


def test_code_under_apache_passes() -> None:
    assert violations([_f("scripts/x.py", "Apache-2.0")]) == []


def test_sourcing_records_are_documentation_not_code() -> None:
    """Plan 26 S1: a record yaml is documentation licence; the same suffix elsewhere is code."""
    assert not is_code("sourcing/avl/tps3808g01.yaml")
    assert not is_code("sourcing/suppliers/mouser.yaml")
    assert is_code("sourcing/check.py")
    assert is_code("sourcing/tools/extra.yaml")
    assert violations([_f("sourcing/avl/x.yaml", "CC-BY-NC-SA-4.0")]) == []
    assert violations([_f("sourcing/tools/x.yaml", "CC-BY-NC-SA-4.0")]) == ["sourcing/tools/x.yaml"]


def test_code_detection() -> None:
    assert is_code("sw/app/CMakeLists.txt")
    assert is_code("a/b/test.sh")
    assert not is_code("docs/README.md")
