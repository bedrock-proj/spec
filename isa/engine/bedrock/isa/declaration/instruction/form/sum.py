"""Operands of a form whose sum is bounded."""

from collections.abc import Sequence

from bedrock.declaration.main import Declaration


class InstructionFormSumDeclaration(Declaration):
    """The sum of `operands` must be less than the size in bits that the operand `below` gives; all are names in the
    instruction's root `operands`."""

    operands: Sequence[str]
    below: str
