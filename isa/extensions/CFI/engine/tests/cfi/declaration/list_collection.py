from typing import cast

import pytest
from pydantic import ValidationError

from bedrock.cfi.declaration.event.frame_fragment import ProcessorEventFrameFragmentDeclaration
from bedrock.declaration.main import Declaration, validate
from tests.specification import ISA, at, read_yaml, replaced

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
    data = read_yaml(ROOT / file)
    items = cast(list[object], at(data, path))
    with pytest.raises(ValidationError) as caught:
        validate(declaration, replaced(data, path, [*items, items[0]]))
    assert caught.value.errors()[0]["loc"] == path
