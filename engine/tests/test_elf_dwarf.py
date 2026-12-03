from __future__ import annotations

from pathlib import Path

import pytest
from elf_tree import SPEC, elf_tree, replace

from bedrock.elf.abi import load_elf
from bedrock.elf.dwarf import DwarfNumbers
from bedrock.errors import LoadError


def test_numbers_of_the_registers() -> None:
    spec = load_elf(SPEC)
    dwarf = spec.registry.get("elf/DWARF")
    assert isinstance(dwarf, DwarfNumbers)
    numbers = {register.name: number for number, register in dwarf.assigned(spec.registry)}
    assert (numbers["R15"], numbers["SP"], numbers["PC"], numbers["STATUS"]) == (15, 16, 17, 19)
    assert [numbers[name] for name in ("CS", "DS", "SS", "XS", "GS0", "GS4")] == [48, 49, 50, 51, 52, 56]
    assert (numbers["FSTATUS"], numbers["V31"], numbers["P15"]) == (58, 95, 111)
    assert dwarf.return_address.get().name == "PC"


def test_return_address_without_a_number(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/dwarf.yaml", "return_address: isa/registers/SPECIAL/PC", "return_address: isa/registers/LINK/LPC"
    )
    with pytest.raises(LoadError, match="LPC has no number"):
        load_elf(root)


def test_overlapping_ranges(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(root / "elf/dwarf.yaml", "{number: 32, registers:", "{number: 33, registers:")
    with pytest.raises(LoadError, match="48 is the number of"):
        load_elf(root)


def test_register_twice(tmp_path: Path) -> None:
    root = elf_tree(tmp_path)
    replace(
        root / "elf/dwarf.yaml",
        "{number: 16, register: isa/registers/SPECIAL/SP}",
        "{number: 16, register: isa/registers/GENERAL/R0}",
    )
    with pytest.raises(LoadError, match="R0 has two numbers"):
        load_elf(root)
