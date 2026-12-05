"""Fixed architectural register operand bound in `forms[*].fixed`."""

from __future__ import annotations

from typing import Literal

from pydantic import ConfigDict, Field

from bedrock.declaration.reference import Ref
from bedrock.instruction.operand import Operand, Place, WidthMixin
from bedrock.register import Register


class FixedRegisterOperand(Operand, WidthMixin):
    """Operand fixed to a specific architectural `Register` (e.g., `SP`) by form encoding."""

    model_config = ConfigDict(extra="forbid", arbitrary_types_allowed=True, populate_by_name=True)

    kind: Literal["register"] = "register"
    target: Ref[Register] = Field(alias="register")
    place: Place = Place.FIXED

    def notation(self, bits: int | None) -> str:
        return self.target.target.display_name
