"""Run one function of a vendor's AArch64 binary (a kernel, a module or a program) and read memory.

Only the called function and those named to follow run; any other call returns 0. Memory the
binary never mapped reads as zeros, and a call through a null pointer returns 0.
"""

from __future__ import annotations

import re
import struct
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from elftools.elf.constants import SH_FLAGS
from elftools.elf.elffile import ELFFile
from elftools.elf.relocation import RelocationSection
from elftools.elf.sections import Section, SymbolTableSection
from elftools.elf.sections import Symbol as ElfSymbol
from unicorn import (
    UC_ARCH_ARM64,
    UC_HOOK_CODE,
    UC_HOOK_MEM_FETCH_UNMAPPED,
    UC_HOOK_MEM_READ_UNMAPPED,
    UC_HOOK_MEM_WRITE_UNMAPPED,
    UC_MEM_FETCH_UNMAPPED,
    UC_MODE_ARM,
    UC_PROT_ALL,
)
from unicorn.arm64_const import (
    UC_ARM64_REG_LR,
    UC_ARM64_REG_PC,
    UC_ARM64_REG_SP,
    UC_ARM64_REG_X0,
    UC_ARM64_REG_X1,
    UC_ARM64_REG_X18,
)
from unicorn.unicorn import Uc

PAGE = 0x1000
BASE = 0x10000000
STUB = 0x08000000
STACK = 0x09000000
STACK_SIZE = 0x100000
TEXT = 0x0A000000
STEP_LIMIT = 10_000_000
RETURN_ZERO = struct.pack("<II", 0xD2800000, 0xD65F03C0)  # mov x0, #0; ret
RET = struct.pack("<I", 0xD65F03C0)
ARGUMENT_REGISTERS = 8

ABS64, ABS32, PREL32 = 257, 258, 261
ADR_LO21, ADR_PAGE, ADR_PAGE_NC, ADD_LO12 = 274, 275, 276, 277
TEST_BRANCH, COND_BRANCH, JUMP26, CALL26 = 279, 280, 282, 283
LOAD_STORE_LO12 = {278: 0, 284: 1, 285: 2, 286: 3, 299: 4}
# Each instruction relocation's immediate field: its width and shift.
IMMEDIATE = {
    ADD_LO12: (12, 10),
    JUMP26: (26, 0),
    CALL26: (26, 0),
    COND_BRANCH: (19, 5),
    TEST_BRANCH: (14, 5),
} | dict.fromkeys(LOAD_STORE_LO12, (12, 10))


UnmappedHook = Callable[["Engine", int, int, int, int, object], bool]
CodeHook = Callable[["Engine", int, int, object], None]


class Engine(Protocol):
    """The calls made on Unicorn's machine, typed."""

    def mem_map(self, address: int, size: int, perms: int) -> None: ...
    def mem_write(self, address: int, data: bytes) -> None: ...
    def mem_read(self, address: int, size: int) -> bytearray: ...
    def reg_write(self, reg_id: int, value: int) -> None: ...
    def reg_read(self, reg_id: int) -> int: ...
    def hook_add(
        self,
        htype: int,
        callback: UnmappedHook | CodeHook,
        user_data: object = None,
        begin: int = 1,
        end: int = 0,
    ) -> int: ...
    def emu_start(self, begin: int, until: int, timeout: int = 0, count: int = 0) -> None: ...


class EmulationError(Exception):
    pass


@dataclass(frozen=True)
class Symbol:
    address: int
    size: int
    function: bool


def page_down(address: int) -> int:
    return address & ~(PAGE - 1)


def page_up(address: int) -> int:
    return page_down(address + PAGE - 1)


def bits(value: int, width: int, shift: int) -> int:
    return (value & ((1 << width) - 1)) << shift


def relocated(word: int, kind: int, target: int, place: int) -> int:
    """An instruction or data word with its relocation applied."""
    if kind in (PREL32, ABS32):
        return (target - place if kind == PREL32 else target) & 0xFFFFFFFF
    if kind in (ADR_PAGE, ADR_PAGE_NC, ADR_LO21):
        delta = target - place if kind == ADR_LO21 else (page_down(target) - page_down(place)) >> 12
        fields = bits(-1, 2, 29) | bits(-1, 19, 5)
        return word & ~fields | bits(delta, 2, 29) | bits(delta >> 2, 19, 5)
    if kind not in IMMEDIATE:
        raise EmulationError(f"relocation type {kind} not handled")
    width, shift = IMMEDIATE[kind]
    if kind == ADD_LO12:
        value = target
    elif kind in LOAD_STORE_LO12:
        value = (target & 0xFFF) >> LOAD_STORE_LO12[kind]
    else:
        value = (target - place) >> 2
    return word & ~bits(-1, width, shift) | bits(value, width, shift)


