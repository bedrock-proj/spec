"""An operand a form encodes in the bytes after its encoding."""

from bedrock.declaration.main import Declaration


class InstructionFormPayloadOperandDeclaration(Declaration):
    """`operand`, a name in the instruction's root `operands`, takes the next `bytes` bytes. Its kind says how they
    read."""

    operand: str
    bytes: int
