# SPDX-License-Identifier: Apache-2.0
"""Tests of the s-expression reader of the quality gate (plan 12, S1)."""

import unittest

from hwq.sexpr import (
    SexprError,
    Str,
    as_float,
    as_str,
    child,
    children,
    has_flag,
    head,
    parse,
)


class ParseTests(unittest.TestCase):
    def test_nested_lists_and_atoms(self) -> None:
        node = parse("(a (b 1 2) (c) d)")
        self.assertEqual(head(node), "a")
        self.assertEqual(child(node, "b"), ["b", "1", "2"])
        self.assertEqual(len(children(node, "c")), 1)

    def test_quoted_strings_keep_parentheses_and_escapes(self) -> None:
        node = parse(r'(t "a (b) \"q\" \\ x\ny")')
        self.assertEqual(node[1], 'a (b) "q" \\ x\ny')
        self.assertIsInstance(node[1], Str)

    def test_quoted_string_is_not_an_atom(self) -> None:
        self.assertIsNone(head([Str("a")]))
        self.assertEqual(head(["a"]), "a")

    def test_comment_lines_are_skipped(self) -> None:
        node = parse("# comment (\n(a 1)\n  # another )\n")
        self.assertEqual(node, ["a", "1"])

    def test_unbalanced_open_raises(self) -> None:
        with self.assertRaises(SexprError):
            parse("(a (b 1)")

    def test_unbalanced_close_raises(self) -> None:
        with self.assertRaises(SexprError):
            parse("(a 1))")

    def test_empty_input_raises(self) -> None:
        with self.assertRaises(SexprError):
            parse("   \n")

    def test_atom_only_raises(self) -> None:
        with self.assertRaises(SexprError):
            parse("abc")

    def test_unterminated_string_raises(self) -> None:
        with self.assertRaises(SexprError):
            parse('(a "open)')


class AccessorTests(unittest.TestCase):
    def test_as_float_accepts_numbers_and_rejects_text(self) -> None:
        self.assertEqual(as_float("1.5"), 1.5)
        with self.assertRaises(SexprError):
            as_float("x")
        with self.assertRaises(SexprError):
            as_float(["1"])

    def test_as_str_rejects_a_list(self) -> None:
        with self.assertRaises(SexprError):
            as_str(["a"])

    def test_has_flag_bare_atom_and_yes_form(self) -> None:
        self.assertTrue(has_flag(parse("(effects (font) hide)"), "hide"))
        self.assertTrue(has_flag(parse("(effects (font) (hide yes))"), "hide"))

    def test_has_flag_rejects_no_form_and_missing(self) -> None:
        self.assertFalse(has_flag(parse("(effects (font) (hide no))"), "hide"))
        self.assertFalse(has_flag(parse("(effects (font))"), "hide"))

    def test_has_flag_ignores_a_quoted_string_with_the_same_text(self) -> None:
        self.assertFalse(has_flag(parse('(effects (font) "hide")'), "hide"))


if __name__ == "__main__":
    unittest.main()
