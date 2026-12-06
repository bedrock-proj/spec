"""`classed` in `opcode_space.yaml`: the spaces a shared header, a length field and a class number choose."""

from collections.abc import Mapping

from bedrock.declaration.bit_string import BitString
from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.main import Declaration
from bedrock.declaration.set import ScalarSetDeclaration


class OpcodeSpaceClassedLengthDeclaration(Declaration):
    """The header field that gives the length: `base` plus its value, except the values in `invalid`."""

    field: BitLayoutFieldLetter
    base: int
    invalid: ScalarSetDeclaration[int]


class OpcodeSpaceClassedSpaceDeclaration(Declaration):
    """An opcode space the class numbers in `classes` choose. A custom space is left to implementations."""

    classes: ScalarSetDeclaration[int]
    bytes: int
    custom: bool = False


class OpcodeSpaceClassedDeclaration(Declaration):
    """The header, its length field, how many bits the class number takes, and the spaces the class number chooses."""

    header: BitString
    length: OpcodeSpaceClassedLengthDeclaration
    class_bits: int
    spaces: Mapping[str, OpcodeSpaceClassedSpaceDeclaration]
