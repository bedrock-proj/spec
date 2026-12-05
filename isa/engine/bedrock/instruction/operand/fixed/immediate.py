"""Fixed immediate constant operand bound in `forms[*].fixed`."""

from __future__ import annotations

from typing import Literal

from bedrock.instruction.operand import Operand, Place


class FixedImmediateOperand(Operand):
    """Operand fixed to a compile-time constant integer (e.g., `SP += 8`)."""

    kind: Literal["value"] = "value"
    value: int
    place: Place = Place.FIXED

    def notation(self, bits: int | None) -> str:
        return str(self.value)
