from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.reference_set.member_set import SpecificationMemberSetDeclaration
from bedrock.isa.declaration.state_record.field.presence import StateRecordPresenceBitLayoutFieldDeclaration
from bedrock.isa.declaration.state_record.main import StateRecordDeclaration
from bedrock.isa.declaration.state_record.slot.layout import StateRecordLayoutSlotDeclaration
from bedrock.isa.declaration.state_record.slot.registers import StateRecordRegistersSlotDeclaration
from bedrock.isa.declaration.state_value_field import StateValueBitLayoutFieldDeclaration
from tests.specification import ISA, item_files

FILES = item_files(ISA.rglob("state_record.yaml"))


def test_state_records_of_every_module() -> None:
    assert len(FILES) == 5


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_state_record_reads(path: Path) -> None:
    load(StateRecordDeclaration, path)


def test_register_slots() -> None:
    slots = load(StateRecordDeclaration, ISA / "state_records/USER/state_record.yaml").slots
    assert all(isinstance(slot, StateRecordRegistersSlotDeclaration) for slot in slots)
    first, third = slots[0], slots[2]
    assert isinstance(first, StateRecordRegistersSlotDeclaration)
    assert isinstance(first.registers, SpecificationMemberSetDeclaration)
    assert isinstance(third, StateRecordRegistersSlotDeclaration)
    assert isinstance(third.registers, SpecificationReferenceDeclaration)


def test_value_and_presence_fields() -> None:
    record = load(StateRecordDeclaration, ISA / "extensions/VECTOR/state_records/USER/state_record.yaml")
    presence, status = record.slots[0], record.slots[1]
    assert isinstance(presence, StateRecordLayoutSlotDeclaration)
    assert isinstance(status, StateRecordLayoutSlotDeclaration)
    vector = presence.layout.fields[0]
    assert isinstance(vector, StateRecordPresenceBitLayoutFieldDeclaration) and vector.initial == 0
    assert isinstance(status.layout.fields[0], StateValueBitLayoutFieldDeclaration)


def test_presence_names_one_slot() -> None:
    record = load(StateRecordDeclaration, ISA / "extensions/FP/state_records/USER/state_record.yaml")
    slot = record.slots[-1]
    assert isinstance(slot, StateRecordLayoutSlotDeclaration)
    assert [
        field.slots for field in slot.layout.fields if isinstance(field, StateRecordPresenceBitLayoutFieldDeclaration)
    ][1:] == ["FFLAGS", "FSTATUS"]


@pytest.mark.parametrize(
    "field",
    [
        {"kind": "presence", "slots": "A"},
        {"kind": "presence", "slots": "A", "initial": 0, "state": "isa/registers/STATE/FLAGS"},
        {"kind": "value"},
        {"kind": "frame_type"},
    ],
    ids=["presence_without_initial", "presence_with_state", "value_without_state", "frame_kind"],
)
def test_rejects_a_field(field: dict[str, object]) -> None:
    layout = {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", **field}]}
    record = {"title": "t", "description": "d", "align": 8, "slots": [{"name": "S", "layout": layout}]}
    with pytest.raises(ValidationError):
        StateRecordDeclaration.model_validate(record)
