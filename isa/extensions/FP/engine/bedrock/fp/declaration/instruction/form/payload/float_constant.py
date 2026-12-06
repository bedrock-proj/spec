"""A payload that selects a floating-point constant."""

from collections.abc import Sequence
from typing import Literal

from bedrock.declaration.named_value import NamedValueDeclaration
from bedrock.isa.declaration.instruction.form.payload.main import InstructionFormPayloadOperandDeclaration


class FloatConstantNamedValueDeclaration(NamedValueDeclaration):
    """A constant by the payload value that selects it, with its bits at size `S` (`s`) and at size `D` (`d`)."""

    s: int
    d: int


class InstructionFormFloatConstantPayloadOperandDeclaration(InstructionFormPayloadOperandDeclaration):
    """One of `values`, by its value."""

    kind: Literal["float_constant"]
    values: Sequence[FloatConstantNamedValueDeclaration]
