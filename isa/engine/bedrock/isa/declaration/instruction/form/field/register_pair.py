"""A field that selects a pair of registers."""

from typing import Literal

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.form.field.main import InstructionFormFieldDeclaration
from bedrock.isa.declaration.instruction.operand_width import InstructionOperandWidthDeclaration


class InstructionFormRegisterPairFieldDeclaration(InstructionFormFieldDeclaration):
    """A pair of registers of `group`, each used at `width`."""

    kind: Literal["register_pair"]
    group: SpecificationReferenceDeclaration
    width: InstructionOperandWidthDeclaration
