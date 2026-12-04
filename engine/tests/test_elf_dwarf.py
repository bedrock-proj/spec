from __future__ import annotations

import pytest
from conftest import ElfTree, replace

from bedrock.elf.abi import ElfSpec
from bedrock.elf.dwarf import ControlRegisterNumbers, DwarfNumbers, EventReturnColumn, VendorNumbers
from bedrock.errors import LoadError
from bedrock.loader.registry import Registry


def _dwarf(spec: ElfSpec) -> tuple[DwarfNumbers, Registry]:
    return spec.registry.get("elf/DWARF", DwarfNumbers), spec.registry


def test_numbers_of_the_registers(elf_spec: ElfSpec) -> None:
    dwarf, registry = _dwarf(elf_spec)
    numbers = {register.name: number for number, register in dwarf.assigned(registry)}
    assert (numbers["R15"], numbers["SP"], numbers["PC"], numbers["STATUS"]) == (15, 16, 17, 19)
    assert (numbers["LPC"], numbers["LPA"]) == (20, 21)
    assert [numbers[name] for name in ("CS", "DS", "SS", "XS", "GS0", "GS4")] == [48, 49, 50, 51, 52, 56]
    assert (numbers["FSTATUS"], numbers["VSTATUS"], numbers["V31"], numbers["P15"]) == (58, 59, 95, 111)
    assert dwarf.return_address.get().name == "PC"


def test_extension_registers_require_their_extension(elf_spec: ElfSpec) -> None:
    dwarf, registry = _dwarf(elf_spec)
    required = {
        register.name: entry.requires.get().name if entry.requires is not None else None
        for entry in dwarf.numbers
        for register in entry.registers(registry)
    }
    assert (required["F0"], required["FFLAGS"], required["VSTATUS"], required["P0"]) == ("FP", "FP", "VECTOR", "VECTOR")
    assert (required["R0"], required["LPC"], required["FLAGS"]) == (None, None, None)


def test_numbers_without_a_register(elf_spec: ElfSpec) -> None:
    dwarf, registry = _dwarf(elf_spec)
    spans = {
        type(entry): (entry.number, entry.number + entry.count(registry) - 1)
        for entry in dwarf.numbers
        if not entry.registers(registry)
    }
    assert spans == {
        EventReturnColumn: (22, 22),
        VendorNumbers: (3072, 4095),
        ControlRegisterNumbers: (4096, 4096 + 2**16 - 1),
    }


def test_return_address_without_a_number(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/dwarf.yaml", "return_address: isa/registers/SPECIAL/PC", "return_address: isa/registers/HIDDEN/DFA"
    )
    with pytest.raises(LoadError, match="DFA has no number"):
        elf_tree.load()


def test_overlapping_ranges(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/dwarf.yaml", "{number: 32, requires:", "{number: 33, requires:")
    with pytest.raises(LoadError, match="48 is the number of"):
        elf_tree.load()


def test_vendor_numbers_overlapping_the_control_registers(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(root / "elf/dwarf.yaml", "vendor_numbers: 1024", "vendor_numbers: 1025")
    with pytest.raises(LoadError, match="4096 is the number of the vendor numbers and the control registers"):
        elf_tree.load()


def test_register_twice(elf_tree: ElfTree) -> None:
    root = elf_tree.root
    replace(
        root / "elf/dwarf.yaml",
        "{number: 16, register: isa/registers/SPECIAL/SP}",
        "{number: 16, register: isa/registers/GENERAL/R0}",
    )
    with pytest.raises(LoadError, match="R0 has two numbers"):
        elf_tree.load()
