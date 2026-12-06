"""`opcode_space.yaml`: how the first bits of an instruction choose its opcode space and its length."""

from collections.abc import Mapping

from bedrock.declaration.bit_string import BitString
from bedrock.declaration.directory import DirectoryDeclaration
from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.opcode_space.classed import OpcodeSpaceClassedDeclaration


class OpcodeSpaceEventsDeclaration(Declaration):
    """The events decoding raises, one for each way an instruction fails to decode."""

    default: SpecificationReferenceDeclaration
    reserved_value: SpecificationReferenceDeclaration
    unavailable: SpecificationReferenceDeclaration
    operand_relation: SpecificationReferenceDeclaration
    truncated: SpecificationReferenceDeclaration


class OpcodeSpaceHeaderSpaceDeclaration(Declaration):
    """An opcode space its header bits alone choose, and its fixed length."""

    header: BitString
    bytes: int


class OpcodeSpaceDeclaration(DirectoryDeclaration):
    """The decoding events, the spaces a header chooses, and the spaces a header and a class number choose."""

    FILE = "opcode_space.yaml"

    events: OpcodeSpaceEventsDeclaration
    spaces: Mapping[str, OpcodeSpaceHeaderSpaceDeclaration]
    classed: OpcodeSpaceClassedDeclaration
