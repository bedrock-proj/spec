from __future__ import annotations

from collections.abc import Sequence
from typing import ClassVar, Literal

from pydantic import Field

from bedrock.instruction.operand import Operand
from bedrock.instruction.operand.mixin.width import WidthMixin
from bedrock.instruction.operand.place import Place
from bedrock.ref import Ref
from bedrock.register import Register
from bedrock.statement.spelled import Spelled, Writing, fixed_register_hole


class FixedRegisterOperand(WidthMixin, Operand):
    """A register the form names by path instead of encoding it (SP in ADD.Q 8, SP)."""

    places: ClassVar = frozenset({Place.FIXED})

    kind: Literal["register"]
    target: Ref[Register] = Field(alias="register")

    def notation(self, bits: int | None) -> str:
        return self.target.get().name

    def spelled(self, writing: Writing) -> Sequence[Spelled]:
        target = self.target.get()
        return [Spelled((fixed_register_hole(target.name, (self.name,)),))]

    def summary(self) -> str:
        return f"{self.target.get().name} register"
