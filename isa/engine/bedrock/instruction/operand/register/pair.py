"""Register-pair selector operand (`RegisterOperand` subtype, design.md D5)."""

from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.declaration.reference import Ref
from bedrock.instruction.operand.register import RegisterOperand
from bedrock.size import Size


class RegisterPairOperand(RegisterOperand):
    """Operand selecting an aligned adjacent pair of registers from a `RegisterGroup`."""

    SELECTOR_PER_VALUE: ClassVar[int] = 2

    kind: Literal["register_pair"] = "register_pair"  # type: ignore[assignment]
    width: Ref[Size]

    def operand_width(self, size_bits: int | None) -> int:
        """The bits of the pair's value: both registers, each `width` wide."""
        return self.SELECTOR_PER_VALUE * self.width.target.bits

    def notation(self, bits: int | None) -> str:
        group = self.group.target
        return group.pair_notation or group.notation or self.name
