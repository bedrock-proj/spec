from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.stack_record.main import StackRecordDeclaration
from bedrock.isa.declaration.stack_record.slot.named import StackRecordNamedSlotDeclaration
from bedrock.isa.declaration.stack_record.slot.register import StackRecordRegisterSlotDeclaration
from tests.specification import ISA, item_files

FILES = item_files(ISA.rglob("stack_record.yaml"))


def test_stack_records_of_every_module() -> None:
    assert len(FILES) == 6


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_stack_record_reads(path: Path) -> None:
    load(StackRecordDeclaration, path.parent)


def test_register_and_named_slots() -> None:
    path = ISA / "extensions/CFI/stack_records/PROTECTED_NEAR_RETURN/stack_record.yaml"
    register, named = load(StackRecordDeclaration, path.parent).slots
    assert isinstance(register, StackRecordRegisterSlotDeclaration)
    assert register.register_.path == ("registers", "SPECIAL", "PC")
    assert isinstance(named, StackRecordNamedSlotDeclaration) and named.name == "PA"


@pytest.mark.parametrize(
    "slot",
    [{"name": "PC", "register": "isa/registers/SPECIAL/PC"}, {"name": "A"}, {"description": "d"}],
    ids=["named_register", "name_without_description", "description_without_name"],
)
def test_rejects_a_slot(slot: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        StackRecordDeclaration.model_validate({"title": "t", "description": "d", "align": 8, "slots": [slot]})


def test_a_register_slot_needs_its_register() -> None:
    with pytest.raises(ValidationError):
        StackRecordRegisterSlotDeclaration.model_validate({})
