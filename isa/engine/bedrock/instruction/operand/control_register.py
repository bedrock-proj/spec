from __future__ import annotations

from typing import Literal

from bedrock.control_register import SELECTOR_BITS
from bedrock.instruction.operand import Access, Operand


class ControlRegisterOperand(Operand):
    """A payload holding a control-register selector (RDCR, WRCR). Its width is the selector width."""

    kind: Literal["control_register"]
    access: Access

    @property
    def bits(self) -> int:
        return SELECTOR_BITS
