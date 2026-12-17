"""One driver's map, by emulation: its digits drawn frame by frame, its icons lit one by one."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass

from display_mapper.call import Call
from display_mapper.emulate import Image, Machine, stubbed
from display_mapper.panel import (
    Led,
    PanelMap,
    Position,
    Unsolved,
    chip,
    digit_frames,
    icon_positions,
    solve_digits,
)

ICON_CALLS = 100
PAIR = re.compile(r"(\d+),(\d+)")


@dataclass(frozen=True)
class Driver:
    """What a recipe, or the command line, says of a driver."""

    compatible: Sequence[str]
    digits: str
    ram: str = ""
    writes: str = ""
    follow: str = ""
    icons: Sequence[tuple[str, str]] = ()


class Mapper:
    """Reads a driver's display: its RAM buffer, or the (command, byte) writes it makes."""

    def __init__(self, image: Image, driver: Driver) -> None:
        if bool(driver.ram) == bool(driver.writes):
            raise Unsolved("give the display RAM buffer or the function writing to the chip")
        self.image = image
        self.driver = driver
        self.chip = chip(driver.compatible)
        name, _, size = driver.ram.partition(":")
        self.ram = (name, int(size, 0) if size else image.symbol(name).size) if name else None
        if self.ram and not self.ram[1]:
            raise Unsolved(f"{name} has no size: give it as {name}:<bytes>")

    def machine(self, function: str) -> Machine:
        """A fresh run where only the called function and those followed execute."""
        escaped = re.escape(function)
        follow = self.driver.follow
        machine = Machine(self.image, stubbed(self.image, re.compile(f"{escaped}|{follow}")))
        if self.driver.writes:
            machine.record(self.driver.writes)
        return machine

    def display(self, machine: Machine | None) -> bytes:
        """The display RAM: the binary's own before any call, else after the machine's calls."""
        if self.ram:
            return machine.read(*self.ram) if machine else self.image.read(*self.ram)
        return self.chip.ram(machine.writes if machine else [])

    def digits(self) -> tuple[tuple[Position, ...], ...]:
        draw = Call.parse(self.driver.digits)
        shown = digit_frames(draw.digit_count())
        frames: list[bytes] = []
        for digits_shown in shown:
            machine = self.machine(draw.function)
            machine.call(draw.function, draw.values(digits_shown))
            frames.append(self.display(machine))
        return solve_digits(shown, frames, self.chip.bytes_per_grid)

    def icon(self, function: str, source: str, digits: set[Position]) -> list[Led]:
        """An icon's LEDs: a pair as given, or what its call lights, repeated as a timer is."""
        if pair := PAIR.fullmatch(source):
            return [Led(function, Position(int(pair.group(1)), int(pair.group(2))))]
        call = Call.parse(source)
        machine = self.machine(call.function)
        before = self.display(None)
        for _ in range(ICON_CALLS):
            machine.call(call.function, call.values(()))
            lit = icon_positions(
                function, before, self.display(machine), self.chip.bytes_per_grid, digits
            )
            if lit:
                return lit
        raise Unsolved(f"{function}: {ICON_CALLS} calls of {source} lit no bit outside the digits")

    def map(self) -> PanelMap:
        digits = self.digits()
        used = {position for digit in digits for position in digit}
        leds = [led for name, source in self.driver.icons for led in self.icon(name, source, used)]
        return PanelMap(digits, tuple(leds))
