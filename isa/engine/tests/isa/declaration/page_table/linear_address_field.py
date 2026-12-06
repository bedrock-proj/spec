import pytest
from pydantic import ValidationError

from bedrock.isa.declaration.page_table.linear_address_field import PageTableLinearAddressBitLayoutFieldDeclaration


def test_index_field_reads() -> None:
    field = PageTableLinearAddressBitLayoutFieldDeclaration.model_validate(
        {"name": "L3", "letter": "c", "kind": "index"}
    )
    assert field.kind == "index"


@pytest.mark.parametrize(
    "data",
    [
        {"level": "L3", "letter": "c"},
        {"name": "L3", "letter": "c", "kind": "level"},
        {"name": "L3", "letter": "c"},
        {"name": "L3", "letter": "c", "kind": "index", "description": "d"},
    ],
    ids=["old level form", "unknown kind", "no kind", "description"],
)
def test_rejects(data: dict[str, str]) -> None:
    with pytest.raises(ValidationError):
        PageTableLinearAddressBitLayoutFieldDeclaration.model_validate(data)
