"""sys_config's sections merged into a kernel tree, as the vendor's 4.9 U-Boot merges them.

A 5.4 boot package keeps sys_config apart, in its U-Boot's own tree; the kernel tree never sees
it. Each section the kernel tree lacks goes under its /soc without the unit address, and a pin in
it names the kernel tree's pin controller for its bank, where sys_config wrote a placeholder.
"""

from __future__ import annotations

from dts import Node, Prop, base_name
from references import any_match

SECTION = "device_type"
SOC = "soc"
FIRST_BANK = "A"


def soc(root: Node) -> Node:
    return next(child for child in root.children if base_name(child) == SOC)


def controller(pins: list[str], bank: int) -> str:
    """The pin controller's label for a bank, by config-pins: <label> [<first bank> <label>]..."""
    label = pins[0]
    for first, name in zip(pins[1::2], pins[2::2]):
        if bank >= ord(first) - ord(FIRST_BANK):
            label = name
    return label


def pinned(prop: Prop, pins: list[str]) -> Prop:
    """A sys_config pin, <placeholder bank pin ...>, on its bank's controller."""
    cells = prop.value.strip("<>").split()
    cells[0] = f"&{controller(pins, int(cells[1], 0))}"
    return Prop.of(prop.name, f"<{' '.join(cells)}>")


def merge(kernel: Node, config: Node, pins: list[str], gpio: set[str]) -> None:
    home = soc(kernel)
    present = {base_name(child) for child in home.children}
    for section in soc(config).children:
        name = base_name(section)
        if section.prop(SECTION) is None or name in present:
            continue
        section.name = name
        section.props = [pinned(p, pins) if any_match(p.name, gpio) else p for p in section.props]
        home.children.append(section)
