"""An operand fixed to the next instruction."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.fixed.main import InstructionFormFixedOperandDeclaration


class InstructionFormNextInstructionFixedOperandDeclaration(InstructionFormFixedOperandDeclaration):
    """The address of the instruction after this one."""

    kind: Literal["next_instruction"]
