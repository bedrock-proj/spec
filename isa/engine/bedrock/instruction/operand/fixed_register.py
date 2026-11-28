from __future__ import annotations

from typing import ClassVar, Literal

from pydantic import Field

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.mixin.width import WidthMixin
from bedrock.instruction.operand.place import Place
from bedrock.ref import Ref
from bedrock.register import Register


class FixedRegisterOperand(WidthMixin, Operand):
    """A register the form names by path instead of encoding it (SP in ADD.Q 8, SP)."""

    places: ClassVar = frozenset({Place.FIXED})

    kind: Literal["register"]
    target: Ref[Register] = Field(alias="register")

    def notation(self, bits: int | None) -> str:
        return self.target.get().name

    def summary(self) -> str:
        return f"{self.target.get().name} register"
