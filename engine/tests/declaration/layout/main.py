import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.field.described import DescribedBitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration, GenericBitLayoutDeclaration

PTCR_LIKE = {
    "pattern": "________RRRR__________TTTP",
    "fields": [
        {"name": "ROOT_PAGE", "letter": "R", "description": "Root."},
        {
            "name": "TT",
            "letter": "T",
            "description": "Format.",
            "values": [{"name": "LA45", "value": 0b010, "description": "LA45."}],
        },
    ],
}


def test_layout_reads_fields_and_enumerators() -> None:
    layout = BitLayoutDeclaration.model_validate(PTCR_LIKE)
    assert [field.letter for field in layout.fields] == ["R", "T"]
    values = layout.fields[1].values
    assert values is not None and values[0].value == 2


def test_layout_without_fields() -> None:
    assert BitLayoutDeclaration.model_validate({"pattern": "0000"}).fields == ()


@pytest.mark.parametrize("pattern", ["", "01-1", "0 1"])
def test_pattern_takes_only_bits_underscores_and_letters(pattern: str) -> None:
    with pytest.raises(ValidationError):
        BitLayoutDeclaration.model_validate({"pattern": pattern})


def test_common_field_rejects_a_context_key() -> None:
    with pytest.raises(ValidationError):
        BitLayoutDeclaration.model_validate(
            {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", "kind": "value"}]}
        )


class _KindField(DescribedBitLayoutFieldDeclaration):
    kind: str


def test_context_field_keeps_its_own_keys() -> None:
    layout = GenericBitLayoutDeclaration[_KindField].model_validate(
        {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", "kind": "value"}]}
    )
    assert layout.fields[0].kind == "value"
