import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.elf.declaration.properties import ProgramPropertiesDeclaration
from tests.specification import ELF, read_mapping, replaced


def test_properties_are_one_record() -> None:
    properties = load(ProgramPropertiesDeclaration, ELF / "properties.yaml").properties
    feature, needed, used, continuation = properties
    assert feature.merge == "and" and feature.bits[0].description is not None and feature.bits[0].extension is None
    assert all(bit.extension is not None for bit in needed.bits)
    assert (used.merge, used.bits_of) == ("or_and", needed.name)
    assert continuation.merge == "equal" and len(continuation.values) == 2


def test_rejects_an_unknown_merge() -> None:
    with pytest.raises(ValidationError):
        ProgramPropertiesDeclaration.model_validate(
            {"data": "isa/size#L", "properties": [{"name": "P", "type": 0, "merge": "xor", "description": "d"}]}
        )


def test_rejects_a_bits_of_that_is_not_a_property() -> None:
    data = read_mapping(ELF / "properties.yaml")
    with pytest.raises(ValidationError, match="bits_of 'NOPE'"):
        validate(ProgramPropertiesDeclaration, replaced(data, ("properties", 2, "bits_of"), "NOPE"))
