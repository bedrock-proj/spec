from typing import cast

import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.load_error import DeclarationLoadError
from bedrock.declaration.main import load, read_yaml
from bedrock.isa.declaration.event.frame.main import ProcessorEventFrameDeclaration
from bedrock.isa.declaration.event.frame.slot.layout import ProcessorEventFrameLayoutSlotDeclaration
from bedrock.isa.declaration.event.frame.slot.register import ProcessorEventFrameRegisterSlotDeclaration
from tests.specification import ISA

FRAME = ISA / "event/frame.yaml"


def test_frame_reads() -> None:
    frame = load(ProcessorEventFrameDeclaration, FRAME.parent)
    assert frame.align == 16
    assert [slot.name for slot in frame.payload_slots][:1] == ["ERROR_CODE"]


def test_slot_branches() -> None:
    slots = load(ProcessorEventFrameDeclaration, FRAME.parent).slots
    control = slots[0]
    assert isinstance(control, ProcessorEventFrameLayoutSlotDeclaration)
    assert isinstance(control.layout, GenericBitLayoutPatternDeclaration)
    kinds = {field.name: field.kind for field in control.layout.fields}
    assert (kinds["STATUS"], kinds["FRAME_TYPE"]) == ("value", "frame_type")
    saved_pc = next(slot for slot in slots if slot.name == "SAVED_PC")
    assert isinstance(saved_pc, ProcessorEventFrameRegisterSlotDeclaration)
    assert saved_pc.register_.path[-1] == "PC"


def test_a_register_slot_needs_its_register() -> None:
    with pytest.raises(ValidationError):
        ProcessorEventFrameRegisterSlotDeclaration.model_validate({"name": "SAVED_PC"})


def test_cfi_fragment_is_not_the_frame() -> None:
    with pytest.raises(DeclarationLoadError):
        load(ProcessorEventFrameDeclaration, ISA / "extensions/CFI/event")


def test_rejects_a_state_record_kind() -> None:
    data = cast(dict[str, object], read_yaml(FRAME))
    layout = {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", "kind": "presence"}]}
    with pytest.raises(ValidationError):
        ProcessorEventFrameDeclaration.model_validate(
            {**data, "slots": [{"name": "S", "description": "d", "layout": layout}]}
        )
