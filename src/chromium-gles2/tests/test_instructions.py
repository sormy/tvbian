"""The AArch64 encoders and decoders the patches are built from, each round-tripped."""

import unittest

from patch import (
    B_COND_REACH,
    B_REACH,
    EQ,
    NE,
    Code,
    adrp,
    b,
    b_cond,
    branch_target,
    is_b,
    is_branch,
    junction_cave,
    lay_out,
    ldur_q0,
    ldur_x,
    low_offset,
    page,
    signed,
)

PC = 0x3A5D000
NOP, RET, CBZ_X1, TBNZ_W0_BIT0 = 0xD503201F, 0xD65F03C0, 0xB4000001, 0x37000000


class Instructions(unittest.TestCase):
    def test_signed(self) -> None:
        for value, bits, expected in [(0, 8, 0), (0x7F, 8, 127), (0x80, 8, -128), (0xFF, 8, -1)]:
            with self.subTest(value=value, bits=bits):
                self.assertEqual(signed(value, bits), expected)

    def test_b_reaches_its_target(self) -> None:
        for target in [PC + 4, PC - 4, PC + B_REACH - 4, PC - B_REACH]:
            with self.subTest(offset=target - PC):
                word = b(PC, target)
                self.assertTrue(is_b(word))
                self.assertEqual(branch_target(PC, word), target)

    def test_b_cond_reaches_its_target(self) -> None:
        for target, condition in [(PC + 8, EQ), (PC - 8, NE), (PC + B_COND_REACH - 4, NE)]:
            with self.subTest(offset=target - PC, condition=condition):
                word = b_cond(PC, target, condition)
                self.assertEqual(branch_target(PC, word), target)
                self.assertEqual(word & 0xF, condition)

    def test_out_of_reach_refused(self) -> None:
        for encode in [lambda: b(PC, PC + B_REACH), lambda: b_cond(PC, PC - B_COND_REACH - 4, NE)]:
            with self.subTest(), self.assertRaises(SystemExit):
                encode()

    def test_adrp_makes_its_page(self) -> None:
        for target in [PC, PC + 0x1234567, PC - 0x89ABC]:
            with self.subTest(target=target):
                self.assertEqual(page(PC, adrp(PC, 8, target)), target & ~0xFFF)

    def test_ldur_q0(self) -> None:
        self.assertEqual(ldur_q0(22, 0x44), 0x3CC442C0)  # llvm-mc: ldur q0, [x22, #68]

    def test_ldur_x(self) -> None:
        self.assertEqual(ldur_x(9, 21, 12), 0xF840C2A9)  # llvm-mc: ldur x9, [x21, #12]

    def test_low_offset(self) -> None:
        add_x8_x8_0x123, ldr_x0_x8_16 = 0x91048D08, 0xF9400900
        for word, base, expected in [
            (add_x8_x8_0x123, 8, 0x123),
            (ldr_x0_x8_16, 8, 16),
            (add_x8_x8_0x123, 9, None),
            (NOP, 8, None),
        ]:
            with self.subTest(word=hex(word), base=base):
                self.assertEqual(low_offset(word, base), expected)

    def test_is_branch(self) -> None:
        for word, expected in [
            (b(PC, PC + 4), True),
            (b(PC, PC + 4) | 0x80000000, True),  # bl
            (b_cond(PC, PC + 4, EQ), True),
            (CBZ_X1, True),
            (TBNZ_W0_BIT0, True),
            (NOP, False),
            (RET, False),
        ]:
            with self.subTest(word=hex(word)):
                self.assertEqual(is_branch(word), expected)

    def test_lay_out_joins_its_rooms(self) -> None:
        first, last = range(PC, PC + 12, 4), range(PC + 0x100, PC + 0x10C, 4)
        code: Code = ["again", NOP, (CBZ_X1, "out"), RET, (TBNZ_W0_BIT0, "again"), "out", RET]
        words = lay_out(code, [first, last], {})
        self.assertEqual(sorted(words), [*first, *last])
        for pc, target in [(PC + 4, PC + 0x108), (PC + 8, PC + 0x100), (PC + 0x104, PC)]:
            with self.subTest(pc=hex(pc)):
                self.assertEqual(branch_target(pc, words[pc]), target)

    def test_lay_out_refuses_what_does_not_fit(self) -> None:
        with self.assertRaises(SystemExit):
            lay_out([NOP, NOP, NOP], [range(PC, PC + 8, 4), range(PC + 0x100, PC + 0x104, 4)], {})

    def test_junction_tells_its_callers_apart(self) -> None:
        site, cave = PC + 0x8000, PC + 0x400
        words = junction_cave(PC, site, cave)
        self.assertEqual(page(PC + 4, words[1]) + (low_offset(words[2], 17) or 0), site + 4)
        last = PC + 4 * (len(words) - 1)
        self.assertEqual(branch_target(last, words[-1]), cave)


if __name__ == "__main__":
    unittest.main()
