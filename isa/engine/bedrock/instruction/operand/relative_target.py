from __future__ import annotations

from typing import Literal

from pydantic import Field

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.constraint import ValueConstraintMixin


class RelativeTargetOperand(Operand, ValueConstraintMixin):
    """A signed branch displacement from the instruction's PC.

    In an encoding field its width is the field's; a payload states bits.
    """

    kind: Literal["relative_target"]
    bits: int | None = Field(default=None, gt=0)
