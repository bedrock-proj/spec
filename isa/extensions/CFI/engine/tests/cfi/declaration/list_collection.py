import pytest

from bedrock.cfi.declaration.event.frame_fragment import ProcessorEventFrameFragmentDeclaration
from bedrock.declaration.main import Declaration
from tests.specification import ISA, assert_rejects_a_repeated_name

ROOT = ISA

PLACES: list[tuple[type[Declaration], str, tuple[str | int, ...]]] = [
    (ProcessorEventFrameFragmentDeclaration, "extensions/CFI/event/frame.yaml", ("slots",)),
]


@pytest.mark.parametrize(
    ("declaration", "file", "path"), PLACES, ids=lambda value: value.__name__ if isinstance(value, type) else str(value)
)
def test_a_list_collection_place_rejects_a_repeated_name(
    declaration: type[Declaration], file: str, path: tuple[str | int, ...]
) -> None:
    assert_rejects_a_repeated_name(declaration, ROOT, file, path)
