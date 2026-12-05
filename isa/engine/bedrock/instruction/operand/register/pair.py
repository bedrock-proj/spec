"""Register-pair selector operand (`RegisterOperand` subtype, design.md D5)."""

from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Width
from bedrock.instruction.operand.register import RegisterOperand


class RegisterPairOperand(RegisterOperand):
    """Operand selecting an aligned adjacent pair of registers from a `RegisterGroup`."""

    SELECTOR_PER_VALUE: ClassVar[int] = 2

    kind: Literal["register_pair"] = "register_pair"  # type: ignore[assignment]
    width: Width

    def notation(self, bits: int | None) -> str:
        group = self.group.target
        return group.pair_notation or group.notation or self.name
