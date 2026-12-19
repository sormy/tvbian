"""src/dtcx2: its own unit tests, and the same tree and report as translate.py on a vendor tree
written as dtcx writes one, against a mainline tree, by a vocabulary."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools/dtcx"))
import dtcx  # noqa: E402
from dtcx import Base, Default, Fix, compile_tree  # noqa: E402
from dts import Source, walk  # noqa: E402
from fixes import fixed  # noqa: E402
from mainline import Mainline  # noqa: E402
from rules import Translation, compile_rules  # noqa: E402
from translate import translate  # noqa: E402
from vocabulary import Vocabulary  # noqa: E402

DTCX2 = REPO / "src/dtcx2"
VALUE = " = "  # a report entry's value, dtcx's text of it, which a blob cannot give

# as dtcx writes a factory tree: labels, and the phandle dtc -@ gives each labelled node
FACTORY = """/dts-v1/;

/ {
\t#address-cells = <1>;
\t#size-cells = <1>;
\tcompatible = "acme,box";

\tsoc@03000000 {
\t\tcompatible = "simple-bus";
\t\t#address-cells = <1>;
\t\t#size-cells = <1>;
\t\tranges;

\t\tsdc0: sdmmc@04020000 {
\t\t\tcompatible = "acme,vendor-mmc";
\t\t\treg = <0x04020000 0x1000>;
\t\t\tbus-width = <4>;
\t\t\tcd-gpios = <&pio 5 6 0>;
\t\t\tpinctrl-names = "default", "sleep";
\t\t\tpinctrl-0 = <&sdc0_pins_a>;
\t\t\tpinctrl-1 = <&sdc0_pins_a>;
\t\t\tacme,clk-mode = <1>;
\t\t\tacme,speed = <5>;
\t\t\tphandle = <0x03>;
\t\t};

\t\tcodec@05096000 {
\t\t\tcompatible = "acme,vendor-codec";
\t\t\tlineout-vol = <31>;
\t\t};

\t\tcpudai@05096000 {
\t\t\tcompatible = "acme,vendor-cpudai";
\t\t\tdma-names = "tx";
\t\t};

\t\tpio: pinctrl@0300b000 {
\t\t\tcompatible = "acme,vendor-pinctrl";
\t\t\tgpio-controller;
\t\t\t#gpio-cells = <3>;
\t\t\tphandle = <0x01>;

\t\t\tsdc0_pins_a: sdc0@0 {
\t\t\t\tacme,pins = "PF0", "PF1";
\t\t\t\tacme,function = "sdc0";
\t\t\t\tacme,pull = <1>;
\t\t\t\tphandle = <0x02>;
\t\t\t};

\t\t\tuart9_pins: uart9@1 {
\t\t\t\tacme,pins = "PZ0";
\t\t\t\tacme,function = "uart9";
\t\t\t\tphandle = <0x04>;
\t\t\t};
\t\t};

\t\tmystery@0 {
\t\t\tcompatible = "acme,mystery";
\t\t};

\t\tbt {
\t\t\tcompatible = "acme,bt";
\t\t};

\t\tasleep@07000000 {
\t\t\tcompatible = "acme,vendor-sensor";
\t\t\tstatus = "disabled";
\t\t\tacme,speed = <9>;
\t\t\tlineout-vol = <3>;
\t\t};

\t\tshell {
\t\t\tstatus = "okay";
\t\t\tlineout-vol = <1>;
\t\t};
\t};

\tdram {
\t\t#address-cells = <2>;
\t\t#size-cells = <2>;

\t\tbank@40000000 {
\t\t\tcompatible = "acme,bank";
\t\t\treg = <0x00 0x40000000 0x00 0x20000000>;
\t\t};
\t};

\taliases {
\t\tmmc0 = "/soc@03000000/sdmmc@04020000";
\t\tdisp = "/soc@03000000/disp";
\t};
};
"""
MAINLINE = """/ {
\t#address-cells = <1>;
\t#size-cells = <1>;

\tsoc {
\t\tcompatible = "simple-bus";
\t\t#address-cells = <1>;
\t\t#size-cells = <1>;
\t\tranges;

\t\tmmc0: mmc@4020000 {
\t\t\tcompatible = "acme,mmc";
\t\t\treg = <0x04020000 0x1000>;
\t\t\tclocks = <&ccu 3>;
\t\t\tstatus = "disabled";
\t\t};

\t\tcodec: codec@5096000 {
\t\t\tcompatible = "acme,codec";
\t\t\treg = <0x05096000 0x1000>;
\t\t\tstatus = "disabled";
\t\t};

\t\tccu: clock@3001000 {
\t\t\tcompatible = "acme,ccu";
\t\t\treg = <0x03001000 0x1000>;
\t\t\t#clock-cells = <1>;
\t\t};

\t\tpio: pinctrl@300b000 {
\t\t\tcompatible = "acme,pinctrl";
\t\t\treg = <0x0300b000 0x400>;
\t\t\tgpio-controller;
\t\t\t#gpio-cells = <3>;

\t\t\t/omit-if-no-ref/
\t\t\tuart0_pins: uart0-pins {
\t\t\t\tpins = "PH0", "PH1";
\t\t\t\tfunction = "uart0";
\t\t\t};

\t\t\tmmc0_pins: mmc0-pins {
\t\t\t\tpins = "PF0", "PF1";
\t\t\t\tfunction = "mmc0";
\t\t\t};

\t\t\tmmc1_pins: mmc1-pins {
\t\t\t\tpins = "PG0", "PG1";
\t\t\t\tfunction = "mmc1";
\t\t\t};

\t\t\tmmc2_pins: mmc2-pins {
\t\t\t\tpins = "PC0", "PC1";
\t\t\t\tfunction = "mmc2";
\t\t\t};
\t\t};

\t\treg_low: regulator-low {
\t\t\tcompatible = "regulator-fixed";
\t\t\tregulator-min-microvolt = <1800000>;
\t\t\tregulator-max-microvolt = <1800000>;
\t\t};

\t\treg_high: regulator-high {
\t\t\tcompatible = "regulator-fixed";
\t\t\tregulator-min-microvolt = <3300000>;
\t\t\tregulator-max-microvolt = <3300000>;
\t\t};

\t\t/* an SDIO host on a bank the box measured */
\t\tmmc1: mmc@4021000 {
\t\t\tcompatible = "acme,box-mmc";
\t\t\treg = <0x04021000 0x1000>;
\t\t\tpinctrl-names = "default";
\t\t\tpinctrl-0 = <&mmc1_pins>;
\t\t\tnon-removable;
\t\t\tstatus = "disabled";
\t\t};

\t\t/* an eMMC host on a bank it did not, at its own 1.8 V signalling */
\t\tmmc2: mmc@4022000 {
\t\t\tcompatible = "acme,box-emmc";
\t\t\treg = <0x04022000 0x1000>;
\t\t\tpinctrl-names = "default";
\t\t\tpinctrl-0 = <&mmc2_pins>;
\t\t\tnon-removable;
\t\t\tvqmmc-supply = <&reg_low>;
\t\t\tstatus = "disabled";
\t\t};

\t\tserial@5000000 {
\t\t\tcompatible = "acme,uart";
\t\t\treg = <0x05000000 0x400>;
\t\t\tpinctrl-names = "default";
\t\t\tpinctrl-0 = <&uart0_pins>;
\t\t\tstatus = "disabled";
\t\t};
\t};
};
"""
VOCABULARY = """## the fixture's dialect
label sdc{n} mmc{n}
name dram memory
value function sdc{n} mmc{n}
compatible acme,vendor-mmc acme,mmc
compatible acme,vendor-codec acme,codec
compatible acme,vendor-cpudai acme,codec
compatible acme,vendor-pinctrl acme,pinctrl
compatible acme,vendor-sensor acme,sensor
compatible acme,bank acme,bank
compatible simple-bus simple-bus
cells dram 1 1

