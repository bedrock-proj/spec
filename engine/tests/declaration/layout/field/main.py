import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.field.main import BitLayoutFieldDeclaration


def test_field_has_a_name_and_a_letter() -> None:
    field = BitLayoutFieldDeclaration.model_validate({"name": "SIGN", "letter": "s"})
    assert (field.name, field.letter) == ("SIGN", "s")


@pytest.mark.parametrize("letter", ["AB", "", "1", "_"])
def test_letter_is_one_letter(letter: str) -> None:
    with pytest.raises(ValidationError):
        BitLayoutFieldDeclaration.model_validate({"name": "A", "letter": letter})


def test_rejects_a_description() -> None:
    with pytest.raises(ValidationError):
        BitLayoutFieldDeclaration.model_validate({"name": "A", "letter": "A", "description": "d"})