class Image:
    """The binary's allocated sections, laid out from BASE, and its symbols."""

    def __init__(self, path: Path) -> None:
        with path.open("rb") as stream:
            elf = ELFFile(stream)
            if elf["e_machine"] != "EM_AARCH64":
                raise EmulationError(f"{path}: {elf['e_machine']}, only AArch64 is handled")
            relocatable = elf["e_type"] == "ET_REL"
            allocated = [
                (index, section)
                for index, section in enumerate(elf.iter_sections())
                if section["sh_flags"] & SH_FLAGS.SHF_ALLOC and section["sh_size"]
            ]
            self.base_of = self.lay_out(allocated, relocatable)
            end = max(self.base_of[i] + s["sh_size"] for i, s in allocated)
            self.memory = bytearray(page_up(end - BASE))
            for index, section in allocated:
                if section["sh_type"] != "SHT_NOBITS":
                    offset = self.base_of[index] - BASE
                    self.memory[offset : offset + section["sh_size"]] = section.data()
            self.symbols = self.read_symbols(elf, relocatable)
            if relocatable:
                self.relocate(elf)

    def lay_out(
        self, allocated: Sequence[tuple[int, Section]], relocatable: bool
    ) -> dict[int, int]:
        """Sections' run addresses: a module's packed from BASE, a linked binary's shifted to it."""
        self.bias = 0
        base_of: dict[int, int] = {}
        if relocatable:
            cursor = BASE
            for index, section in allocated:
                align = max(section["sh_addralign"], 1)
                cursor = (cursor + align - 1) // align * align
                base_of[index] = cursor
                cursor += section["sh_size"]
            return base_of
        self.bias = page_down(min(section["sh_addr"] for _, section in allocated)) - BASE
        return {index: section["sh_addr"] - self.bias for index, section in allocated}

    def address(self, symbol: ElfSymbol, relocatable: bool) -> int | None:
        index = symbol["st_shndx"]
        if index == "SHN_UNDEF":
            return None
        if not isinstance(index, int):
            return symbol["st_value"]
        if relocatable:
            return self.base_of[index] + symbol["st_value"] if index in self.base_of else None
        return symbol["st_value"] - self.bias

    def read_symbols(self, elf: ELFFile, relocatable: bool) -> dict[str, Symbol]:
        table = elf.get_section_by_name(".symtab") or elf.get_section_by_name(".dynsym")
        if not isinstance(table, SymbolTableSection):
            raise EmulationError("no symbol table")
        self.table = table
        symbols: dict[str, Symbol] = {}
        for symbol in table.iter_symbols():
            address = self.address(symbol, relocatable)
            if symbol.name and address is not None and symbol["st_info"]["type"] != "STT_SECTION":
                function = symbol["st_info"]["type"] == "STT_FUNC"
                symbols.setdefault(symbol.name, Symbol(address, symbol["st_size"], function))
        return symbols

    def relocate(self, elf: ELFFile) -> None:
        for section in elf.iter_sections():
            if not isinstance(section, RelocationSection) or section["sh_info"] not in self.base_of:
                continue
            start = self.base_of[section["sh_info"]]
            for entry in section.iter_relocations():
                symbol = self.table.get_symbol(entry["r_info_sym"])
                address = self.address(symbol, True)
                target = (STUB if address is None else address) + entry["r_addend"]
                place = start + entry["r_offset"]
                self.patch(entry["r_info_type"], target, place)

    def patch(self, kind: int, target: int, place: int) -> None:
        offset = place - BASE
        if kind == ABS64:
            self.memory[offset : offset + 8] = struct.pack("<Q", target & (1 << 64) - 1)
            return
        (word,) = struct.unpack_from("<I", self.memory, offset)
        struct.pack_into("<I", self.memory, offset, relocated(word, kind, target, place))

    def read(self, name: str, size: int) -> bytes:
        """Memory as the binary starts, before any call."""
        offset = self.symbol(name).address - BASE
        return bytes(self.memory[offset : offset + size])

    def symbol(self, name: str) -> Symbol:
        if name not in self.symbols:
            raise EmulationError(f"no symbol {name}")
        return self.symbols[name]


