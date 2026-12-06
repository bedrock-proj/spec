import pytest

from bedrock.c_abi.declaration.atomics import AtomicsDeclaration
from bedrock.c_abi.declaration.types import CTypesDeclaration
from bedrock.declaration.main import Declaration
from tests.specification import C_ABI, assert_rejects_a_repeated_name

ROOT = C_ABI

PLACES: list[tuple[type[Declaration], str, tuple[str | int, ...]]] = [
    (CTypesDeclaration, "types.yaml", ("types",)),
    (AtomicsDeclaration, "atomics.yaml", ("primitives",)),
    (AtomicsDeclaration, "atomics.yaml", ("rmw",)),
]


@pytest.mark.parametrize(
    ("declaration", "file", "path"), PLACES, ids=lambda value: value.__name__ if isinstance(value, type) else str(value)
)
def test_a_list_collection_place_rejects_a_repeated_name(
    declaration: type[Declaration], file: str, path: tuple[str | int, ...]
) -> None:
    assert_rejects_a_repeated_name(declaration, ROOT, file, path)
