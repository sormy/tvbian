from __future__ import annotations

import unittest

from tvb_build import deb822


class Parse(unittest.TestCase):
    def test_paragraphs_comments_and_continuations(self) -> None:
        text = "# a comment\nA: 1\nB: two\n lines\n\n\nC: 3\n"
        self.assertEqual(deb822.parse(text), [{"A": "1", "B": "two\nlines"}, {"C": "3"}])
