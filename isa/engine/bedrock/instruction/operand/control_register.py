"""Control-register selector operand."""

from __future__ import annotations

from typing import Literal

from bedrock.control_register import SELECTOR_BITS
from bedrock.declaration.error import LoadError
from bedrock.instruction.operand import Operand


class ControlRegisterOperand(Operand):
    """Instruction operand carrying a control-register architectural selector."""

    kind: Literal["control_register"] = "control_register"

    def check_payload_bits(self, bits: int, where: str) -> None:
        if bits != SELECTOR_BITS:
            raise LoadError(f"{where}: control_register payload requires {SELECTOR_BITS} bits, got {bits}")

    def payload_notation(self, bits: int) -> str:
        return f"imm{bits}"
