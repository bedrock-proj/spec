import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load
from bedrock.declaration.tagged_reference import TaggedSpecificationReference
from bedrock.isa.declaration.opcode_space.main import OpcodeSpaceDeclaration, OpcodeSpaceEventsDeclaration
from tests.specification import ISA


def test_opcode_space_reads() -> None:
    space = load(OpcodeSpaceDeclaration, ISA)
    assert space.events.truncated.path == ("event", "EXCEPTION", "TRUNCATED_INSTRUCTION")
    assert {name: (header.header, header.bytes) for name, header in space.spaces.items()} == {
        "EXTRASHORT": ("0", 1),
        "SHORT": ("10", 2),
    }


def test_rejects_an_unknown_event() -> None:
    reference = TaggedSpecificationReference("isa/event/EXCEPTION/INVALID_OPCODE")
    events = dict.fromkeys(["default", "reserved_value", "unavailable", "operand_relation", "truncated"], reference)
    OpcodeSpaceEventsDeclaration.model_validate(events)
    with pytest.raises(ValidationError):
        OpcodeSpaceEventsDeclaration.model_validate({**events, "misaligned": reference})
