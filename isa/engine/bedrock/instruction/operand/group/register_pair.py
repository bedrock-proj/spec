from __future__ import annotations

from typing import ClassVar, Literal

from bedrock.errors import LoadError
from bedrock.instruction.operand.group import GroupOperand
from bedrock.instruction.operand.place import Place


class RegisterPairOperand(GroupOperand):
    """Field value n selects the register pair of the group's registers encoded 2n and 2n+1 (PAIRn, FPAIRn)."""

    places: ClassVar = frozenset({Place.FIELD})
    per_value: ClassVar[int] = 2
    syntax_field: ClassVar[str] = "pair_notation"

    kind: Literal["register_pair"]

    def group_syntax(self) -> str | None:
        return self.group.get().pair_notation

    def named_width(self, size: int | None, where: str) -> int:
        """Both registers of the pair."""
        bits = super().named_width(size, where)
        if not isinstance(bits, int):
            raise LoadError(
                f"{where}: the registers of {self.name} have the width rule {self.group.get().width_text}, "
                "so the pair has no width"
            )
        return 2 * bits

    def summary(self) -> str:
        return f"{self.notation(None)} register pair"
