import pytest
from pydantic import ValidationError

from bedrock.declaration.main import validate
from bedrock.isa.declaration.size.set import SizeSetDeclaration


def test_a_mapping_is_wrapped() -> None:
    assert validate(SizeSetDeclaration, {"B": 0, "W": 1}).encodings == {"B": 0, "W": 1}


def test_rejects_a_value_that_is_not_an_int() -> None:
    with pytest.raises(ValidationError):
        validate(SizeSetDeclaration, {"B": "0"})
