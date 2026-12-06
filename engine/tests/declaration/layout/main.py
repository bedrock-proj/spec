from typing import Literal

import pytest
from pydantic import TypeAdapter, ValidationError

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration, GenericBitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration, GenericBitLayoutPatternDeclaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference

LAYOUT = TypeAdapter[BitLayoutDeclaration[BitLayoutFieldDeclaration]](BitLayoutDeclaration[BitLayoutFieldDeclaration])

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
        {"name": "PRESENT", "letter": "P", "description": "Present."},
    ],
}


def _pattern(data: object) -> GenericBitLayoutPatternDeclaration[BitLayoutFieldDeclaration]:
    layout = LAYOUT.validate_python(data)
    assert isinstance(layout, GenericBitLayoutPatternDeclaration)
    return layout


def test_layout_reads_fields_and_enumerators() -> None:
    layout = _pattern(PTCR_LIKE)
    assert [field.letter for field in layout.fields] == ["R", "T", "P"]
    assert layout.fields[1].values[0].value == 2


def test_rejects_a_layout_without_fields() -> None:
    with pytest.raises(ValidationError):
        LAYOUT.validate_python({"pattern": "0000"})


def test_layout_is_a_reference_to_a_format() -> None:
    assert LAYOUT.validate_python(
        TaggedSpecificationReference("isa/registers/formats/SEGMENT")
    ) == SpecificationReferenceDeclaration.model_validate(TaggedSpecificationReference("isa/registers/formats/SEGMENT"))


@pytest.mark.parametrize("pattern", ["", "01-1", "0 1"])
def test_pattern_takes_only_bits_underscores_and_letters(pattern: str) -> None:
    with pytest.raises(ValidationError):
        LAYOUT.validate_python({"pattern": pattern, "fields": []})


def test_field_without_kind_words_rejects_a_kind() -> None:
    with pytest.raises(ValidationError):
        LAYOUT.validate_python(
            {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", "kind": "value"}]}
        )


def test_field_takes_the_kind_words_of_its_layout() -> None:
    adapter = TypeAdapter[BitLayoutDeclaration[GenericBitLayoutFieldDeclaration[Literal["value"]]]](
        BitLayoutDeclaration[GenericBitLayoutFieldDeclaration[Literal["value"]]]
    )
    layout = adapter.validate_python(
        {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", "kind": "value"}]}
    )
    assert isinstance(layout, GenericBitLayoutPatternDeclaration) and layout.fields[0].kind == "value"
    with pytest.raises(ValidationError):
        adapter.validate_python(
            {"pattern": "A", "fields": [{"name": "A", "letter": "A", "description": "d", "kind": "presence"}]}
        )


def _field(name: str, letter: str) -> dict[str, str]:
    return {"name": name, "letter": letter, "description": "d"}


def test_rejects_a_pattern_letter_without_a_field() -> None:
    with pytest.raises(
        ValidationError, match=r"pattern letters with no field: \['B'\]; field letters not in the pattern: \[\]"
    ):
        LAYOUT.validate_python({"pattern": "AB", "fields": [_field("A", "A")]})


def test_rejects_a_field_letter_not_in_the_pattern() -> None:
    with pytest.raises(
        ValidationError, match=r"pattern letters with no field: \[\]; field letters not in the pattern: \['B'\]"
    ):
        LAYOUT.validate_python({"pattern": "A", "fields": [_field("A", "A"), _field("B", "B")]})


def test_rejects_a_repeated_letter() -> None:
    with pytest.raises(ValidationError, match=r"field letters written twice in a layout: \['A'\]"):
        LAYOUT.validate_python({"pattern": "AA", "fields": [_field("X", "A"), _field("Y", "A")]})


def test_rejects_a_repeated_field_name() -> None:
    with pytest.raises(ValidationError, match=r"field names written twice in a layout: \['X'\]"):
        LAYOUT.validate_python({"pattern": "AB", "fields": [_field("X", "A"), _field("X", "B")]})
