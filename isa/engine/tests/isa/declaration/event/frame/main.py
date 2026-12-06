from typing import cast

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.isa.declaration.event.frame.field.delivery import ProcessorEventFrameDeliveryBitLayoutFieldDeclaration
from bedrock.isa.declaration.event.frame.main import ProcessorEventFrameDeclaration
from bedrock.isa.declaration.event.frame.slot.layout import ProcessorEventFrameLayoutSlotDeclaration
from bedrock.isa.declaration.event.frame.slot.register import ProcessorEventFrameRegisterSlotDeclaration
from bedrock.isa.declaration.state_value_field import StateValueBitLayoutFieldDeclaration
from tests.specification import ISA, read_yaml

FRAME = ISA / "event/frame.yaml"


def test_frame_reads() -> None:
    frame = load(ProcessorEventFrameDeclaration, FRAME)
    assert frame.align == 16
    assert [slot.name for slot in frame.payload_slots][:1] == ["ERROR_CODE"]


def test_slot_shapes() -> None:
    slots = load(ProcessorEventFrameDeclaration, FRAME).slots
    control = slots[0]
    assert isinstance(control, ProcessorEventFrameLayoutSlotDeclaration)
    kinds = {field.name: type(field) for field in control.layout.fields}
    assert kinds["STATUS"] is StateValueBitLayoutFieldDeclaration
    assert kinds["FRAME_TYPE"] is ProcessorEventFrameDeliveryBitLayoutFieldDeclaration
    saved_pc = next(slot for slot in slots if slot.name == "SAVED_PC")
    assert isinstance(saved_pc, ProcessorEventFrameRegisterSlotDeclaration)


def test_cfi_fragment_is_not_the_frame() -> None:
    with pytest.raises(ValidationError):
        load(ProcessorEventFrameDeclaration, ISA / "extensions/CFI/event/frame.yaml")


def test_rejects_a_presence_field() -> None:
    data = cast(dict[str, object], read_yaml(FRAME))
    layout = {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", "kind": "presence"}]}
    with pytest.raises(ValidationError):
        ProcessorEventFrameDeclaration.model_validate(
            {**data, "slots": [{"name": "S", "description": "d", "layout": layout}]}
        )
