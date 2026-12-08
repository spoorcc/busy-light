# SPDX-License-Identifier: Apache-2.0
"""The pytest warning filters in pyproject.toml stay narrow.

Importing KiCad's SWIG-built `_pcbnew` (KiCad 10.0.8 image, Python 3.13) emits three
DeprecationWarnings about SWIG's own builtin types ("builtin type SwigPyPacked has no __module__
attribute", and the same for SwigPyObject and swigvarlink). They come from the SWIG version KiCad
built with, not from project code, and nothing here can fix them. The filters hide exactly these
three messages. KiCad's own warning that the SWIG interface is deprecated (move to the IPC API)
must stay visible: it is an open decision, not noise.
"""

from __future__ import annotations

import re
import tomllib
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SWIG_TYPES = ("SwigPyPacked", "SwigPyObject", "swigvarlink")
KICAD_SWIG_DEPRECATION = (
    "The SWIG-based Python interface to the PCB editor is deprecated and will be removed"
    " in a future version of KiCad."
)


def _filters() -> list[str]:
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    return list(data["tool"]["pytest"]["ini_options"].get("filterwarnings", []))


def _ignored(message: str, category: type[Warning]) -> bool:
    """True when an `ignore:<regex>:<Category>` entry of pyproject.toml matches the message."""
    for entry in _filters():
        action, regex, cat = entry.split(":", 2)
        if action == "ignore" and cat == category.__name__ and re.match(regex, message):
            return True
    return False


def _swig_message(name: str) -> str:
    return f"builtin type {name} has no __module__ attribute"


def test_every_filter_is_an_ignore_of_a_deprecation_warning() -> None:
    entries = _filters()
    assert entries, "no filterwarnings entry"
    for entry in entries:
        action, regex, cat = entry.split(":", 2)
        assert action == "ignore"
        assert cat == "DeprecationWarning"
        assert regex.endswith("$"), f"filter is not anchored at the end: {entry}"


def test_the_three_swig_type_warnings_are_ignored() -> None:
    for name in SWIG_TYPES:
        assert _ignored(_swig_message(name), DeprecationWarning), name


def test_kicad_swig_interface_deprecation_stays_visible() -> None:
    assert not _ignored(KICAD_SWIG_DEPRECATION, DeprecationWarning)


def test_other_messages_and_categories_stay_visible() -> None:
    assert not _ignored(_swig_message("MyType"), DeprecationWarning)
    assert not _ignored(_swig_message("SwigPyPacked") + " and more", DeprecationWarning)
    assert not _ignored(_swig_message("SwigPyPacked"), UserWarning)


def test_filter_regexes_compile() -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for entry in _filters():
            re.compile(entry.split(":", 2)[1])
