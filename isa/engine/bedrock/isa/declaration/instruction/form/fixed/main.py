"""An operand a form fixes instead of encoding."""

from bedrock.declaration.main import Declaration


class InstructionFormFixedOperandDeclaration(Declaration):
    """`operand`, a name in the instruction's root `operands`, has a value this form fixes. Its kind says which."""

    operand: str
