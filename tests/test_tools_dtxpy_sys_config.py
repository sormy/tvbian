"""tools/dtxpy/sys_config.py: sys_config's sections merged into a kernel tree, as the vendor's 4.9
U-Boot merges them."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools/dtxpy"))
from dts import Source  # noqa: E402
from sys_config import merge  # noqa: E402

PINS = ["pio", "L", "r_pio"]
GPIO = {"recovery_key", "gpio*"}
KERNEL = """/dts-v1/;

/ {
	soc@3000000 {
		pio: pinctrl@300b000 {
		};

		gpio_bias {
			device_type = "gpio_bias";
			pc_bias = <1800>;
		};
	};
};
"""
CONFIG = """/dts-v1/;

/ {
	soc@29000000 {
		power_sply@4500000c {
			device_type = "power_sply";
			aldo1_vol = <1001800>;
		};

		key_boot_recovery@45000028 {
			device_type = "key_boot_recovery";
			recovery_key = <0x54 0x07 0x09 0x00 0xffffffff 0xffffffff 0xffffffff>;
		};

		boot_init_gpio@4 {
			device_type = "boot_init_gpio";
			gpio0 = <0x54 0x0b 0x02 0x01 0xffffffff 0xffffffff 0x01>;
		};

		gpio_bias@45000018 {
			device_type = "gpio_bias";
		};

		pwm6@300a016 {
		};
	};
};
"""


class MergeTest(unittest.TestCase):
    def setUp(self) -> None:
        self.kernel = Source.parse(KERNEL)
        merge(self.kernel.root, Source.parse(CONFIG).root, PINS, GPIO)
        self.soc = self.kernel.root.children[0]

    def section(self, name: str) -> list[str]:
        node = next(child for child in self.soc.children if child.name == name)
        return [prop.value for prop in node.props]

    def test_a_missing_section_joins_soc_without_its_unit_address(self) -> None:
        self.assertEqual(self.section("power_sply"), ['"power_sply"', "<1001800>"])

    def test_a_pin_names_its_banks_controller(self) -> None:
        self.assertEqual(
            self.section("key_boot_recovery")[1],
            "<&pio 0x07 0x09 0x00 0xffffffff 0xffffffff 0xffffffff>",
        )
        self.assertEqual(
            self.section("boot_init_gpio")[1],
            "<&r_pio 0x0b 0x02 0x01 0xffffffff 0xffffffff 0x01>",
        )

    def test_the_kernel_trees_own_section_wins(self) -> None:
        self.assertEqual(self.section("gpio_bias"), ['"gpio_bias"', "<1800>"])

    def test_a_node_with_no_device_type_stays_out(self) -> None:
        self.assertNotIn("pwm6", [child.name for child in self.soc.children])


if __name__ == "__main__":
    unittest.main()
