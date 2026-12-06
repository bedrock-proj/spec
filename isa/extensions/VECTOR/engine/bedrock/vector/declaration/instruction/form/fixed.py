"""A fixed operand of VECTOR: the base kinds and `address`."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.fixed import (
    GenericInstructionFormFixedOperandDeclaration,
    InstructionFormFixedOperandKind,
)


class InstructionFormFixedOperandDeclaration(
    GenericInstructionFormFixedOperandDeclaration[InstructionFormFixedOperandKind | Literal["address"]]
):
    """A fixed operand; an `address` operand is the memory address `base`, `index` (`scaled` by the element size),
    `displacement` and `stride` give, each a name in the instruction's root `operands`."""

    base: str | None = None
    index: str | None = None
    displacement: str | None = None
    stride: str | None = None
    scaled: bool = False
