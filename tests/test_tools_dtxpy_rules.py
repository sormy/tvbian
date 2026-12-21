"""tools/dtxpy/rules.py: `--defaults`, a conf the blob alone adds to its target's defaults, as the
unified card's rules carry the stopgaps no board's base does."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools/dtxpy"))
import rules  # noqa: E402
from dtxpy import DROP, Base, Default, Fix  # noqa: E402
from dts import Source  # noqa: E402

# a value naming a label, so no default's value is compiled against a base's headers
CONF = """\
# the card's stopgap for the box it is tried on
mmc-pwrseq-simple power-off-delay-us &clocks
"""


def translation() -> rules.Translation:
    target = Base("target", "fixture", "")
    target.defaults = [Default("uart0", "status", "&soc")]
    target.fixes = [Fix("acme,wdt", "status", DROP)]
    return rules.Translation(
        Base("source", "fixture", ""), target, None, Source.parse("/ {\n};\n").root, {}
    )


def nodes_of(base: Base) -> list[str]:
    return [line.split('"')[1] for line in rules.defaults_node(base) if "node = " in line]


class DefaultsConfTest(unittest.TestCase):
    def test_the_target_s_defaults_come_before_its_fixes(self) -> None:
        base = Base("target", "fixture", "")
        base.defaults = [Default("uart0", "status", "&soc")]
        base.fixes = [Fix("acme,wdt", "status", DROP)]
        self.assertEqual(nodes_of(base), ["uart0", "acme,wdt"])

    def test_a_conf_joins_the_target_s_defaults_before_the_blob_is_compiled(self) -> None:
        fixture = translation()
        seen: list[list[str]] = []
        with tempfile.TemporaryDirectory() as tmp:
            conf = Path(tmp) / "card.conf"
            conf.write_text(CONF)
            argv = ["rules.py", "source", "target", f"{tmp}/out.rules", "--defaults", str(conf)]
            with (
                patch.object(rules.Translation, "load", return_value=fixture),
                patch.object(
                    rules,
                    "compile_rules",
                    side_effect=lambda t: seen.append(nodes_of(t.target)) or b"",
                ),
                patch.object(sys, "argv", argv),
            ):
                rules.main()
        self.assertEqual(seen, [["uart0", "mmc-pwrseq-simple", "acme,wdt"]])


if __name__ == "__main__":
    unittest.main()
