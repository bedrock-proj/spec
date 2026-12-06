import pytest
from pydantic import ValidationError

from bedrock.declaration.layout.field.described import DescribedBitLayoutFieldDeclaration


def test_field_without_values() -> None:
    field = DescribedBitLayoutFieldDeclaration.model_validate({"name": "PE", "letter": "P", "description": "Enable."})
    assert field.values is None


def test_rejects_a_field_without_description() -> None:
    with pytest.raises(ValidationError):
        DescribedBitLayoutFieldDeclaration.model_validate({"name": "PE", "letter": "P"})


def test_enumerator_value_is_an_integer() -> None:
    with pytest.raises(ValidationError):
        DescribedBitLayoutFieldDeclaration.model_validate(
            {
                "name": "A",
                "letter": "A",
                "description": "d",
                "values": [{"name": "X", "value": "2", "description": "x"}],
            }
        )
