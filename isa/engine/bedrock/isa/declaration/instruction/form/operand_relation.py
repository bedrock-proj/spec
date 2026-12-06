"""A relation among operands of a form that an encoding must keep."""

from collections.abc import Sequence

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.instruction.operand_name import InstructionOperandName


class InstructionFormOperandRelationDeclaration(Declaration):
    """`operands`, and `below`, are names in the instruction's root `operands`. In `overlaps` the operands must name
    different state; in `sums` their sum must be less than the size in bits that `below` gives."""

    operands: Sequence[InstructionOperandName]
    below: InstructionOperandName | None = None
