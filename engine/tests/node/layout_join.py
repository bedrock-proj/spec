import pytest
from pydantic import TypeAdapter

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.layout.main import BitLayoutDeclaration, GenericBitLayoutPatternDeclaration
from bedrock.node.layout_join import join_bit_layouts

LAYOUT = TypeAdapter[BitLayoutDeclaration[BitLayoutFieldDeclaration]](BitLayoutDeclaration[BitLayoutFieldDeclaration])


def _pattern(pattern: str, *letters: str) -> GenericBitLayoutPatternDeclaration[BitLayoutFieldDeclaration]:
    fields = [{"name": f"F{letter}", "letter": letter, "description": "A field."} for letter in letters]
    layout = LAYOUT.validate_python({"pattern": pattern, "fields": fields})
    assert isinstance(layout, GenericBitLayoutPatternDeclaration)
    return layout


def test_the_fragment_letters_take_the_free_bits() -> None:
    joined = join_bit_layouts(_pattern("EE__", "E"), _pattern("__L_", "L"))
    assert joined.pattern == "EEL_"
    assert [field.letter for field in joined.fields] == ["E", "L"]


@pytest.mark.parametrize(
    ("fragment", "message"),
    [
        (_pattern("_L___", "L"), "5 bits"),
        (_pattern("_L__", "L"), "takes bit 2"),
        (_pattern("__1_"), "writes '1'"),
    ],
)
def test_a_fragment_writes_letters_on_free_bits_only(
    fragment: GenericBitLayoutPatternDeclaration[BitLayoutFieldDeclaration], message: str
) -> None:
    with pytest.raises(ValueError, match=message):
        join_bit_layouts(_pattern("EE__", "E"), fragment)


def test_a_field_name_the_base_has_fails_in_the_joined_layout() -> None:
    fragment = LAYOUT.validate_python(
        {"pattern": "__L_", "fields": [{"name": "FE", "letter": "L", "description": "A field."}]}
    )
    assert isinstance(fragment, GenericBitLayoutPatternDeclaration)
    with pytest.raises(ValueError, match="joined layout fails"):
        join_bit_layouts(_pattern("EE__", "E"), fragment)
