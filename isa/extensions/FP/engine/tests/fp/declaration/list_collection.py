import pytest

from bedrock.declaration.main import Declaration
from bedrock.fp.declaration.float_condition import FloatConditionDeclaration
from bedrock.fp.declaration.instruction.main import InstructionDeclaration
from tests.specification import ISA, assert_rejects_a_repeated_name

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
    assert_rejects_a_repeated_name(declaration, ROOT, file, path)
