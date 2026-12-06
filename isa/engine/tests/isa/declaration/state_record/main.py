from pathlib import Path

import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.reference_set.member_set import SpecificationMemberSetDeclaration
from bedrock.isa.declaration.state_record.field import StateRecordBitLayoutFieldDeclaration
from bedrock.isa.declaration.state_record.main import StateRecordDeclaration
from bedrock.isa.declaration.state_record.slot.layout import StateRecordLayoutSlotDeclaration
from bedrock.isa.declaration.state_record.slot.registers import StateRecordRegistersSlotDeclaration
from tests.specification import ISA, item_files

FILES = item_files(ISA.rglob("state_record.yaml"))


def test_state_records_of_every_module() -> None:
    assert len(FILES) == 5


@pytest.mark.parametrize("path", FILES, ids=lambda path: str(path.relative_to(ISA)))
def test_every_state_record_reads(path: Path) -> None:
    load(StateRecordDeclaration, path)


def test_register_slots() -> None:
    slots = load(StateRecordDeclaration, ISA / "state_records/USER/state_record.yaml").slots
    first, third = slots[0], slots[2]
    assert isinstance(first, StateRecordRegistersSlotDeclaration)
    assert isinstance(first.registers, SpecificationMemberSetDeclaration)
    assert isinstance(third, StateRecordRegistersSlotDeclaration)
    assert isinstance(third.registers, SpecificationReferenceDeclaration)


def _fields(path: str, slot: int) -> list[StateRecordBitLayoutFieldDeclaration]:
    record = load(StateRecordDeclaration, ISA / path / "state_record.yaml").slots[slot]
    assert isinstance(record, StateRecordLayoutSlotDeclaration)
    assert isinstance(record.layout, GenericBitLayoutPatternDeclaration)
    return list(record.layout.fields)


def test_value_and_presence_fields() -> None:
    vector = _fields("extensions/VECTOR/state_records/USER", 0)[0]
    assert (vector.kind, vector.initial) == ("presence", 0)
    status = _fields("extensions/VECTOR/state_records/USER", 1)[0]
    assert status.kind == "value" and status.state is not None


def test_presence_names_one_slot() -> None:
    fields = _fields("extensions/FP/state_records/USER", -1)
    assert [field.slots for field in fields if field.kind == "presence"][1:] == ["FFLAGS", "FSTATUS"]


@pytest.mark.parametrize("kind", ["frame_type", "number"])
def test_rejects_a_kind_of_another_layout(kind: str) -> None:
    layout = {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", "kind": kind}]}
    record = {"title": "t", "description": "d", "align": 8, "slots": [{"name": "S", "layout": layout}]}
    with pytest.raises(ValidationError):
        StateRecordDeclaration.model_validate(record)
