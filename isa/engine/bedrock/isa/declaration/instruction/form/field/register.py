"""A field that selects a register."""

from typing import Literal

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.form.field.main import InstructionFormFieldDeclaration
from bedrock.isa.declaration.instruction.operand_width import InstructionOperandWidthDeclaration


class InstructionFormRegisterFieldDeclaration(InstructionFormFieldDeclaration):
    """A register of `group`, used at `width`; `role: address` uses its value as an address."""

    kind: Literal["register"]
    group: SpecificationReferenceDeclaration
    width: InstructionOperandWidthDeclaration | None = None
    role: Literal["address"] | None = None
