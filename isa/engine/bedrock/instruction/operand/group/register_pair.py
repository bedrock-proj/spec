from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.place import Place


class RegisterPairOperand(GroupOperand):
    """Field value n selects the canonical pair of the group's registers encoded 2n and 2n+1 (PAIRn, FPAIRn)."""

    places: ClassVar = frozenset({Place.FIELD})
    per_value: ClassVar[int] = 2

    kind: Literal["register_pair"]

    def notation(self, bits: int | None) -> str:
        return self._group_notation(self.group.get().pair_notation, "pair_notation")

    def summary(self) -> str:
        return f"{self.notation(None)}, a canonical register pair, {self.access.words}"
