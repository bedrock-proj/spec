from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.instruction.operand import Access, Operand, Width
from bedrock.instruction.operand.constraint import ValueConstraintMixin


class ImmediateOperand(Operand, ValueConstraintMixin):
    """An integer value. In an encoding field its width is the field's; a payload states bits."""

    kind: Literal["immediate"]
    signed: bool
    bits: int | None = Field(default=None, gt=0)
    access: Access
    width: Width | None = None
