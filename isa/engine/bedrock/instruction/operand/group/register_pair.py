from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.place import Place


class RegisterPairOperand(GroupOperand):
    """Field value n selects the canonical pair of the group's registers encoded 2n and 2n+1 (PAIRn, FPAIRn)."""

    places: ClassVar = frozenset({Place.FIELD})
    per_value: ClassVar[int] = 2

    kind: Literal["register_pair"]
