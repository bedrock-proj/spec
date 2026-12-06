from typing import cast

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import Declaration, validate
from bedrock.isa.declaration.condition_code import ConditionCodeDeclaration
from bedrock.isa.declaration.control_register import ControlRegisterDeclaration
from bedrock.isa.declaration.event.frame.main import ProcessorEventFrameDeclaration
from bedrock.isa.declaration.instruction.main import InstructionDeclaration
from bedrock.isa.declaration.memory_order import MemoryOrderDeclaration
from bedrock.isa.declaration.page_table.main import PageTableDeclaration
from bedrock.isa.declaration.size.main import SizeDeclaration
from bedrock.isa.declaration.trigger_slot import TriggerSlotDeclaration
from tests.specification import ISA, at, read_yaml, replaced

ROOT = ISA

PLACES: list[tuple[type[Declaration], str, tuple[str | int, ...]]] = [
    (InstructionDeclaration, "instructions/REPcc/instruction.yaml", ("aliases",)),
    (ControlRegisterDeclaration, "control_registers/PTCR/control_register.yaml", ("layout", "fields", 1, "values")),
    (ProcessorEventFrameDeclaration, "event/frame.yaml", ("slots",)),
    (ProcessorEventFrameDeclaration, "event/frame.yaml", ("payload_slots",)),
    (SizeDeclaration, "size.yaml", ("sizes",)),
    (PageTableDeclaration, "page_table.yaml", ("formats",)),
    (ConditionCodeDeclaration, "condition_code.yaml", ("conditions",)),
    (MemoryOrderDeclaration, "memory_order.yaml", ("orders",)),
    (TriggerSlotDeclaration, "trigger_slot.yaml", ("words",)),
]


@pytest.mark.parametrize(
    ("declaration", "file", "path"), PLACES, ids=lambda value: value.__name__ if isinstance(value, type) else str(value)
)
def test_a_list_collection_place_rejects_a_repeated_name(
    declaration: type[Declaration], file: str, path: tuple[str | int, ...]
) -> None:
    data = read_yaml(ROOT / file)
    items = cast(list[object], at(data, path))
    with pytest.raises(ValidationError) as caught:
        validate(declaration, replaced(data, path, [*items, items[0]]))
    # A layout is a union of a pattern and a reference, and pydantic puts the tag of the branch in the location.
    assert tuple(step for step in caught.value.errors()[0]["loc"] if step != "pattern") == path
