"""display-mapper: a vendor-style driver, compiled as a module, mapped through emulation.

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

PROJECT = Path(__file__).resolve().parents[1]
COMPILE = ["clang", "--target=aarch64-linux-gnu", "-O2", "-ffreestanding", "-fno-pic", "-c"]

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

static const struct { char key; unsigned char value; } characters[] = {
	{'0', 0x3f}, {'1', 0x06}, {'2', 0x5b}, {'3', 0x4f}, {'4', 0x66},
	{'5', 0x6d}, {'6', 0x7d}, {'7', 0x07}, {'8', 0x7f}, {'9', 0x6f},
};

__attribute__((noinline)) void chip_write(int command, int value)
{
	__asm__ volatile("" : : "r"(command), "r"(value));
}

__attribute__((noinline)) unsigned long text_length(const char *text)
{
	unsigned long length = 0;
	while (text[length])
		length++;
	return length;
}

void led_show(const char *text)
{
	unsigned long length = text_length(text);
	for (unsigned long place = 0; place < length && place < 4; place++)
		for (int entry = 0; entry < 10; entry++)
			if (characters[entry].key == text[place])
				chip_write(0x6e - 2 * place, characters[entry].value);
}
"""

EXPECTED_WRITTEN_DIGIT = """\t\tdigit@0 {
\t\t\treg = <0>;
\t\t\tsegments = <4 0>, <4 1>, <4 2>, <4 3>, <4 4>, <4 5>, <4 6>;
\t\t};"""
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
            [*COMPILE, str(source), "-o", str(self.module)],
            check=False,
            capture_output=True,
            text=True,
        )
        if compiled.returncode:
            self.skipTest(f"clang has no AArch64 target: {compiled.stderr.strip()}")

    def tearDown(self) -> None:
        self.directory.cleanup()

    def run_mapper(self, *options: str) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, "-m", "display_mapper", "map", str(self.module), *options]
        return subprocess.run(command, check=False, capture_output=True, text=True, cwd=PROJECT)

    def map_display(self, *icons: str) -> subprocess.CompletedProcess[str]:
        options = ["--ram", "Led_Buffer", "--compatible", "titanmec,tm1628"]
        options += ["--digits", "show_time(d0*10+d1, d2*10+d3)"]
        return self.run_mapper(*options, *(f"--icon={icon}" for icon in icons))

    def test_digits_from_the_chip_writes_of_a_text_call(self) -> None:
        options = ["--compatible", "fdhisi,fd655", "--writes", "chip_write"]
        options += ["--digits", 'led_show(f"{d0}{d1}{d2}{d3}")']
        cases = [("its length function followed", ["--follow", "text_length"], 0)]
        cases += [("its length function returning 0", [], 1)]
        for name, follow, status in cases:
            with self.subTest(name):
                result = self.run_mapper(*options, *follow)
                self.assertEqual(result.returncode, status, result.stderr)
                if not status:
                    self.assertIn(EXPECTED_WRITTEN_DIGIT, result.stdout)

    def test_no_recipe_matches_a_driver_of_its_own(self) -> None:
        result = self.run_mapper()
        self.assertIn("recipes matching: none; name one with --recipe", result.stderr)

    def test_digits_and_icons_from_the_driver_s_own_calls(self) -> None:
        result = self.map_display("usb=usb_switch(1)", "colon=blink_tick()", "lan=6,3")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(EXPECTED_DIGIT, result.stdout)
        for led in ("led@0,3", 'function = "usb"', "led@4,3", 'function = "colon"', "led@6,3"):
            with self.subTest(led=led):
                self.assertIn(led, result.stdout)

    def test_refuses_an_icon_call_that_lights_nothing(self) -> None:
        result = self.map_display("usb=usb_switch(0)")
        self.assertEqual(result.returncode, 1)
        self.assertIn(
            "usb: 100 calls of usb_switch(0) lit no bit outside the digits", result.stderr
        )

    def test_refuses_an_icon_it_cannot_read(self) -> None:
        cases = [
            ("usb=usb_switch(d0)", "not integer arithmetic or text over digits: d0"),
            ("usb=usb_switch(", "not a call: usb_switch("),
            ("usb", "--icon usb: give <name>=<call> or <name>=<grid>,<segment>"),
        ]
        for icon, message in cases:
            with self.subTest(icon=icon):
                result = self.map_display(icon)
                self.assertEqual(result.returncode, 1)
                self.assertIn(message, result.stderr)


if __name__ == "__main__":
    unittest.main()
