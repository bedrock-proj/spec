"""Register selector operand."""

from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.declaration.reference import Ref
from bedrock.instruction.operand import AddressingMixin, Operand, WidthMixin
from bedrock.register.group import RegisterGroup


class RegisterOperand(Operand, WidthMixin, AddressingMixin):
    """Operand selecting a register (or pair) from a `RegisterGroup`."""

    SELECTOR_PER_VALUE: ClassVar[int] = 1

    kind: Literal["register"] = "register"
    group: Ref[RegisterGroup]

    def check_encoding_width(self, encoding_bits: int, where: str) -> None:
        self.group.target.check_selector_width(
            encoding_bits,
            per_value=self.SELECTOR_PER_VALUE,
            where=where,
        )
