"""VECTOR `DisplacementOperand` payload operand (`VGATHER`/`VSCATTER`, D5, Q8)."""

from __future__ import annotations

from typing import Literal

from bedrock.instruction.operand import Operand, Place
from bedrock.instruction.syntax import integer_name


class DisplacementOperand(Operand):
    """Payload byte displacement added to scaled scatter/gather element addresses."""

    kind: Literal["displacement"] = "displacement"
    signed: bool
    place: Place = Place.PAYLOAD

    def value_signed(self) -> bool:
        return self.signed

    def payload_notation(self, bits: int) -> str:
        return integer_name("disp", bits, signed=self.signed)
