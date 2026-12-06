import pytest
from pydantic import ValidationError

from bedrock.cfi.declaration.event.frame_fragment import ProcessorEventFrameFragmentDeclaration
from bedrock.declaration.layout.main import GenericBitLayoutPatternDeclaration
from bedrock.declaration.main import load
from tests.specification import ISA


def test_frame_fragment_reads() -> None:
    (slot,) = load(ProcessorEventFrameFragmentDeclaration, ISA / "extensions/CFI/event").slots
    assert slot.name == "FRAME_CONTROL"
    assert (slot.augments.path, slot.augments.members) == (("event", "frame"), ("FRAME_CONTROL",))
    assert isinstance(slot.layout, GenericBitLayoutPatternDeclaration)
    assert [field.name for field in slot.layout.fields] == ["SAVED_LANDING_PENDING"]


def test_rejects_a_key_of_the_base_frame() -> None:
    with pytest.raises(ValidationError):
        ProcessorEventFrameFragmentDeclaration.model_validate({"align": 16, "slots": []})
