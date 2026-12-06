from typing import cast

import pytest
from pydantic import ValidationError

from bedrock.declaration.main import Declaration, validate
from bedrock.fp.declaration.float_condition import FloatConditionDeclaration
from bedrock.fp.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA, at, read_yaml, replaced

ROOT = ISA

PLACES: list[tuple[type[Declaration], str, tuple[str | int, ...]]] = [
    (FloatConditionDeclaration, "extensions/FP/float_condition.yaml", ("conditions",)),
    (
        InstructionDeclaration,
        "extensions/FP/instructions/FMOVCR/instruction.yaml",
        ("forms", 0, "payload", 0, "values"),
    ),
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
    assert caught.value.errors()[0]["loc"] == path
