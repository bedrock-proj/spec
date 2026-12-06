"""A field of an instruction form's encoding."""

from bedrock.declaration.layout.field.letter import BitLayoutFieldLetter
from bedrock.declaration.main import Declaration


class InstructionFormFieldDeclaration(Declaration):
    """The bits `letter` marks in the encoding encode `operand`, a name in the instruction's root `operands`.

    The field has no name of its own: the same operand can be a field in one form and fixed in another.
    """

    operand: str
    letter: BitLayoutFieldLetter
