import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration
from bedrock.declaration.tagged_reference import TaggedSpecificationReference


def test_field_has_a_name_a_letter_and_a_description() -> None:
    field = BitLayoutFieldDeclaration.model_validate({"name": "SIGN", "letter": "s", "description": "d"})
    assert (field.name, field.letter, field.description) == ("SIGN", "s", "d")


def test_rejects_a_field_without_description() -> None:
    with pytest.raises(ValidationError):
        BitLayoutFieldDeclaration.model_validate({"name": "SIGN", "letter": "s"})


@pytest.mark.parametrize("letter", ["AB", "", "1", "_"])
def test_letter_is_one_letter(letter: str) -> None:
    with pytest.raises(ValidationError):
        BitLayoutFieldDeclaration.model_validate({"name": "A", "letter": letter, "description": "d"})


def test_every_layout_field_takes_the_common_keys() -> None:
    field = BitLayoutFieldDeclaration.model_validate(
        {
            "name": "A",
            "letter": "A",
            "description": "d",
            "values": [{"name": "V", "value": 0, "description": "d"}],
            "allowed": [0, 1],
            "value": 0,
            "tbd": True,
            "state": TaggedSpecificationReference("isa/registers/STATE/FLAGS"),
            "slots": {"start": "R0", "end": "R15"},
            "initial": 0,
        }
    )
    assert field.tbd and field.slots is not None


def test_rejects_an_unknown_key() -> None:
    with pytest.raises(ValidationError):
        BitLayoutFieldDeclaration.model_validate({"name": "A", "letter": "A", "description": "d", "operand": "a"})
