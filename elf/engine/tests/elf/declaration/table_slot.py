import pytest
from pydantic import ValidationError

from bedrock.elf.declaration.table_slot import TableSlotDeclaration


def test_slot_reads() -> None:
    assert TableSlotDeclaration.model_validate({"name": "self", "description": "d"}).name == "self"


def test_rejects_a_slot_with_an_offset() -> None:
    with pytest.raises(ValidationError):
        TableSlotDeclaration.model_validate({"name": "self", "description": "d", "offset": 0})
