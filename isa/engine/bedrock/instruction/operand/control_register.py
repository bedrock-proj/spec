from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.control_register import ControlRegister
from bedrock.errors import LoadError
from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.access import Access
from bedrock.instruction.operand.place import Place


class ControlRegisterOperand(Operand):
    """A payload holding a control-register selector (RDCR, WRCR). Its width is the selector width."""

    places: ClassVar = frozenset({Place.PAYLOAD})

    kind: Literal["control_register"]
    access: Access

    def check_bits(self, bits: int, where: str) -> None:
        if bits != ControlRegister.selector_bits:
            raise LoadError(f"{where}: {self.name} is {bits} bits; a selector is {ControlRegister.selector_bits}")

    def notation(self, bits: int | None) -> str:
        return f"imm{bits}"

    def summary(self) -> str:
        return "Control-register selector"
