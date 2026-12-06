import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.reference_set.member_set import SpecificationMemberSetDeclaration
from bedrock.elf.declaration.dwarf import DwarfDeclaration
from tests.specification import ELF


def test_dwarf_numbers_are_one_record() -> None:
    dwarf = load(DwarfDeclaration, ELF / "dwarf.yaml")
    assert dwarf.return_address.path == ("registers", "SPECIAL", "PC")
    numbers = {number.number: number for number in dwarf.numbers}
    assert isinstance(numbers[0].registers, SpecificationMemberSetDeclaration)
    assert isinstance(numbers[16].registers, SpecificationReferenceDeclaration)
    assert numbers[22].column == "event_return_address"
    assert numbers[3072].vendor_numbers == 1024
    assert numbers[4096].control_registers == "selector"


@pytest.mark.parametrize("number", [{"number": 0, "column": "pc"}, {"number": 0, "control_registers": "index"}])
def test_rejects_an_unknown_word(number: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        DwarfDeclaration.model_validate({"return_address": "isa/registers/SPECIAL/PC", "numbers": [number]})
