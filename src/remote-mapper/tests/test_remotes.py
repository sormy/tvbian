import tempfile
import unittest
from pathlib import Path

from remote_mapper.keys import LabelError, Protocol, check_labels, labelled, protocol, remote
from remote_mapper.mainline import keymaps, matches
from remote_mapper.render import Conflict, key_tables, keymap, scancodes
from remote_mapper.tables import Table, amlogic_tables, layout, rockchip_tables, tables

ROCKCHIP = """
		ir_key1 {
			rockchip,usercode = <0xfb04>;
			rockchip,key_table = <0xf7 KEY_POWER>, <0xec KEY_REPLY>, <0x8c KEY_F13>;
		};
"""
AMLOGIC = """
		map_0: map_0 {
			mapname = "amlogic-remote-1";
			customcode = <0xfe01>;
			keymap = <0x400074 0x13001c>;
		};
"""
GENERIC = "key 116   POWER\nkey 232   DPAD_CENTER\nkey 28    ENTER\nkey usage 0x0c0221 SEARCH\n"


def written(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text)
    return path


class Tables(unittest.TestCase):
    def test_rockchip_commands_are_inverted(self) -> None:
        (table,) = rockchip_tables(ROCKCHIP)
        self.assertEqual(table.usercode, 0xFB04)
        self.assertEqual(table.keys, ((0x08, "KEY_POWER"), (0x13, "KEY_REPLY"), (0x73, "KEY_F13")))

    def test_amlogic_cells_hold_command_over_key_number(self) -> None:
        (table,) = amlogic_tables(AMLOGIC)
        self.assertEqual(table.keys, ((0x40, "KEY_POWER"), (0x13, "KEY_ENTER")))

    def test_allwinner_remotes_are_its_customer_layouts(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            kl = written(Path(folder), "customer_ir_fe01.kl", "key 64 POWER\nkey 19 DPAD_CENTER\n")
            other = written(Path(folder), "customer_rc5_ir_04.kl", "key 12 POWER\n")
            found = tables("", {kl.name: kl, other.name: other})
        self.assertEqual([(t.source, t.usercode) for t in found], [(kl.name, 0xFE01)])
        self.assertEqual(found[0].keys, ((19, "DPAD_CENTER"), (64, "POWER")))

    def test_layout_skips_usage_lines(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            parsed = layout(written(Path(folder), "Generic.kl", GENERIC))
        self.assertEqual(parsed, {116: "POWER", 232: "DPAD_CENTER", 28: "ENTER"})


class Keys(unittest.TestCase):
    def test_protocol_by_inverse_address(self) -> None:
        for usercode, expected in ((0xFB04, Protocol.NEC), (0xFB05, Protocol.NECX)):
            with self.subTest(usercode=hex(usercode)):
                self.assertIs(protocol(usercode), expected)

    def test_scancodes(self) -> None:
        for usercode, expected in ((0xFB04, 0x0408), (0xFB05, 0x05FB08)):
            with self.subTest(usercode=hex(usercode)):
                each = remote(Table("t", usercode, ((0x08, "KEY_POWER"),), android=False), [])
                self.assertEqual(each.scancode(0x08), expected)

    def test_a_layout_gives_a_vendor_key_its_meaning(self) -> None:
        (table,) = rockchip_tables(ROCKCHIP)
        each = remote(table, [{232: "DPAD_CENTER"}])
        self.assertEqual([k.canonical for k in each.keys], ["KEY_POWER", "KEY_OK", None])

    def test_a_label_names_a_vendor_key(self) -> None:
        (table,) = rockchip_tables(ROCKCHIP)
        each = labelled(remote(table, []), {(0xFB04, 0x73): "KEY_RED"})
        self.assertEqual([k.canonical for k in each.keys], ["KEY_POWER", None, "KEY_RED"])

    def test_a_label_off_the_table_is_refused(self) -> None:
        (table,) = rockchip_tables(ROCKCHIP)
        for labels in (
            {(0xFB04, 0x99): "KEY_RED"},
            {(0xFB05, 0x73): "KEY_RED"},
            {(0xFB04, 0x73): "KEY_REDD"},
        ):
            with self.subTest(labels=labels), self.assertRaises(LabelError):
                check_labels([remote(table, [])], labels)

    def test_without_a_layout_only_canonical_names_pass(self) -> None:
        (table,) = rockchip_tables(ROCKCHIP)
        self.assertEqual([k.vendor for k in remote(table, []).waiting()], ["KEY_REPLY", "KEY_F13"])


class Render(unittest.TestCase):
    def test_keymap_holds_every_remote_under_one_protocol(self) -> None:
        plain = remote(Table("a", 0xFB04, ((0x08, "KEY_POWER"),), android=False), [])
        extended = remote(Table("b", 0xFB05, ((0x08, "KEY_MUTE"),), android=False), [])
        text = keymap("rc-test-box", "Test Box", [plain, extended])
        for line in ("{ 0x0408, KEY_POWER }", "{ 0x5fb08, KEY_MUTE }", "RC_PROTO_NEC,", "test_box"):
            with self.subTest(line=line):
                self.assertIn(line, text)

    def test_one_scancode_two_keys_is_refused(self) -> None:
        first = remote(Table("a", 0xFB04, ((0x08, "KEY_POWER"),), android=False), [])
        second = remote(Table("b", 0xFB04, ((0x08, "KEY_MUTE"),), android=False), [])
        with self.assertRaises(Conflict):
            scancodes([first, second])

    def test_key_tables_invert_back(self) -> None:
        (table,) = rockchip_tables(ROCKCHIP)
        text = key_tables([remote(table, [{232: "DPAD_CENTER"}])])
        self.assertIn("<0xf7 KEY_POWER>, <0xec KEY_OK>;", text)
        self.assertEqual(
            rockchip_tables(text.replace("ir_key1 {", "\t\tir_key1 {"))[0].usercode, 0xFB04
        )


class Mainline(unittest.TestCase):
    def test_a_keymap_holding_half_the_scancodes_matches(self) -> None:
        each = remote(Table("t", 0xFE01, ((0x40, "KEY_POWER"), (0x13, "KEY_OK")), False), [])
        with tempfile.TemporaryDirectory() as folder:
            nec = ".rc_proto = RC_PROTO_NEC,\n"
            written(Path(folder), "rc-x.c", nec + "{ 0x140, KEY_POWER },\n{ 0x199, KEY_OK },\n")
            written(Path(folder), "rc-y.c", nec + "{ 0x113, KEY_ENTER },\n{ 0x140, KEY_POWER },\n")
            written(Path(folder), "rc-z.c", nec + "{ 0x255, KEY_POWER },\n")
            written(Path(folder), "rc-v.c", nec + "{ 0x140, KEY_MUTE },\n{ 0x113, KEY_MENU },\n")
            written(Path(folder), "rc-w.c", ".rc_proto = RC_PROTO_RC5,\n{ 0x140, KEY_POWER },\n")
            found = matches(each, keymaps(Path(folder)))
        self.assertEqual(
            [(m.name, m.shared, m.agreeing) for m in found], [("rc-y", 2, 1), ("rc-x", 1, 1)]
        )
