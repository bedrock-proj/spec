"""An operand fixed to one register."""

from typing import Literal

from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.form.fixed.main import InstructionFormFixedOperandDeclaration
from bedrock.isa.declaration.instruction.operand_width import InstructionOperandWidthDeclaration


class InstructionFormRegisterFixedOperandDeclaration(InstructionFormFixedOperandDeclaration):
    """`register`, used at `width`."""

    kind: Literal["register"]
    register: SpecificationReferenceDeclaration
    width: InstructionOperandWidthDeclaration | None = None
