"""An operand a form fixes rather than encodes."""

from typing import Generic, Literal, TypeVar

from pydantic import Field

from bedrock.declaration.main import Declaration
from bedrock.declaration.reference import SpecificationReferenceDeclaration
from bedrock.isa.declaration.instruction.operand_name import InstructionOperandName

KindT = TypeVar("KindT", covariant=True)

type InstructionFormFixedOperandKind = Literal["next_instruction", "register", "size", "value"]
"""The `kind` words of the base module."""


# VECTOR adds the kind `address` and its keys by closing this frame with its words.
class GenericInstructionFormFixedOperandDeclaration(Declaration, Generic[KindT]):  # noqa: UP046
    """`operand`, a name in the instruction's root `operands`, fixed to a `register`, a `size`, a `value`, or the
    address of the next instruction. `width` names the operand that holds its size."""

    operand: InstructionOperandName
    kind: KindT
    register_: SpecificationReferenceDeclaration | None = Field(default=None, alias="register")
    size: SpecificationReferenceDeclaration | None = None
    value: int | None = None
    width: InstructionOperandName | None = None


class InstructionFormFixedOperandDeclaration(
    GenericInstructionFormFixedOperandDeclaration[InstructionFormFixedOperandKind]
):
    """A fixed operand of the base module."""
