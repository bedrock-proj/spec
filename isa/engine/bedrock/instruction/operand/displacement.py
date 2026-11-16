from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.instruction.operand import Operand


class DisplacementOperand(Operand):
    """A payload displacement that an address operand adds. A signed one is sign-extended; disp64 is exact."""

    kind: Literal["displacement"]
    bits: int = Field(gt=0)
    signed: bool
