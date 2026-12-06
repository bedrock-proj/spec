"""A fixed operand of VECTOR: the base kinds and `address`."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.fixed import (
    GenericInstructionFormFixedOperandDeclaration,
    InstructionFormFixedOperandKind,
)
from bedrock.isa.declaration.instruction.operand_name import InstructionOperandName


class InstructionFormFixedOperandDeclaration(
    GenericInstructionFormFixedOperandDeclaration[InstructionFormFixedOperandKind | Literal["address"]]
):
    """A fixed operand; an `address` operand is the memory address `base`, `index` (`scaled` by the element size),
    `displacement` and `stride` give, each a name in the instruction's root `operands`."""

    base: InstructionOperandName | None = None
    index: InstructionOperandName | None = None
    displacement: InstructionOperandName | None = None
    stride: InstructionOperandName | None = None
    scaled: bool = False
