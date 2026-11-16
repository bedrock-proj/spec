from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.place import Place


class DisplacementOperand(Operand):
    """A payload displacement that an address operand adds. A signed one is sign-extended; disp64 is exact."""

    places: ClassVar = frozenset({Place.PAYLOAD})

    kind: Literal["displacement"]
    signed: bool