# a question for the board
node acme,bt unresolved

# a conversion: the codec mainline describes disabled, enabled; a label no tree has, reported
also acme,vendor-codec enable codec nolabel

prop compatible reg ranges #address-cells #size-cells mainline
prop gpio-controller #gpio-cells mainline
prop status as status
prop bus-width same
prop cd-gpios same
prop pinctrl-names pinctrl
prop acme,pins as pins
prop acme,function as function
prop acme,pull flag 0:bias-disable 1:bias-pull-up
prop acme,clk-mode flag 0:- 2:clk-fast
prop acme,speed scale max-frequency 1000000 0 0:-
prop dma-names same

# dtc numbers phandles itself
prop phandle linux,phandle none

# read with pinctrl-names
prop pinctrl-{n} none

# a volume the vendor's driver exposes as a control
prop lineout-vol none

prop mmc{n}@aliases disp@aliases alias

# no mainline driver selects it
state sleep none
"""
# one of each kind: by label, by path and created, by a labelled path, by compatible; a value, a
# flag, a drop, a reference, one to a label a line above created, an alias; skipped where a label or
# a parent is missing
DEFAULTS = """
bus:/i2c-bus compatible "i2c-gpio"
&mmc0 i2c-bus <&bus>
&mmc0 max-frequency <52000000>
&mmc0 non-removable
&mmc0 bus-width none
&mmc0 vmmc-supply <&ccu 1>
&codec status "okay"
acme,ccu clock-output-names "ccu"
/chosen stdout-path "serial0:115200n8"
/aliases disk0 &mmc0
&mmc0 mmc-pwrseq <&missing>
/missing/node reg <1>
"""
# by a fact about the box: the radio's SDIO ID applies, another's is skipped
RADIO_DEFAULTS = """
sdio=c8a1:0082 &codec radio "this one"
sdio=5449:0145 &codec radio "another"
"""
# the radio's SDIO ID; a bank measured at 3.3 V, and one at a voltage no rail holds
FACTS = ["sdio=c8a1:0082", "vcc-pg=3300", "vcc-pz=1234"]
# a fix by a name with its unit address, written after the defaults
FIXES = [Fix("clock@3001000", "clock-frequency", "<24000000>")]
PIN_FUNCTIONS = {
    "PF0": {"mmc0", "gpio_in"},
    "PF1": {"gpio_in"},
    "PH0": {"uart0"},
    **{pin: {"mmc1"} for pin in ("PG0", "PG1")},
    **{pin: {"mmc2"} for pin in ("PC0", "PC1")},
}
Entry = tuple[str, str, str]


def fixture_base(name: str) -> Base:
    if name != "target":
        return Base(name, "fixture", "")
    defaults = Default.parse(DEFAULTS) + Default.parse(RADIO_DEFAULTS, by_fact=True)
    return Base(name, "fixture", "", fixes=FIXES, defaults=defaults)


def dtc_on_path() -> None:
    """dtcx compiles with our patched dtc where it is built; these trees need no patch."""
    if not Path(dtcx.DTC).is_file():
        dtcx.DTC = shutil.which("dtc") or dtcx.DTC


def translated_by_python(work: Path) -> tuple[Path, Counter[Entry]]:
    base = fixture_base("target")
    vocabulary = Vocabulary.parse(VOCABULARY)
    mainline = Mainline(Source.parse(MAINLINE))
    tree, report = translate(
        Source.parse(FACTORY), vocabulary, mainline, base, PIN_FUNCTIONS, FACTS
    )
    out = work / "expected.dtb"
    out.write_bytes(compile_tree(fixed(tree.render(), base.fixes), base.root, symbols=False))
    entries: Counter[Entry] = Counter(
        (kind, what.split(VALUE)[0], place.split(VALUE)[0] or "/")
        for (kind, what), places in report.entries.items()
        for place in places
    )
    return out, entries


def build(out: Path) -> Path:
    """dtcx2 built into out, and its unit tests run: the source tree stays the host's."""
    make = ["make", "-s", "-C", str(DTCX2), f"OUT={out}"]
    subprocess.run([*make, "all", "test"], check=True)
    return out / "dtcx2"


