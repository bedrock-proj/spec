"""An operand fixed to one integer."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.fixed.main import InstructionFormFixedOperandDeclaration


class InstructionFormValueFixedOperandDeclaration(InstructionFormFixedOperandDeclaration):
    """The integer `value`."""

    kind: Literal["value"]
    value: int
