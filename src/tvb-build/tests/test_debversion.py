from __future__ import annotations

import unittest

from tvb_build.debversion import compare


class Compare(unittest.TestCase):
    def test_dpkg_order(self) -> None:
        for lower, higher in [
            ("1.0~rc1", "1.0"),
            ("1.0", "1.0+b1"),
            ("1.9", "1.10"),
            ("1.0a", "1.0+"),
            ("0.5.0-1~tvb1", "0.5.0-1"),
            ("0.5.0-1~tvb1", "0.5.0-1~tvb2"),
            ("7:7.1.5-0+deb13u1~0+local", "7:7.1.5-0+deb13u1"),
            ("7:7.1.5-0+deb13u1~0+local", "7:7.1.5-0+deb13u1+tvb1"),
            ("7:7.1", "7:7.1.5-0+deb13u1~0+local"),
            ("0.4.3", "0.4.3-0+local"),
            ("0.4.3-0+local", "0.4.3-1"),
            ("2.0", "1:0.1"),
            ("1:2.0:1-1", "1:2.1-1"),
            ("1.0", "1.0-1"),
        ]:
            with self.subTest(lower=lower, higher=higher):
                self.assertLess(compare(lower, higher), 0)
                self.assertGreater(compare(higher, lower), 0)

    def test_equal(self) -> None:
        self.assertEqual(compare("1:2.0-1", "1:2.0-1"), 0)
