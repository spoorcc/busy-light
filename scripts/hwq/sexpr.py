# SPDX-License-Identifier: Apache-2.0
"""Minimal reader for KiCad s-expression files (plan 12, S1).

A list is a Python `list`; a quoted string is a `Str`; every other token is a plain `str` atom.
Lines whose first non-blank character is `#` are comments (KiCad rule files use them).
"""

from __future__ import annotations

import re
from typing import Any


class UnsupportedConstructError(ValueError):
    """The file holds an element that the model does not read. The loader refuses the file (fail
    closed): a silently skipped element could split a net or hide a track."""


class SexprError(ValueError):
    """The text is not a balanced s-expression."""


class Str(str):
    """A quoted string. Atoms are plain `str`."""

    __slots__ = ()


_TOKEN = re.compile(
    r'\s*(?:(?P<open>\()|(?P<close>\))|"(?P<str>(?:\\.|[^"\\])*)"|(?P<atom>[^\s()"]+))'
)
_ESCAPE = re.compile(r"\\(.)")
_ESCAPES = {"n": "\n", "t": "\t"}


def _unescape(raw: str) -> str:
    return _ESCAPE.sub(lambda m: _ESCAPES.get(m.group(1), m.group(1)), raw)


def parse(text: str) -> list[Any]:
    """First top-level list of `text`. Raises `SexprError` for unbalanced or empty input."""
    if "#" in text:
        text = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    stack: list[list[Any]] = [[]]
    end = 0
    while True:
        m = _TOKEN.match(text, end)
        if m is None:
            break
        end = m.end()
        if m.group("open"):
            stack.append([])
        elif m.group("close"):
            if len(stack) < 2:  # noqa: PLR2004
                raise SexprError("unbalanced ')'")
            done = stack.pop()
            stack[-1].append(done)
        elif m.group("str") is not None:
            stack[-1].append(Str(_unescape(m.group("str"))))
        else:
            stack[-1].append(m.group("atom"))
    if text[end:].strip():
        raise SexprError(f"unreadable text near offset {end}")
    if len(stack) != 1:
        raise SexprError("unbalanced '('")
    for item in stack[0]:
        if isinstance(item, list):
            return item
    raise SexprError("no list found")


def head(node: Any) -> str | None:
    """The first atom of a list (its name), or None."""
    if (
        isinstance(node, list)
        and node
        and isinstance(node[0], str)
        and not isinstance(node[0], Str)
    ):
        return str(node[0])
    return None


def children(node: list[Any], name: str) -> list[list[Any]]:
    """All direct child lists called `name`."""
    return [c for c in node[1:] if isinstance(c, list) and head(c) == name]


def child(node: list[Any], name: str) -> list[Any] | None:
    """The first direct child list called `name`, or None."""
    for c in node[1:]:
        if isinstance(c, list) and head(c) == name:
            return c
    return None


def as_str(x: Any) -> str:
    """A string or atom as `str`. Raises `SexprError` for a list."""
    if isinstance(x, list):
        raise SexprError("expected text, found a list")
    return str(x)


def as_float(x: Any) -> float:
    """A number token as float. Raises `SexprError` when it is not a number."""
    try:
        return float(as_str(x))
    except ValueError as exc:
        raise SexprError(f"not a number: {x!r}") from exc


def has_flag(node: list[Any], name: str) -> bool:
    """True for the bare atom `name` or the child `(name yes)` inside `node`."""
    for c in node[1:]:
        if isinstance(c, str) and not isinstance(c, Str) and c == name:
            return True
        if isinstance(c, list) and head(c) == name and (len(c) < 2 or c[1] == "yes"):  # noqa: PLR2004
            return True
    return False
