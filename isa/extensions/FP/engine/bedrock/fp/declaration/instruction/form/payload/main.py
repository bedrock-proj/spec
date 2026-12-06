"""A payload operand of FP: the base kinds and `float_constant`."""

from collections.abc import Sequence
from typing import Literal

from bedrock.fp.declaration.instruction.form.payload.value import InstructionFormPayloadValueDeclaration
from bedrock.isa.declaration.instruction.form.payload import (
    GenericInstructionFormPayloadOperandDeclaration,
    InstructionFormPayloadOperandKind,
)


class InstructionFormPayloadOperandDeclaration(
    GenericInstructionFormPayloadOperandDeclaration[InstructionFormPayloadOperandKind | Literal["float_constant"]]
):
    """A payload operand; a `float_constant` payload selects one of `values` by its value."""

    values: Sequence[InstructionFormPayloadValueDeclaration] = ()
