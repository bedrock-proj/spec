"""DWARF register numbers (elf-abi/dwarf-registers, U-163)."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from bedrock.declaration.error import LoadError
from bedrock.declaration.path import Path
from bedrock.elf.dwarf import DwarfNumbers
from bedrock.elf.dwarf.number.column import EventReturnColumn
from bedrock.elf.dwarf.number.control_register import ControlRegisterNumbers
from bedrock.elf.dwarf.number.register import RegisterNumbers
from bedrock.elf.dwarf.number.vendor import VendorNumbers
from bedrock.elf.dwarf.reserved import ReservedNumbers
from bedrock.elf.specification import ElfAbi


def _dwarf(elf: ElfAbi) -> DwarfNumbers:
    return elf.require(Path.parse("elf/DWARF"), DwarfNumbers)


def test_numbers_of_the_registers(elf: ElfAbi) -> None:
    numbers = {register.name: number for number, register in _dwarf(elf).assigned(elf.isa)}
    assert (numbers["R15"], numbers["SP"], numbers["PC"], numbers["STATUS"]) == (15, 16, 17, 19)
    assert (numbers["LPC"], numbers["LPA"]) == (20, 21)
    assert [numbers[name] for name in ("CS", "DS", "SS", "XS", "GS0", "GS4")] == [48, 49, 50, 51, 52, 56]
    assert (numbers["FSTATUS"], numbers["VSTATUS"], numbers["V31"], numbers["P15"]) == (58, 59, 95, 111)


def test_rows_in_number_order(elf: ElfAbi) -> None:
    rows = _dwarf(elf).rows(elf.isa)
    spans = [(row.first, row.last) for row in rows]
    assert spans[:7] == [(0, 15), (16, 16), (17, 17), (18, 19), (20, 21), (22, 22), (23, 31)]
    assert spans[-4:] == [(112, 3071), (3072, 4095), (4096, 4096 + 2**16 - 1), (4096 + 2**16, None)]
    reserved = [(row.first, row.last) for row in rows if isinstance(row.entry, ReservedNumbers)]
    assert reserved == [(23, 31), (60, 63), (112, 3071), (4096 + 2**16, None)]
    assert [row.first for row in rows if row.return_address] == [17]


def test_rows_without_a_register(elf: ElfAbi) -> None:
    found = [
        (row.first, row.entry)
        for row in _dwarf(elf).rows(elf.isa)
        if not isinstance(row.entry, ReservedNumbers) and not row.registers
    ]
    assert [first for first, _ in found] == [22, 3072, 4096]
    assert isinstance(found[0][1], EventReturnColumn)
    assert isinstance(found[1][1], VendorNumbers)
    assert isinstance(found[2][1], ControlRegisterNumbers)


def test_extension_registers_require_their_extension(elf: ElfAbi) -> None:
    required = {
        row.registers[0].name: row.entry.requires.target.name
        for row in _dwarf(elf).rows(elf.isa)
        if isinstance(row.entry, RegisterNumbers) and row.entry.requires is not None
    }
    assert required == {"F0": "FP", "FFLAGS": "FP", "VSTATUS": "VECTOR", "V0": "VECTOR", "P0": "VECTOR"}


def test_return_address_without_a_number(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="DFA has no number"):
        changed(
            ("elf/dwarf.yaml", "return_address: isa/registers/SPECIAL/PC", "return_address: isa/registers/HIDDEN/DFA")
        )


def test_overlapping_ranges(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="48 is the number of"):
        changed(("elf/dwarf.yaml", "{number: 32, requires:", "{number: 33, requires:"))


def test_vendor_numbers_overlapping_the_control_registers(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="4096 is the number of the vendor numbers and the control registers"):
        changed(("elf/dwarf.yaml", "vendor_numbers: 1024", "vendor_numbers: 1025"))


def test_register_twice(changed: Callable[..., ElfAbi]) -> None:
    with pytest.raises(LoadError, match="R0 has two numbers"):
        changed(
            (
                "elf/dwarf.yaml",
                "{number: 16, register: isa/registers/SPECIAL/SP}",
                "{number: 16, register: isa/registers/GENERAL/R0}",
            )
        )