def stubbed(image: Image, follow: re.Pattern[str]) -> bytes:
    """The image with every function that does not match follow returning 0 at once.

    An alias of a followed function, another name at its address, is not stubbed.
    """
    memory = bytearray(image.memory)
    running = {s.address for name, s in image.symbols.items() if follow.fullmatch(name)}
    for symbol in image.symbols.values():
        offset = symbol.address - BASE
        if symbol.function and symbol.address not in running and 0 <= offset < len(memory):
            stub = RETURN_ZERO if symbol.size >= len(RETURN_ZERO) else RET
            memory[offset : offset + len(stub)] = stub
    return bytes(memory)


def arm64() -> Engine:
    return Uc(UC_ARCH_ARM64, UC_MODE_ARM)


class Machine:
    """One run of the binary: calls on it share memory, as the vendor's timer and switches do."""

    def __init__(self, image: Image, memory: bytes) -> None:
        self.image = image
        self.uc = arm64()
        self.uc.mem_map(BASE, len(memory), UC_PROT_ALL)
        self.uc.mem_write(BASE, memory)
        self.uc.mem_map(STUB, PAGE, UC_PROT_ALL)
        self.uc.mem_write(STUB, RETURN_ZERO * (PAGE // len(RETURN_ZERO)))
        self.uc.mem_map(STACK, 2 * STACK_SIZE, UC_PROT_ALL)
        self.uc.mem_map(TEXT, PAGE, UC_PROT_ALL)
        self.uc.hook_add(
            UC_HOOK_MEM_READ_UNMAPPED | UC_HOOK_MEM_WRITE_UNMAPPED | UC_HOOK_MEM_FETCH_UNMAPPED,
            self.map_unmapped,
        )
        self.writes: list[tuple[int, int]] = []

    def record(self, function: str) -> None:
        """Keep each call to function, stubbed, as the (command, byte) of its first arguments."""
        address = self.image.symbol(function).address
        self.uc.hook_add(UC_HOOK_CODE, self.recorded, None, address, address)

    def recorded(self, uc: Engine, *_: object) -> None:
        self.writes.append((uc.reg_read(UC_ARM64_REG_X0), uc.reg_read(UC_ARM64_REG_X1)))

    def call(self, function: str, arguments: Sequence[int | str]) -> None:
        """Run function to its return; a text argument is passed as a pointer to its bytes."""
        if len(arguments) > ARGUMENT_REGISTERS:
            raise EmulationError(f"{function}: more than {ARGUMENT_REGISTERS} arguments")
        returned = STUB + PAGE - len(RETURN_ZERO)
        text = TEXT
        for register, argument in enumerate(arguments):
            self.uc.reg_write(
                UC_ARM64_REG_X0 + register, text if isinstance(argument, str) else argument
            )
            if isinstance(argument, str):
                self.uc.mem_write(text, argument.encode() + b"\0")
                text += len(argument) + 1
        self.uc.reg_write(UC_ARM64_REG_SP, STACK + STACK_SIZE)
        self.uc.reg_write(UC_ARM64_REG_X18, STACK + STACK_SIZE)
        self.uc.reg_write(UC_ARM64_REG_LR, returned)
        self.uc.emu_start(self.image.symbol(function).address, returned, count=STEP_LIMIT)
        if self.uc.reg_read(UC_ARM64_REG_PC) != returned:
            raise EmulationError(f"{function} did not return within {STEP_LIMIT} steps")

    def read(self, name: str, size: int) -> bytes:
        return bytes(self.uc.mem_read(self.image.symbol(name).address, size))

    @staticmethod
    def map_unmapped(uc: Engine, access: int, address: int, *_: object) -> bool:
        page = page_down(address)
        uc.mem_map(page, PAGE, UC_PROT_ALL)
        if access == UC_MEM_FETCH_UNMAPPED:
            uc.mem_write(page, RETURN_ZERO * (PAGE // len(RETURN_ZERO)))
        return True
