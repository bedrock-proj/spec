"""An operand a form carries in the bytes after its encoding."""

from typing import Generic, Literal, TypeVar

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration

KindT = TypeVar("KindT", covariant=True)

type InstructionFormPayloadOperandKind = Literal["control_register", "cpuid_index", "immediate", "relative_target"]
"""The `kind` words of the base module."""


# FP adds `float_constant` and VECTOR adds `displacement` by closing this frame with their words.
class GenericInstructionFormPayloadOperandDeclaration(Declaration, Generic[KindT]):  # noqa: UP046
    """`operand`, a name in the instruction's root `operands`, in `bytes` bytes after the encoding (D4). `width` names
    the operand that holds its size; `leaf` is the CPUID leaf a `cpuid_index` payload indexes."""

    operand: str
    kind: KindT
    bytes: int
    signed: bool = False
    width: str | None = None
    leaf: SpecificationReferenceDeclaration | None = None


class InstructionFormPayloadOperandDeclaration(
    GenericInstructionFormPayloadOperandDeclaration[InstructionFormPayloadOperandKind]
):
    """A payload operand of the base module."""
