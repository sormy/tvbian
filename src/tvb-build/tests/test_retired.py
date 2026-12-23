"""packages/retired: what it reads, refuses and names as kept long enough."""

from __future__ import annotations

import datetime
import unittest

from tvb_build import retired

KERNEL = "Kernel: box-next\nBy: edge\nSince: 2026-12-21\n"
MODULE = "Module: wifi\nWhy: the kernel builds it\nKernels: box *-next\nSince: 2026-12-21\n"


class Parse(unittest.TestCase):
    def test_reads_each_kind(self) -> None:
        found = retired.parse(f"# a note\n{KERNEL}\n{MODULE}")
        day = datetime.date(2026, 12, 21)
        self.assertEqual(found.kernels, (retired.Kernel("box-next", "edge", day),))
        self.assertEqual(
            found.modules, (retired.Module("wifi", "the kernel builds it", "box *-next", day),)
        )
        self.assertEqual(found.replaced_by("edge"), ["box-next"])

    def test_refuses_what_is_not_an_entry(self) -> None:
        cases = [
            ("no kind", "By: edge\nSince: 2026-12-21\n"),
            ("both kinds", KERNEL + "Module: wifi\n"),
            ("another kind's field", KERNEL + "Why: renamed\n"),
            ("no By", "Kernel: box-next\nSince: 2026-12-21\n"),
            ("no Since", "Module: wifi\nWhy: the kernel builds it\n"),
            ("not a date", KERNEL.replace("2026-12-21", "December")),
        ]
        for name, text in cases:
            with self.subTest(name), self.assertRaises(retired.RetiredError):
                retired.parse(text)


class Expired(unittest.TestCase):
    def test_after_six_months_at_their_longest(self) -> None:
        found = retired.parse(KERNEL)
        since = datetime.date(2026, 12, 21)
        self.assertEqual(found.expired(since + retired.KEPT), [])
        self.assertEqual(
            found.expired(since + retired.KEPT + datetime.timedelta(days=1)),
            ["box-next since 2026-12-21"],
        )
