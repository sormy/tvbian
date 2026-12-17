"""display_mapper.call: a vendor call written as Python, evaluated for the digits drawn."""

from __future__ import annotations

import unittest

from display_mapper.call import Call
from display_mapper.panel import Unsolved


class Calls(unittest.TestCase):
    def test_arguments_for_the_digits_drawn(self) -> None:
        cases = [
            ("show(d0*10+d1, d2*10+d3)", (1, 2, 3, 4), [12, 34]),
            ('show(f"{d0}{d1}:{d2}", 0)', (7, 8, 9), ["78:9", 0]),
            ("tick(2)", (), [2]),
        ]
        for text, digits, expected in cases:
            with self.subTest(text):
                self.assertEqual(Call.parse(text).values(digits), expected)

    def test_counts_its_digits(self) -> None:
        self.assertEqual(Call.parse('show(f"{d0}{d1}{d2}{d3}")').digit_count(), 4)

    def test_refuses_what_it_cannot_evaluate(self) -> None:
        cases = [
            ("show(", "not a call"),
            ("show(d1)", "digits are d0, d1"),
            ("show(x)", "digits are d0, d1"),
            ('show("a" * 2)', "not integer arithmetic or text"),
        ]
        for text, message in cases:
            with self.subTest(text), self.assertRaisesRegex(Unsolved, message):
                call = Call.parse(text)
                call.values(tuple(range(call.digit_count())))


if __name__ == "__main__":
    unittest.main()
