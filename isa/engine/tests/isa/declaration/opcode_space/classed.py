import pytest
from pydantic import ValidationError

from bedrock.declaration.main import load, validate
from bedrock.declaration.range import InclusiveRangeDeclaration
from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.isa.declaration.opcode_space.classed import OpcodeSpaceClassedSpaceDeclaration
from bedrock.isa.declaration.opcode_space.main import OpcodeSpaceDeclaration
from tests.specification import ISA, read_mapping, replaced


def test_classed_spaces_read() -> None:
    classed = load(OpcodeSpaceDeclaration, ISA / "opcode_space.yaml").classed
    assert (classed.header, classed.length.field, classed.length.base, classed.class_bits) == ("11LLLL", "L", 3, 8)
    assert classed.length.invalid == ScalarSetDeclaration[int](values=frozenset((15,)))
    assert classed.spaces["MEDIUM"].classes == ScalarSetDeclaration[int](
        ranges=frozenset((InclusiveRangeDeclaration[int](start=0, end=239),))
    )


def test_custom_is_optional() -> None:
    spaces = load(OpcodeSpaceDeclaration, ISA / "opcode_space.yaml").classed.spaces
    assert [name for name, space in spaces.items() if space.custom] == ["CUSTOM"]


def test_rejects_a_custom_word() -> None:
    with pytest.raises(ValidationError):
        OpcodeSpaceClassedSpaceDeclaration.model_validate({"classes": [255], "bytes": 5, "custom": "yes"})


def test_rejects_a_length_field_that_is_not_a_header_letter() -> None:
    data = read_mapping(ISA / "opcode_space.yaml")
    with pytest.raises(ValidationError, match="length field 'X'"):
        validate(OpcodeSpaceDeclaration, replaced(data, ("classed", "length", "field"), "X"))
