import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.reference_set.member_set import SpecificationMemberSetDeclaration
from bedrock.elf.declaration.dwarf.main import DwarfDeclaration
from bedrock.elf.declaration.dwarf.number.column import DwarfColumnNumberDeclaration
from bedrock.elf.declaration.dwarf.number.control_register import DwarfControlRegisterNumberDeclaration
from bedrock.elf.declaration.dwarf.number.register import DwarfRegisterNumberDeclaration
from bedrock.elf.declaration.dwarf.number.vendor import DwarfVendorNumberDeclaration
from tests.specification import ELF


def test_dwarf_numbers_read_by_shape() -> None:
    dwarf = load(DwarfDeclaration, ELF / "dwarf.yaml")
    assert dwarf.return_address.path == ("registers", "SPECIAL", "PC")
    numbers = {number.number: number for number in dwarf.numbers}
    general, sp = numbers[0], numbers[16]
    assert isinstance(general, DwarfRegisterNumberDeclaration)
    assert isinstance(general.registers, SpecificationMemberSetDeclaration)
    assert isinstance(sp, DwarfRegisterNumberDeclaration)
    assert isinstance(sp.registers, SpecificationReferenceDeclaration)
    assert isinstance(numbers[22], DwarfColumnNumberDeclaration)
    vendor = numbers[3072]
    assert isinstance(vendor, DwarfVendorNumberDeclaration) and vendor.vendor_numbers == 1024
    assert isinstance(numbers[4096], DwarfControlRegisterNumberDeclaration)


def test_rejects_a_number_that_stands_for_nothing() -> None:
    with pytest.raises(ValidationError):
        DwarfDeclaration.model_validate({"return_address": "isa/registers/SPECIAL/PC", "numbers": [{"number": 0}]})
