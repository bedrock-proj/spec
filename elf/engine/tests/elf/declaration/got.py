import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.elf.declaration.got import GotDeclaration, GotRelaxationDeclaration
from bedrock.isa.declaration.assembly_string import AssemblyString
from tests.specification import ELF


def test_got_reads() -> None:
    got = load(GotDeclaration, ELF / "got.yaml")
    assert got.align == 8
    assert [slot.name for slot in got.slots] == ["_DYNAMIC", "RESERVED_1", "RESERVED_2"]
    assert len(got.relaxations) == 4


def test_relaxations_are_assembly() -> None:
    relaxation = load(GotDeclaration, ELF / "got.yaml").relaxations[2]
    assert isinstance(relaxation.original, AssemblyString)
    assert (relaxation.original, relaxation.relaxed) == ("CALL [PC + function@gotpcrel32s]", "CALL function@call32s")


def test_rejects_a_relaxation_without_its_result() -> None:
    with pytest.raises(ValidationError):
        GotRelaxationDeclaration.model_validate({"original": "CALL [PC + function@gotpcrel32s]"})
