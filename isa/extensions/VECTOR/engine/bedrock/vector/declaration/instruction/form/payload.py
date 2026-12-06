"""A payload operand of VECTOR: the base kinds and `displacement`."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.payload import (
    GenericInstructionFormPayloadOperandDeclaration,
    InstructionFormPayloadOperandKind,
)


class InstructionFormPayloadOperandDeclaration(
    GenericInstructionFormPayloadOperandDeclaration[InstructionFormPayloadOperandKind | Literal["displacement"]]
):
    """A payload operand of VECTOR."""
