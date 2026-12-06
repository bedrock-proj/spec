"""Operands of a form that must name different state."""

from collections.abc import Sequence

from bedrock.declaration.main import Declaration


class InstructionFormOverlapDeclaration(Declaration):
    """`operands`, names in the instruction's root `operands`, must name different state in an encoding of this form."""

    operands: Sequence[str]
