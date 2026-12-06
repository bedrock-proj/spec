"""A field that holds an immediate value."""

from typing import Literal

from bedrock.declaration.set import ScalarSetDeclaration
from bedrock.isa.declaration.instruction.form.field.main import InstructionFormFieldDeclaration
from bedrock.isa.declaration.instruction.operand_width import InstructionOperandWidthDeclaration


class InstructionFormImmediateFieldDeclaration(InstructionFormFieldDeclaration):
    """An integer in the field's bits. Without `allowed`, every value of the bits is valid.

    `value` reads the integer as one entry of a list, or as one bit for each item, that the instruction's description
    gives.
    """

    kind: Literal["immediate"]
    signed: bool
    allowed: ScalarSetDeclaration[int] | None = None
    value: Literal["bitmap", "enumeration"] | None = None
    width: InstructionOperandWidthDeclaration | None = None
