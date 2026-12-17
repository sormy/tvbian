"""tools/panelmap: a vendor-style driver, compiled as a module, mapped through emulation.

Needs clang's AArch64 target, unicorn and pyelftools; skipped where any is absent.
"""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parents[1] / "tools/panelmap"
sys.path.insert(0, str(TOOL))

DRIVER = r"""
extern int printk(const char *format, ...);
void (*panel_write)(int byte);

static const unsigned char font[10] = {0x3f, 0x06, 0x5b, 0x4f, 0x66, 0x6d, 0x7d, 0x07, 0x7f, 0x6f};
static const unsigned char digit_bit[4] = {0x80, 0x40, 0x20, 0x10};
unsigned char Led_Buffer[14];
int blink_wait = -3;

void show_time(int hours, int minutes)
{
	int value[4] = {hours / 10, hours % 10, minutes / 10, minutes % 10};
	printk("time %d:%d\n", hours, minutes);
	for (int place = 0; place < 4; place++)
		for (int segment = 0; segment < 7; segment++) {
			if (font[value[place]] >> segment & 1)
				Led_Buffer[2 * segment] |= digit_bit[place];
			else
				Led_Buffer[2 * segment] &= ~digit_bit[place];
		}
	if (panel_write)
		panel_write(Led_Buffer[0]);
}

void usb_switch(int on)
{
	if (on)
		Led_Buffer[0] |= 0x08;
	else
		Led_Buffer[0] &= ~0x08;
	panel_write(Led_Buffer[0]);
}

void blink_tick(void)
{
	if (blink_wait < 0) {
		blink_wait++;
		return;
	}
	Led_Buffer[8] ^= 0x08;
	show_time(12, 34);
}
"""

EXPECTED_DIGIT = """\t\tdigit@0 {
\t\t\treg = <0>;
\t\t\tsegments = <0 7>, <1 7>, <2 7>, <3 7>, <4 7>, <5 7>, <6 7>;
\t\t};"""


def missing() -> str:
    for module in ("unicorn", "elftools"):
        if importlib.util.find_spec(module) is None:
            return f"{module} is not installed"
    if shutil.which("clang") is None:
        return "clang is not installed"
    return ""


@unittest.skipIf(missing(), missing())
class EmulatedModule(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        source = Path(self.directory.name) / "panel.c"
        source.write_text(DRIVER)
        self.module = source.with_suffix(".o")
        compiled = subprocess.run(
            ["clang", "--target=aarch64-linux-gnu", "-O2", "-ffreestanding", "-fno-pic", "-c"]
            + [str(source), "-o", str(self.module)],
            check=False,
            capture_output=True,
            text=True,
        )
        if compiled.returncode:
            self.skipTest(f"clang has no AArch64 target: {compiled.stderr.strip()}")

    def tearDown(self) -> None:
        self.directory.cleanup()

    def panelmap(self, *icons: str) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, str(TOOL / "panelmap.py"), str(self.module), "--ram"]
        command += ["Led_Buffer", "--compatible", "titanmec,tm1628"]
        command += ["--digits", "show_time(d0*10+d1, d2*10+d3)"]
        command += [f"--icon={icon}" for icon in icons]
        return subprocess.run(command, check=False, capture_output=True, text=True)

    def test_digits_and_icons_from_the_driver_s_own_calls(self) -> None:
        result = self.panelmap("usb=usb_switch(1)", "colon=blink_tick()", "lan=6,3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(EXPECTED_DIGIT, result.stdout)
        for led in ("led@0,3", 'function = "usb"', "led@4,3", 'function = "colon"', "led@6,3"):
            with self.subTest(led=led):
                self.assertIn(led, result.stdout)

    def test_refuses_an_icon_call_that_lights_nothing(self) -> None:
        result = self.panelmap("usb=usb_switch(0)")
        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "usb: 100 calls of usb_switch(0) lit no bit outside the digits", result.stderr
        )

    def test_refuses_an_icon_it_cannot_read(self) -> None:
        cases = [
            ("usb=usb_switch(d0)", "not integer arithmetic over digits: d0"),
            ("usb=usb_switch(", "not a call: usb_switch("),
            ("usb", "--icon usb: give <function>=<call> or <function>=<grid>,<segment>"),
        ]
        for icon, message in cases:
            with self.subTest(icon=icon):
                result = self.panelmap(icon)
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stderr)


if __name__ == "__main__":
    unittest.main()
