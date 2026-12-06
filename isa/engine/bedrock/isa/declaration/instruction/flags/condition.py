"""The flags a condition operand reads."""

from bedrock.declaration.main import Declaration
from bedrock.isa.declaration.instruction.operand_name import InstructionOperandName


class InstructionFlagsConditionDeclaration(Declaration):
    """The instruction reads the flags that the condition in operand `condition` tests."""

    condition: InstructionOperandName
