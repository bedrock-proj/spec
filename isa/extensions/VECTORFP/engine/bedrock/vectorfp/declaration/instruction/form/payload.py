"""A payload operand of VECTORFP: the base kinds, VECTOR `displacement` and FP `float_constant`."""

from typing import Literal

from bedrock.declaration.list_collection import ListCollection
from bedrock.fp.declaration.instruction.form.payload.value import InstructionFormPayloadValueDeclaration
from bedrock.isa.declaration.instruction.form.payload import (
    GenericInstructionFormPayloadOperandDeclaration,
    InstructionFormPayloadOperandKind,
)


# A closed class cannot widen its kind words, so VECTORFP closes the frame itself and writes FP's `values` again.
class InstructionFormPayloadOperandDeclaration(
    GenericInstructionFormPayloadOperandDeclaration[
        InstructionFormPayloadOperandKind | Literal["displacement", "float_constant"]
    ]
):
    """A payload operand; a `float_constant` payload selects one of `values` by its value."""

    values: ListCollection[InstructionFormPayloadValueDeclaration] = ()
