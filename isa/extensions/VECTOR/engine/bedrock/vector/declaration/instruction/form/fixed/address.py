"""An operand fixed to an address that other operands make."""

from typing import Literal

from bedrock.isa.declaration.instruction.form.fixed.main import InstructionFormFixedOperandDeclaration
from bedrock.isa.declaration.instruction.operand_width import InstructionOperandWidthDeclaration


class InstructionFormAddressFixedOperandDeclaration(InstructionFormFixedOperandDeclaration):
    """An address from the operands it names: `base`, `index`, `displacement` and `stride`. `scaled` multiplies the
    index by the element size. A term the address does not write is not part of it."""

    kind: Literal["address"]
    width: InstructionOperandWidthDeclaration
    base: str | None = None
    index: str | None = None
    scaled: bool = False
    displacement: str | None = None
    stride: str | None = None
