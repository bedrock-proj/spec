"""The flags a condition operand reads."""

from bedrock.declaration.main import Declaration


class InstructionFlagsConditionDeclaration(Declaration):
    """The instruction reads the flags that the condition in operand `condition` tests."""

    condition: str