def translated_by_dtcx2(dtcx2: Path, work: Path) -> tuple[Path, Counter[Entry]]:
    rules = work / "fixture.rules"
    translation = Translation(
        fixture_base("source"),
        fixture_base("target"),
        Vocabulary.parse(VOCABULARY),
        Source.parse(MAINLINE).root,
        PIN_FUNCTIONS,
    )
    rules.write_bytes(compile_rules(translation))
    factory = work / "factory.dtb"
    factory.write_bytes(compile_tree(FACTORY, translation.source.root, symbols=False))
    out = work / "dtcx2.dtb"
    run = subprocess.run(
        [
            str(dtcx2),
            "translate",
            *[w for f in FACTS for w in ("--fact", f)],
            str(rules),
            str(factory),
            str(out),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    entries: Counter[Entry] = Counter(
        (kind, what, where)
        for kind, what, where in (line.split("\t") for line in run.stdout.splitlines())
    )
    return out, entries


class BankRailsTest(unittest.TestCase):
    """The fixture's banks, as both translators write them."""

    def setUp(self) -> None:
        tree, self.report = translate(
            Source.parse(FACTORY),
            Vocabulary.parse(VOCABULARY),
            Mainline(Source.parse(MAINLINE)),
            fixture_base("target"),
            PIN_FUNCTIONS,
            FACTS,
        )
        self.nodes = {path: node for path, node in walk(tree.root)}

    def value(self, path: str, name: str) -> str | None:
        prop = self.nodes[path].prop(name)
        return prop.statement[0].split(" = ")[1].rstrip(";") if prop else None

    def test_a_measured_bank_is_supplied_and_its_wired_host_signals_at_it(self) -> None:
        self.assertEqual(self.value("/soc/pinctrl@300b000", "vcc-pg-supply"), "<&reg_high>")
        self.assertEqual(self.value("/soc/mmc@4021000", "vqmmc-supply"), "<&reg_high>")

    def test_an_unmeasured_bank_takes_its_wired_hosts_rail(self) -> None:
        self.assertEqual(self.value("/soc/pinctrl@300b000", "vcc-pc-supply"), "<&reg_low>")
        self.assertEqual(self.value("/soc/mmc@4022000", "vqmmc-supply"), "<&reg_low>")

    def test_an_sd_slot_switches_its_own(self) -> None:
        self.assertIsNone(self.value("/soc/mmc@4020000", "vqmmc-supply"))
        self.assertIsNone(self.value("/soc/pinctrl@300b000", "vcc-pf-supply"))

    def test_a_voltage_no_rail_holds_is_a_question(self) -> None:
        self.assertIn(("unresolved", "pz at 1234 mV: 0 rails hold it"), self.report.entries)


class Dtcx2Test(unittest.TestCase):
    built: tempfile.TemporaryDirectory[str]
    dtcx2: Path

    @classmethod
    def setUpClass(cls) -> None:
        cls.built = tempfile.TemporaryDirectory()
        cls.dtcx2 = build(Path(cls.built.name))
        dtc_on_path()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.built.cleanup()

    def test_the_same_report_as_translate_py(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            _, want = translated_by_python(Path(tmp))
            _, have = translated_by_dtcx2(self.dtcx2, Path(tmp))
        self.assertEqual(sorted(have.elements()), sorted(want.elements()))

    def test_the_same_tree_as_translate_py(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            want, _ = translated_by_python(Path(tmp))
            have, _ = translated_by_dtcx2(self.dtcx2, Path(tmp))
            compared = subprocess.run(
                [sys.executable, str(REPO / "tools/dtcx/canonical.py"), str(want), str(have)],
                capture_output=True,
                text=True,
            )
        self.assertEqual(compared.returncode, 0, compared.stdout + compared.stderr)

    def test_a_tree_no_rules_read_is_refused(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            work = Path(tmp)
            factory = work / "factory.dtb"
            factory.write_bytes(compile_tree(FACTORY, fixture_base("source").root, symbols=False))
            rules = work / "fixture.rules"
            translation = Translation(
                fixture_base("source"),
                fixture_base("target"),
                Vocabulary.parse(VOCABULARY + "\ndetect compatible acme,other-box\n"),
                Source.parse(MAINLINE).root,
            )
            rules.write_bytes(compile_rules(translation))
            run = subprocess.run(
                [str(self.dtcx2), "detect", str(factory), str(rules)],
                capture_output=True,
                text=True,
            )
        self.assertNotEqual(run.returncode, 0)
        self.assertIn("no rules read this tree", run.stderr)


if __name__ == "__main__":
    unittest.main()
