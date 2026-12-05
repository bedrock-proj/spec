"""Fixed operation size operand bound in `forms[*].fixed`."""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field

from bedrock.declaration.reference import Ref
from bedrock.instruction.operand import Operand, Place
from bedrock.register.width import WidthRule
from bedrock.size import Size


class FixedSizeOperand(Operand):
    """Operand fixing operation width to a declared `Size` (e.g., `isa/SIZE#Q`)."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True, populate_by_name=True)

    kind: Literal["size"] = "size"
    target: Ref[Size] = Field(alias="size")
    place: Place = Place.FIXED

    def operand_width(self, size_bits: int | None) -> int | WidthRule | None:
        return self.target.target.bits
