"""tools/dtxpy/defaults.py: a target's defaults written into a translated tree, each where its node
and the labels its value names are there."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/dtxpy"))
from defaults import defaulted  # noqa: E402
from dtxpy import Default, facts  # noqa: E402
from dts import Source  # noqa: E402

TREE = """/ {
\tcompatible = "acme,soc";

\taliases {
\t\tserial0 = &uart0;
\t};

\tuart0: serial@1000 {
\t\tcompatible = "acme,uart";
\t\tstatus = "disabled";
\t\tclock-frequency = <24000000>;
\t};

\twdt: watchdog@2000 {
\t\tcompatible = "acme,wdt";
\t\tstatus = "disabled";
\t};
};
"""


def applied(line: str) -> str:
    source = Source.parse(TREE)
    defaulted(source.root, Default.parse(line))
    return source.render()


class DefaultsTest(unittest.TestCase):
    def test_each_kind(self) -> None:
        for line, expected in [
            ('&uart0 status "okay"', '\t\tstatus = "okay";\n\t\tclock-frequency'),
            ("acme,wdt timeout-sec <30>", "\t\ttimeout-sec = <30>;\n\t};"),
            ("watchdog@2000 timeout-sec <30>", "\t\ttimeout-sec = <30>;\n\t};"),
            ("&wdt always-running", "\t\talways-running;\n"),
            ("&uart0 status none", 'serial@1000 {\n\t\tcompatible = "acme,uart";\n\t\tclock'),
            ('/chosen stdout-path "serial0:115200n8"', 'chosen {\n\t\tstdout-path = "serial0'),
            ("/aliases serial1 &wdt", "\t\tserial1 = &wdt;\n"),
            ('/ model "Box"', '/ {\n\tcompatible = "acme,soc";\n\tmodel = "Box";'),
            ("&uart0 dmas <&wdt 1>", "\t\tdmas = <&wdt 1>;\n"),
        ]:
            with self.subTest(line):
                self.assertIn(expected, applied(line))

    def test_a_labelled_path_creates_a_node_a_later_line_can_reference(self) -> None:
        tree = applied('bus:/i2c-bus compatible "i2c-gpio"\n&uart0 i2c-bus <&bus>')
        self.assertIn('\tbus: i2c-bus {\n\t\tcompatible = "i2c-gpio";\n\t};', tree)
        self.assertIn("\t\ti2c-bus = <&bus>;\n", tree)

    def test_skipped_where_its_node_or_label_is_missing(self) -> None:
        for line in [
            '&missing status "okay"',
            "acme,missing status none",
            "/missing/node reg <1>",
            "&uart0 dmas <&missing 1>",
            "/aliases serial1 &missing",
        ]:
            with self.subTest(line):
                self.assertEqual(Source.parse(TREE).render(), applied(line))

    def test_a_string_is_no_label(self) -> None:
        self.assertIn('label = "&missing";', applied('&wdt label "&missing"'))

    def test_comments_and_blank_lines_are_skipped(self) -> None:
        self.assertEqual(
            [Default("&wdt", "#cells", "<1>")], Default.parse("# why\n\n&wdt #cells <1>")
        )


class FactTest(unittest.TestCase):
    RADIO = 'sdio=c8a1:0082 &wdt label "radio"'

    def radio(self, known: list[str]) -> str:
        source = Source.parse(TREE)
        defaulted(source.root, Default.parse(self.RADIO, by_fact=True), known)
        return source.render()

    def test_a_default_by_a_fact_applies_where_it_holds_only(self) -> None:
        self.assertIn('label = "radio";', self.radio(["sdio=5449:0145", "sdio=c8a1:0082"]))
        for known in [[], ["sdio=5449:0145"], ["c8a1:0082"]]:
            with self.subTest(known):
                self.assertEqual(Source.parse(TREE).render(), self.radio(known))

    def test_a_fact_is_read_in_either_case(self) -> None:
        self.assertEqual(
            "sdio=c8a1:0082", Default.parse("SDIO=C8A1:0082 &wdt a", by_fact=True)[0].fact
        )

    def test_a_fact_without_key_or_value_is_refused(self) -> None:
        for line in ["c8a1:0082 &wdt a", "=c8a1 &wdt a", "sdio= &wdt a"]:
            with self.subTest(line), self.assertRaises(ValueError):
                Default.parse(line, by_fact=True)

    def test_board_facts_space_separated(self) -> None:
        self.assertEqual(
            ["sdio=c8a1:0082", "swt6621s.bt_antenna=shared"],
            facts("  sdio=C8A1:0082 swt6621s.bt_antenna=shared "),
        )
        self.assertEqual([], facts(""))


if __name__ == "__main__":
    unittest.main()
